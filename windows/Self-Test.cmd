@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "batch="
if /i "%~1"=="--batch" set "batch=1"
pushd "%~dp0" || exit /b 1
set "PATH=%SystemRoot%\System32"
set "out=Objects-%RANDOM%-%RANDOM%"
mkdir "%out%" || goto failed
set "TEMP=%CD%\%out%"
set "TMP=%TEMP%"
ver >"%out%\Build.log" || goto failed
set /a count=0 >nul
echo Rebuilding 160 AMD64 COFF objects from Intel assembly.
echo Log in %out%\Build.log
for /f "usebackq skip=1 tokens=1,2,3,4" %%A in ("OBJECTS.tsv") do (
    if exist "%out%\%%A.o" goto failed
    echo %%A>>"%out%\Build.log"
    "bin\lean-assemble.exe" --expect %%B "Sources\%%A.s" "%out%\%%A.o" >>"%out%\Build.log" 2>&1 || goto failed
    "bin\lean-object.exe" --image "%out%\%%A.o" "%out%\%%A.s" >>"%out%\Build.log" 2>&1 || goto failed
    fc.exe /b "Sources\%%A.s" "%out%\%%A.s" >nul || goto failed
    set /a count+=1 >nul
)
if not "%count%"=="160" goto failed
echo PASS - %count% COFF objects matched their SHA-256 and all sources matched byte for byte.>"%out%\MATCH.txt"
echo No generated object was executed.>>"%out%\MATCH.txt"
type "%out%\MATCH.txt"
echo Output in %out%
popd
if not defined batch pause
exit /b 0
:failed
echo FAIL - stopped before publishing MATCH.txt. See %out%\Build.log
popd
if not defined batch pause
exit /b 1
