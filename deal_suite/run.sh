#!/usr/bin/env bash
# Run Deal Analysis Suite (uses python3 -m so pip/streamlit need not be on PATH)
cd "$(dirname "$0")"
python3 -m pip install -q -r requirements.txt
exec python3 -m streamlit run app.py
