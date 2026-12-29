@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "rc=1"
set "batch="
if /i "%~1"=="--batch" set "batch=1"
pushd "%~dp0" || goto end
set "out=Test-%RANDOM%-%RANDOM%"
mkdir "%out%" || goto fail
set "fc=%SystemRoot%\System32\fc.exe"
".\lean-elf.exe" --recover "Example.o" "%out%\Example.s" || goto fail
"%fc%" /b "Example.s" "%out%\Example.s" >nul || goto fail
".\lean-elf.exe" --listing "Example.o" "%out%\Example.txt" || goto fail
"%fc%" /b "Example.txt" "%out%\Example.txt" >nul || goto fail
".\lean-elf.exe" "%out%\Example.s" "%out%\Rebuilt.o" || goto fail
"%fc%" /b "Example.o" "%out%\Rebuilt.o" >nul || goto fail
".\lean-elf.exe" --check "Example.s" "Example.o" || goto fail
".\lean-elf.exe" --listing "Example.o" "%out%\Example.txt" >nul 2>&1
if not "%errorlevel%"=="1" goto fail
"%fc%" /b "Example.txt" "%out%\Example.txt" >nul || goto fail
".\lean-elf.exe" --recover "Example.s" "%out%\Invalid.s" >nul 2>&1
if not "%errorlevel%"=="1" goto fail
if exist "%out%\Invalid.s" goto fail
".\lean-elf.exe" "Example.txt" "%out%\Invalid.o" >nul 2>&1
if not "%errorlevel%"=="1" goto fail
if exist "%out%\Invalid.o" goto fail
ver
echo PASS - x64 ELF recovery, listing, exact bytes and negative checks
echo Saved results in %out%
set "rc=0"
goto done
:fail
echo FAIL - extract the full package to a writable folder and run again.
:done
popd
:end
if not defined batch pause
exit /b %rc%
