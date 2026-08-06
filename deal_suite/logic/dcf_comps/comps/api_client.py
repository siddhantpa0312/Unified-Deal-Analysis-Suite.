"""Financial Modeling Prep API client with response caching."""

import hashlib
import json
from typing import Any, Dict, List, Optional

import requests
import streamlit as st

from config import FMP_API_KEY, FMP_BASE_URL


def _to_millions(value: float) -> float:
    """Normalize FMP dollar amounts to millions."""
    if not value:
        return 0.0
    if abs(value) >= 1e6:
        return value / 1e6
    return value


class FMPClient:
    """Client for Financial Modeling Prep API."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or FMP_API_KEY
        if not self.api_key:
            raise ValueError("FMP API key is required. Set it in config.py or the sidebar.")

    def _cache_key(self, endpoint: str, params: Dict) -> str:
        param_str = json.dumps(params, sort_keys=True)
        return hashlib.md5(f"{endpoint}:{param_str}".encode()).hexdigest()

    def _get_cached(self, cache_key: str) -> Optional[Any]:
        if "fmp_cache" not in st.session_state:
            st.session_state.fmp_cache = {}
        return st.session_state.fmp_cache.get(cache_key)

    def _set_cache(self, cache_key: str, data: Any) -> None:
        if "fmp_cache" not in st.session_state:
            st.session_state.fmp_cache = {}
        st.session_state.fmp_cache[cache_key] = data

    def _request(self, endpoint: str, params: Optional[Dict] = None) -> Any:
        params = params or {}
        params["apikey"] = self.api_key
        cache_key = self._cache_key(endpoint, {k: v for k, v in params.items() if k != "apikey"})
        cached = self._get_cached(cache_key)
        if cached is not None:
            return cached

        url = f"{FMP_BASE_URL}{endpoint}"
        try:
            response = requests.get(url, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()
            self._set_cache(cache_key, data)
            return data
        except requests.RequestException as e:
            raise ConnectionError(f"API request failed for {endpoint}: {e}") from e

    def get_income_statement(self, ticker: str, limit: int = 2) -> List[Dict]:
        """Fetch annual income statements."""
        data = self._request(f"/v3/income-statement/{ticker}", {"limit": limit})
        return data if isinstance(data, list) else []

    def get_balance_sheet(self, ticker: str, limit: int = 1) -> List[Dict]:
        """Fetch annual balance sheet."""
        data = self._request(f"/v3/balance-sheet-statement/{ticker}", {"limit": limit})
        return data if isinstance(data, list) else []

    def get_quote(self, ticker: str) -> Optional[Dict]:
        """Fetch current quote data."""
        data = self._request(f"/v3/quote/{ticker}")
        if isinstance(data, list) and data:
            return data[0]
        return None

    def get_key_metrics(self, ticker: str, limit: int = 1) -> List[Dict]:
        """Fetch key financial metrics."""
        data = self._request(f"/v3/key-metrics/{ticker}", {"limit": limit})
        return data if isinstance(data, list) else []

    def get_analyst_estimates(self, ticker: str, limit: int = 1) -> List[Dict]:
        """Fetch analyst estimates for NTM data."""
        data = self._request(f"/v3/analyst-estimates/{ticker}", {"limit": limit})
        return data if isinstance(data, list) else []

    def get_52_week_range(self, ticker: str) -> Dict[str, Optional[float]]:
        """Fetch 52-week high/low from quote."""
        quote = self.get_quote(ticker)
        if quote:
            return {
                "low": quote.get("yearLow"),
                "high": quote.get("yearHigh"),
            }
        return {"low": None, "high": None}

    def fetch_company_data(
        self,
        ticker: str,
        period: str = "LTM",
    ) -> Dict[str, Any]:
        """
        Fetch and consolidate all financial data for a company.

        period: 'LTM' for last twelve months, 'NTM' for next twelve months estimates.
        """
        warnings = []
        result: Dict[str, Any] = {
            "ticker": ticker.upper(),
            "warnings": warnings,
        }

        try:
            income = self.get_income_statement(ticker, limit=2)
            balance = self.get_balance_sheet(ticker)
            quote = self.get_quote(ticker)
            key_metrics = self.get_key_metrics(ticker)
        except ConnectionError as e:
            warnings.append(str(e))
            return result

        if not quote:
            warnings.append(f"No quote data found for {ticker}.")
            return result

        # Quote data
        price = quote.get("price", 0)
        shares = quote.get("sharesOutstanding", 0)
        market_cap = quote.get("marketCap", price * shares if shares else 0)

        result["price"] = price
        result["shares_outstanding"] = shares
        result["market_cap"] = _to_millions(market_cap if market_cap else price * shares)

        # Balance sheet (normalize to $M)
        total_debt = 0.0
        cash = 0.0
        book_value_per_share = None
        if balance:
            bs = balance[0]
            total_debt = _to_millions(bs.get("totalDebt", 0) or 0)
            cash = _to_millions(
                bs.get("cashAndCashEquivalents", 0)
                or bs.get("cashAndShortTermInvestments", 0)
                or 0
            )
            total_equity = bs.get("totalStockholdersEquity", 0) or 0
            if shares and shares > 0:
                book_value_per_share = total_equity / shares

        result["total_debt"] = total_debt
        result["cash"] = cash
        result["net_debt"] = total_debt - cash
        result["book_value_per_share"] = book_value_per_share

        # Income statement
        revenue = 0.0
        ebitda = 0.0
        net_income = 0.0
        eps = quote.get("eps") or 0

        if period == "NTM":
            estimates = self.get_analyst_estimates(ticker)
            if estimates:
                est = estimates[0]
                revenue = est.get("estimatedRevenueAvg", 0) or 0
                ebitda = est.get("estimatedEbitdaAvg", 0) or 0
                net_income = est.get("estimatedNetIncomeAvg", 0) or 0
                est_eps = est.get("estimatedEpsAvg")
                if est_eps:
                    eps = est_eps
            else:
                warnings.append(f"No NTM estimates for {ticker}; falling back to LTM.")
                period = "LTM"

        if period == "LTM" and income:
            inc = income[0]
            revenue = inc.get("revenue", 0) or 0
            ebitda = inc.get("ebitda", 0) or 0
            net_income = inc.get("netIncome", 0) or 0
            if not eps:
                eps = inc.get("eps", 0) or inc.get("epsdiluted", 0) or 0

        result["revenue"] = _to_millions(revenue)
        result["ebitda"] = _to_millions(ebitda)
        result["net_income"] = _to_millions(net_income)
        result["eps"] = eps
        result["period"] = period

        prior_revenue = 0.0
        if len(income) > 1:
            prior_revenue = _to_millions(income[1].get("revenue", 0) or 0)
        result["prior_revenue"] = prior_revenue

        # Key metrics sanity check
        if key_metrics:
            km = key_metrics[0]
            result["key_metrics"] = {
                "pe_ratio": km.get("peRatio"),
                "ev_to_ebitda": km.get("enterpriseValueOverEBITDA"),
                "ev_to_revenue": km.get("evToSales"),
                "pb_ratio": km.get("pbRatio"),
            }

        return result
