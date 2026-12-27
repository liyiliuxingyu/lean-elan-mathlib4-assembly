@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "TEMP=%CD%"
set "TMP=%TEMP%"
set "count=4"
if exist "Elan-4.2.4\" set "count=5"
if exist "Elan-Rebuild\" set /a count+=1 >nul
if exist "Lean-Rebuild\" set /a count+=1 >nul
set "next=5"
if exist "Elan-4.2.4\" set "next=6"
echo [1/%count%] Portable assembly tools
call :suite "LeanAsm-Windows-x64" "Win7-Test.cmd" || goto failed
echo [2/%count%] Lean, Mathlib and Lake
call :suite "Lean-4.39" "Offline-Test.cmd" || goto failed
echo [3/%count%] Lean to C, assembly and executable
call :suite "Lean-Builder" "Builder-Test.cmd" || goto failed
echo [4/%count%] Kernel replay
call :suite "Kernel-Replay" "Replay-Test.cmd" || goto failed
if exist "Elan-4.2.4\" (
    echo [5/%count%] Elan and local toolchain proxies
    call :suite "Elan-4.2.4" "Elan-Test.cmd" || goto failed
)
if exist "Elan-Rebuild\" (
    echo [%next%/%count%] Rebuild Elan from assembly
    call :suite "Elan-Rebuild" "Build-Elan.cmd" || goto failed
)
if exist "Lean-Rebuild\" (
    echo [%count%/%count%] Rebuild Lean and 8 more programs from assembly
    call :suite "Lean-Rebuild" "Build-Lean.cmd" || goto failed
)
if "%count%"=="7" goto seven
if "%count%"=="4" goto base
if "%count%"=="6" goto all
echo PASS - all five Windows suites. For a Windows 7 test use the portable folder on Windows 7.
goto passed
:seven
echo PASS - all seven Windows suites. For a Windows 7 test use the portable folder on Windows 7.
goto passed
:all
echo PASS - all six Windows suites. For a Windows 7 test use the portable folder on Windows 7.
goto passed
:base
echo PASS - all four Windows suites. For a Windows 7 test use the portable folder on Windows 7.
:passed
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
