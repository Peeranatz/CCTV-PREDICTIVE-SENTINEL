@echo off
echo.
echo  ================================================
echo    CCTV PREDICTIVE SENTINEL -- SETUP (Windows)
echo    DENSO Smart Safe Hackathon 2026
echo  ================================================
echo.

echo [1/5] Checking Python...
python --version >nul 2>&1
if errorlevel 1 (echo ERROR: Python not found & pause & exit /b 1)
python --version
echo OK

echo [2/5] Creating venv...
if not exist "venv\" (python -m venv venv && echo OK) else (echo Already exists)

echo [3/5] Activating venv...
call venv\Scripts\activate.bat

echo [4/5] Installing dependencies...
python -m pip install --upgrade pip -q
pip install -r requirements.txt
echo OK

echo [5/5] Creating runtime directories...
if not exist "data\"        mkdir data
if not exist "logs\"        mkdir logs
if not exist "screenshots\" mkdir screenshots
type nul > data\.gitkeep
type nul > logs\.gitkeep
type nul > screenshots\.gitkeep
echo OK

echo.
echo  ================================================
echo    SETUP COMPLETE!
echo  ================================================
echo.
echo  Activate  : venv\Scripts\activate
echo  Pipeline  : python main.py --demo
echo  Dashboard : streamlit run src\dashboard\app.py
echo              http://localhost:8501
echo  Tests     : pytest tests\ -v
echo  ================================================
pause