@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "rc=1"
set "batch="
set "input=%~f1"
if /i "%~2"=="--batch" set "batch=1"
pushd "%~dp0" || goto end
if not defined input set "input=%CD%\Example.o"
set "out=Inspection-%RANDOM%-%RANDOM%"
mkdir "%out%" || goto fail
".\lean-elf.exe" --listing "%input%" "%out%\Listing.txt" || goto fail
".\lean-elf.exe" --recover "%input%" "%out%\Code.s" || goto fail
".\lean-elf.exe" --check "%out%\Code.s" "%input%" || goto fail
".\lean-elf.exe" "%out%\Code.s" "%out%\Rebuilt.o" || goto fail
"%SystemRoot%\System32\fc.exe" /b "%input%" "%out%\Rebuilt.o" >nul || goto fail
echo PASS - Code.s and Listing.txt are ready in %out%
set "rc=0"
if not defined batch start "" "%SystemRoot%\explorer.exe" "%CD%\%out%"
goto done
:fail
echo FAIL - use an exported LeanAsm x64 ELF module and a writable folder.
:done
popd
:end
if not defined batch pause
exit /b %rc%
