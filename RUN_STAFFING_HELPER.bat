@echo off
title DCSN 200 - Staffing Helper (Bliss Market)
cd /d "%~dp0"

echo ============================================
echo   DCSN 200 - Staffing Decision Tool
echo   Bliss Market Checkout Process
echo   Team: George, Ghida, Omar
echo ============================================
echo.
echo Checking for Python...

where python >nul 2>nul
if errorlevel 1 goto NO_PYTHON

echo Python found. Starting Staffing Helper...
echo A browser window will open at http://localhost:8501
echo Close this window to stop the app.
echo.

python -m streamlit run app_owner.py --server.headless false --browser.gatherUsageStats false
goto END

:NO_PYTHON
echo Python not found. Installing via winget...
winget install Python.Python.3.12 --accept-source-agreements --accept-package-agreements
echo.
echo Python installed. Please RESTART this script.
pause
exit /b

:END
pause