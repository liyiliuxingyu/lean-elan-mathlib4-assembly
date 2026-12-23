@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "LEAN_RECURSION_COUNT="
set "LEAN_SYSROOT="
set "LEAN_PATH="
set "LEAN_SRC_PATH="
set "ELAN_TOOLCHAIN="
set "LEAN_NUM_THREADS=1"
set "report=Test-%RANDOM%-%RANDOM%"
if exist "%report%" goto failed
mkdir "%report%" || goto failed
set "ELAN_HOME=%CD%\%report%\home"
set "HOME=%CD%\%report%"
set "USERPROFILE=%HOME%"
set "TEMP=%HOME%"
set "TMP=%TEMP%"
set "APPDATA=%HOME%\Roaming"
set "LOCALAPPDATA=%HOME%\Local"
mkdir "%ELAN_HOME%" || goto failed
mkdir "%APPDATA%" || goto failed
mkdir "%LOCALAPPDATA%" || goto failed
bin\elan.exe --version >"%report%\Elan.txt" || goto failed
findstr.exe /c:"4.2.4" "%report%\Elan.txt" >nul || goto failed
type "%report%\Elan.txt"
bin\elan.exe toolchain list >"%report%\List.txt" || goto failed
findstr.exe /c:"no installed toolchains" "%report%\List.txt" >nul || goto failed
for %%d in ("..\Lean-4.39") do set "ELAN_TOOLCHAIN=%%~fd"
if not exist "%ELAN_TOOLCHAIN%\bin\lean.exe" goto missing
if not exist "%ELAN_TOOLCHAIN%\bin\lake.exe" goto missing
bin\elan.exe dump-state --no-net >"%report%\State.json" || goto failed
bin\elan.exe which lean >"%report%\Which.txt" || goto failed
bin\lean.exe --print-prefix >"%report%\Prefix.txt" || goto failed
bin\lean.exe --version >"%report%\Proxy.txt" || goto failed
bin\elan.exe run "%ELAN_TOOLCHAIN%" lean --version >"%report%\Run.txt" || goto failed
"%ELAN_TOOLCHAIN%\bin\lean.exe" --version >"%report%\Direct.txt" || goto failed
fc.exe /b "%report%\Proxy.txt" "%report%\Direct.txt" >nul || goto failed
fc.exe /b "%report%\Run.txt" "%report%\Direct.txt" >nul || goto failed
type "%report%\Proxy.txt"
bin\lake.exe --version || goto failed
bin\lean.exe -j1 --run examples\Platform.lean 100 >"%report%\Program.txt" || goto failed
set "answer="
for /f "usebackq delims=" %%v in ("%report%\Program.txt") do set "answer=%%v"
if not "%answer%"=="142" goto failed
bin\lean.exe -j1 examples\Rejected.lean >"%report%\Rejected.txt" 2>&1
if not "%errorlevel%"=="1" goto failed
findstr.exe /c:"Type mismatch" "%report%\Rejected.txt" >nul || goto failed
echo PASS - Elan local toolchain, Lean and Lake proxies. Results in %report%.
set "code=0"
goto finish
:missing
echo Place Elan-4.2.4 next to the complete Lean-4.39 folder.
:failed
echo FAIL - see %report%. This test requires modern Windows x64.
set "code=1"
:finish
if /i not "%~1"=="--batch" pause
popd
exit /b %code%
