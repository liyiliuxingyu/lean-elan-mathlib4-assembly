@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "PATH=%SystemRoot%\System32"
set "previousBlank="
set "action=--theorem"
set "example=Eq.symm"
if /i "%~1"=="--module" set "action=--proofs"
if /i "%~1"=="--module" set "example=m007978"
if /i "%~1"=="--prefix" set "action=--prefix"
if /i "%~1"=="--prefix" set "example=Bool.bne"
echo LeanAsm / 585804 saved theorem records / 12120 modules
echo Exact names are case sensitive. Examples: Eq.symm  Nat.add_comm  Set.ext
echo.
:prompt
set "answer="
set /p "answer=%action% [%example%]  (/m module, /n name, /p prefix, /q quit): "
if not defined answer if defined previousBlank goto finish
set "previousBlank="
if not defined answer set "previousBlank=1"
if not defined answer set "answer=%example%"
setlocal EnableDelayedExpansion
if /i "!answer!"=="/q" goto finish
if /i "!answer!"=="/n" goto name
if /i "!answer!"=="/p" goto prefix
if /i "!answer!"=="/m" goto units
echo.
echo Unit columns: ID, module, Windows / Linux instructions, Windows / Linux relocations
".\lean-module.exe" !action! ".\Theorems.tsv" "!answer!"
if not errorlevel 1 goto more
if not "!errorlevel!"=="2" goto failed
:more
echo.
endlocal
goto prompt
:units
endlocal
set "action=--proofs"
set "example=m007978"
goto prompt
:name
endlocal
set "action=--theorem"
set "example=Eq.symm"
goto prompt
:prefix
endlocal
set "action=--prefix"
set "example=Bool.bne"
goto prompt
:failed
echo Check the input and extract the entire package before retrying.
popd
pause
exit /b 1
:finish
popd
exit /b 0
