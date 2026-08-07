# Deal Analysis Suite

Unified Streamlit application combining three investment banking models:

- **DCF + Comps** — intrinsic valuation and peer benchmarking
- **LBO Model** — PE returns analysis (IRR, MOIC, debt schedule)
- **M&A Accretion / Dilution** — strategic buyer EPS impact

Outputs flow through shared session state into a consolidated **Deal Summary** memo with football field chart, viability scorecard, and master Excel export.

## Quick Start

```bash
cd deal_suite
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py
```

## Recommended Workflow

1. **DCF + Comps** — Establish valuation. Enter company basics, run DCF, optionally run comps (requires [FMP API key](https://financialmodelingprep.com)). Click **Save to Deal Summary** to push target company data and DCF outputs to shared state.

2. **LBO Model** — Model PE returns. Target EBITDA, revenue, net debt, and tax rate auto-fill from DCF if saved. Click **Save to Deal Summary** for IRR, MOIC, entry EV, and max entry multiple at 20% IRR.

3. **M&A Accretion / Dilution** — Evaluate strategic buyer EPS impact. Target share price and shares outstanding link from DCF; enterprise value references LBO if available. Click **Save to Deal Summary** for accretion metrics and breakeven offer price.

4. **Deal Summary** — View transaction overview, extended football field (DCF, comps, LBO ceiling, strategic breakeven), returns vs. accretion, traffic-light scorecard, and **Export Full Deal Memo to Excel**.

## Project Structure

```
deal_suite/
├── app.py                  # st.navigation entry point
├── home.py                 # Landing page
├── run.sh                  # Launcher script
├── requirements.txt
├── pages/
│   ├── dcf_comps.py
│   ├── lbo_model.py
│   ├── accretion_dilution.py
│   └── deal_summary.py
├── shared/
│   ├── state.py            # Shared session state
│   ├── formatters.py
│   ├── export.py           # Master Excel export
│   ├── calculations.py
│   └── import_bootstrap.py
├── logic/
│   ├── ma_analyzer/        # A/D model logic
│   ├── lbo/                # LBO model logic
│   └── dcf_comps/          # DCF + Comps logic
└── assets/
    └── style.css
```

## Shared Session State

| Key | Purpose |
|-----|---------|
| `TARGET_COMPANY` | Name, revenue, EBITDA, net debt, shares, price, tax rate |
| `DEAL_STRUCTURE` | EV, entry multiple, premium, financing mix |
| `DCF_OUTPUTS` | Implied price range, EV, WACC |
| `LBO_OUTPUTS` | IRR, MOIC, entry/exit EV, max entry multiple |
| `AD_OUTPUTS` | Pro forma EPS, accretion %, breakeven price |

Fields auto-populated from another model show a green **Linked from [Model]** badge.

## Sidebar

- Model status indicators (complete / pending)
- FMP API key (DCF + Comps page)
- Per-model inputs in each page sidebar

## Notes

- Each model page works standalone — no need to run all three.
- Comps requires a free FMP API key; DCF runs fully offline.
- Logic modules are unmodified calculation code; only the Streamlit UI layer was adapted.
