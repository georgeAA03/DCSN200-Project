@echo off
title DCSN 200 - One-Time Setup
cd /d "%~dp0"

echo ============================================
echo   DCSN 200 - Bliss Market Project Setup
echo   Run this ONCE to install everything
echo ============================================
echo.

echo Checking for Python...
where python >nul 2>nul
if errorlevel 1 goto NO_PYTHON

echo Python found. Installing dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt

echo.
echo ============================================
echo   Setup complete!
echo ============================================
echo.
echo To run the apps, just double-click:
echo   RUN_DIGITAL_TWIN.bat      - Phase 1 Digital Twin
echo   RUN_STAFFING_HELPER.bat   - Phase 2 Staffing Tool
echo.
echo No further setup needed.
echo.
goto END

:NO_PYTHON
echo Python not found. Installing via winget...
winget install Python.Python.3.12 --accept-source-agreements --accept-package-agreements
echo.
echo Python installed! Please CLOSE and REOPEN this window, then run SETUP.bat again.
pause
exit /b

:END
pause