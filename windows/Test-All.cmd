@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "TEMP=%CD%"
set "TMP=%TEMP%"
echo [1/4] Portable assembly tools
call :suite "LeanAsm-Windows-x64" "Win7-Test.cmd" || goto failed
echo [2/4] Lean, Mathlib and Lake
call :suite "Lean-4.39" "Offline-Test.cmd" || goto failed
echo [3/4] Lean to C, assembly and executable
call :suite "Lean-Builder" "Builder-Test.cmd" || goto failed
echo [4/4] Kernel replay
call :suite "Kernel-Replay" "Replay-Test.cmd" || goto failed
echo PASS - all four Windows suites. For a Windows 7 test use the portable folder on Windows 7.
set "code=0"
goto finish
:failed
echo FAIL - see the last section above. Run from a writable folder on modern Windows x64.
set "code=1"
:finish
if /i not "%~1"=="--batch" pause
popd
exit /b %code%
:suite
pushd "%~1" || exit /b 2
call ".\%~2" --batch
set "rc=%errorlevel%"
popd
exit /b %rc%
