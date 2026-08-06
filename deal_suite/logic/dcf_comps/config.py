"""Application configuration and constants."""

# FMP API key — set here or override via Streamlit sidebar
FMP_API_KEY = ""

FMP_BASE_URL = "https://financialmodelingprep.com/api"

# Default assumptions
DEFAULT_ERP = 5.5
DEFAULT_TERMINAL_GROWTH = 2.5
DEFAULT_TAX_RATE = 21.0

# DCF projection horizon
PROJECTION_YEARS = 5

# Sensitivity grid parameters
WACC_SENSITIVITY_BPS = 100  # ±100 bps
WACC_SENSITIVITY_STEP = 50  # 50 bps steps
TERMINAL_GROWTH_SENSITIVITY = 0.5  # ±0.5%
TERMINAL_GROWTH_STEP = 0.25  # 0.25% steps
EXIT_MULTIPLE_SENSITIVITY_PCT = 0.20  # ±20% around base multiple

# Terminal value warning threshold
TV_PCT_WARNING_THRESHOLD = 80.0

# Football field styling
FOOTBALL_FIELD_BAR_COLOR = "rgba(173, 216, 230, 0.8)"
FOOTBALL_FIELD_CURRENT_PRICE_COLOR = "#E74C3C"
