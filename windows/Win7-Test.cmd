@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "log=WinCheck-OS-%RANDOM%-%RANDOM%.txt"
if exist "%log%" goto nofile
ver >"%log%"
if errorlevel 1 goto nofile
>>"%log%" echo Architecture %PROCESSOR_ARCHITECTURE% %PROCESSOR_ARCHITEW6432%
"%~dp0WinCheck.exe" --batch >>"%log%" 2>&1
set "rc=%errorlevel%"
>>"%log%" echo WinCheck exit code %rc%
type "%log%"
echo.
echo Report in %log%
goto done
:nofile
echo Cannot create a report in this directory.
ver
"%~dp0WinCheck.exe" --batch
set "rc=%errorlevel%"
:done
if not "%rc%"=="0" echo Test failed. Extract the whole ZIP on Windows x64 and try a short path.
if /i not "%~1"=="--batch" pause
popd
exit /b %rc%
