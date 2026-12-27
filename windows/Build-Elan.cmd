@echo off
setlocal DisableDelayedExpansion
set "rc=1"
set "PATH=%SystemRoot%\System32"
set "LANG=C"
set "LC_ALL=C"
set "RANDOM="
set "tries=0"
pushd "%~dp0" || exit /b 1
if not "%~2"=="" goto usage
if /i "%~1"=="--check" goto check
if /i "%~1"=="--batch" goto build
if not "%~1"=="" goto usage
:build
if not exist "Elan-Windows-Images\ld.rsp" goto incomplete
if not exist "bin\ld.exe" goto incomplete
:choose
set /a tries+=1 >nul
if %tries% GTR 32 goto done
set "RUN=Elan-%RANDOM%-%RANDOM%"
if exist "%RUN%" goto choose
echo [1/3] Assembling 785 sources and building archives...
"bin\lean-pack.exe" --elan "Elan-Windows-Images" "%RUN%" || goto done
pushd "%RUN%" || goto done
if not exist "ld.rsp" goto failed
echo [2/3] Linking Windows x64 with GNU ld...
"..\bin\ld.exe" @ld.rsp || goto failed
if not exist "elan.exe" goto failed
echo [3/3] Checking SHA-256 and running the version command...
"%SystemRoot%\System32\certutil.exe" -hashfile "elan.exe" SHA256 >"Elan-SHA256.txt" || goto failed
"%SystemRoot%\System32\findstr.exe" /i /x "cf8c1fdcc323a0b27360a2881a7da6809ab9fb2f6b6482ecfa22f5850e780fdc" "Elan-SHA256.txt" >nul || goto failed
set "ELAN_HOME=%CD%\LocalElan"
set "ELAN_TOOLCHAIN="
".\elan.exe" --version || goto failed
popd
echo PASS - %RUN%\elan.exe
set "rc=0"
goto done
:check
"bin\lean-pack.exe" --check-elan "Elan-Windows-Images"
set "rc=%errorlevel%"
goto done
:failed
popd
goto done
:incomplete
echo Please extract the entire Elan-Rebuild folder before running this command.
goto done
:usage
echo Build-Elan.cmd [--batch or --check]
:done
if not "%rc%"=="0" echo Build failed. Discard incomplete output and check the files and folder permissions.
popd
if "%~1"=="" pause
exit /b %rc%
