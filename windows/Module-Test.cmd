@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "rc=1"
set "batch="
if /i "%~1"=="--batch" set "batch=1"
pushd "%~dp0" || goto end
set "out=Test-%RANDOM%-%RANDOM%"
mkdir "%out%" || goto fail
set "fc=%SystemRoot%\System32\fc.exe"
".\lean-module.exe" --help >nul || goto fail
".\lean-module.exe" --verify-all "Example.zip" || goto fail
".\lean-module.exe" --find "Example.zip" "mo.u" || goto fail
".\lean-module.exe" --verify "Example.zip" "Demo.Unit" || goto fail
".\lean-module.exe" --extract "Example.zip" "m000000" "%out%\Demo" || goto fail
"%fc%" /b "Example.s" "%out%\Demo\Code.s" >nul || goto fail
"%fc%" /b "Example.o" "%out%\Demo\Module.o" >nul || goto fail
"%fc%" /b "Example.txt" "%out%\Demo\Listing.txt" >nul || goto fail
".\lean-module.exe" --extract "Example.zip" "Demo.Unit" "%out%\Demo" >nul 2>&1
if not "%errorlevel%"=="1" goto fail
"%fc%" /b "Example.o" "%out%\Demo\Module.o" >nul || goto fail
".\lean-module.exe" --extract "Example.zip" "Missing" "%out%\Invalid" >nul 2>&1
if not "%errorlevel%"=="1" goto fail
if exist "%out%\Invalid" goto fail
".\lean-module.exe" --extract "Example.txt" "m000000" "%out%\Invalid" >nul 2>&1
if not "%errorlevel%"=="1" goto fail
if exist "%out%\Invalid" goto fail
".\lean-module.exe" --verify-all "Example.txt" >nul 2>&1
if not "%errorlevel%"=="1" goto fail
ver
echo PASS - native ZIP search, verification, extraction, exact bytes and negative checks
echo Saved results in %out%
set "rc=0"
goto done
:fail
echo FAIL - extract the complete package to a writable folder and try again.
:done
popd
:end
if not defined batch pause
exit /b %rc%
