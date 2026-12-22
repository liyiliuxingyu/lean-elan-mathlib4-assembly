@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
for %%I in ("..\Lean-4.39") do set "LEAN_SYSROOT=%%~fI"
set "LEAN_PATH="
set "LEAN_SRC_PATH="
set "LEAN_NUM_THREADS=1"
set "LEANASM_RESERVE_MIB=0"
set "R=Replay-%RANDOM%-%RANDOM%"
if exist "%R%" goto failed
mkdir "%R%" || goto failed
set "TEMP=%CD%\%R%"
set "TMP=%TEMP%"
if not exist "%LEAN_SYSROOT%\OFFLINE.json" goto failed
ReplayModules.exe --self-test >"%R%\Controls.tsv" 2>"%R%\Controls.log" || goto failed
type "%R%\Controls.log"
findstr.exe /b /l /c:"Accepted 1 modules" "%R%\Controls.log" >nul || goto failed
ReplayModules.exe Init.Core >"%R%\Init.Core.tsv" 2>"%R%\Init.Core.log" || goto failed
findstr.exe /b /l /c:"Accepted 6 modules" "%R%\Init.Core.log" >nul || goto failed
type "%R%\Init.Core.tsv"
echo PASS - valid and invalid proofs tested. Reports in %R%.
if /i not "%~1"=="--all" goto success
set "LEANASM_RESERVE_MIB=1536"
echo Full replay may take hours. Monitor Mathlib.tsv in %R%.
call :run Mathlib Mathlib || goto failed
call :run Lake Lake.All LakeMain || goto failed
call :run Leanc Leanc || goto failed
call :run LeanChecker LeanChecker || goto failed
call :run LeanExport LeanExport || goto failed
call :run LeanIR LeanIR || goto failed
echo PASS - all six import groups accepted. Dependencies overlap across groups.
:success
set "code=0"
goto finish
:failed
echo FAIL - check %R% and the adjacent Lean-4.39 directory.
set "code=1"
:finish
if /i not "%~1"=="--batch" if /i not "%~2"=="--batch" pause
popd
exit /b %code%
:run
echo Replaying %~1
ReplayModules.exe %~2 %~3 >"%R%\%~1.tsv" 2>"%R%\%~1.log" || exit /b 1
type "%R%\%~1.log"
exit /b 0
