@echo off
setlocal
title Stock Market Dashboard
cd /d "%~dp0"

echo ==============================================
echo   Stock Market Dashboard
echo ==============================================
echo.

rem ---- 1. Find Python ----
set "PY="
where python >nul 2>nul && set "PY=python"
if not defined PY where py >nul 2>nul && set "PY=py -3"
if not defined PY goto nopython

%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
if errorlevel 1 goto oldpython
echo Python found:
%PY% --version

rem ---- 2. Install libraries if something is missing ----
%PY% -c "import streamlit, pandas, numpy, plotly, yfinance" >nul 2>nul
if not errorlevel 1 goto launch
echo.
echo Installing the required libraries. This can take a few minutes the first time.
echo Internet connection is needed for this step.
echo.
%PY% -m pip install --upgrade pip >nul 2>nul
%PY% -m pip install -r requirements.txt
if errorlevel 1 goto pipfail

:launch
rem ---- 3. Skip Streamlit's first-run e-mail question ----
set "CRED=%USERPROFILE%\.streamlit\credentials.toml"
if exist "%CRED%" goto start
if not exist "%USERPROFILE%\.streamlit" mkdir "%USERPROFILE%\.streamlit"
> "%CRED%" echo [general]
>> "%CRED%" echo email = ""

:start
echo.
echo Starting the dashboard. Your web browser will open in a moment.
echo Keep this window open while you use the dashboard.
echo To stop the dashboard, close this window or press Ctrl+C.
echo.
%PY% -m streamlit run app.py
if errorlevel 1 goto runfail
goto end

:nopython
echo [ERROR] Python was not found on this computer.
echo.
echo   1. Download Python 3 from https://www.python.org/downloads/
echo   2. During installation, tick "Add python.exe to PATH".
echo   3. Run this file again.
goto fail

:oldpython
echo [ERROR] Python could not be started, or its version is older than 3.10.
If you only see a Microsoft Store window, install Python from python.org instead.
echo Please install a newer Python from https://www.python.org/downloads/
goto fail

:pipfail
echo.
echo [ERROR] The libraries could not be installed.
echo Please check your internet connection and run this file again.
echo You can also try typing:   pip install -r requirements.txt
goto fail

:runfail
echo.
echo [ERROR] The dashboard stopped with an error. Please read the message above.
echo If the port is busy, close other dashboard windows and try again.
goto fail

:fail
echo.
pause
exit /b 1

:end
endlocal
