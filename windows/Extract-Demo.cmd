@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "rc=1"
pushd "%~dp0" || goto end
set "out=Demo-%RANDOM%-%RANDOM%"
".\lean-module.exe" --extract "Example.zip" "Demo.Unit" "%out%" || goto done
echo Read %out%\Listing.txt to see the bytes and instructions.
echo Edit %out%\Code.s to change the assembly.
echo Use %out%\Module.o for binary comparisons.
set "rc=0"
if /i not "%~1"=="--batch" start "" "%SystemRoot%\explorer.exe" "%CD%\%out%"
:done
popd
:end
if /i not "%~1"=="--batch" pause
exit /b %rc%
