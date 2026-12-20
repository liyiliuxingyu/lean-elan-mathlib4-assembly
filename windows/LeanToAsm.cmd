@echo off
setlocal DisableDelayedExpansion
set "PYTHONUTF8=1"
python.exe -B "%~dp0lab.py" %*
set "rc=%errorlevel%"
if /i not "%~1"=="--batch" pause
exit /b %rc%
