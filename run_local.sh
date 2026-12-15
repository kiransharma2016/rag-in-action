#!/usr/bin/env bash
# Start DocLens on macOS/Linux. Needs Python, Ollama running, and: pip install -r requirements.txt
cd "$(dirname "$0")" && python3 -m streamlit run streamlit_app.py
