@echo off
REM Start DocLens on Windows. Needs Python, Ollama running, and: py -m pip install -r requirements.txt
py -m streamlit run "%~dp0streamlit_app.py"
