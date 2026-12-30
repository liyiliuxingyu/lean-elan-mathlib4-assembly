@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "batch="
if /i "%~1"=="--batch" set "batch=1"
pushd "%~dp0" || exit /b 1
set "PATH=%SystemRoot%\System32"
set "root=Build-%RANDOM%-%RANDOM%"
mkdir "%root%" || goto failed
set "TEMP=%CD%\%root%"
set "TMP=%TEMP%"
set "ELAN_HOME=%TEMP%\elan-home"
set "log=%root%\Build.log"
ver >"%log%" || goto failed
echo Windows x64 assembly rebuild
echo See %log% for details.

echo [1/3] Rebuilding from the three supplied tools...
set "tools=bin"
set "dest=%root%\First"
call :build >>"%log%" 2>&1 || goto failed
echo [2/3] Rebuilding again with the first generation...
set "tools=%root%\First\bin"
set "dest=%root%\Second"
call :build >>"%log%" 2>&1 || goto failed
echo [3/3] Checking both generations and compiling Lean examples...
call :compare >>"%log%" 2>&1 || goto failed
call :examples >>"%log%" 2>&1 || goto failed
echo PASS - 157 AMD64 COFF objects, 38 linked PE programs and 7 aliases in each generation.>"%root%\MATCH.txt"
echo PASS - both generations matched each other and the three supplied tools.>>"%root%\MATCH.txt"
echo PASS - Mix 7 2 = 22, Mix5 7 2 = 32, Fibonacci 10 = 55.>>"%root%\MATCH.txt"
type "%root%\MATCH.txt"
echo Results in %root%
popd
if not defined batch pause
exit /b 0

:build
mkdir "%dest%" || exit /b 1
for %%D in (obj bin test elan) do mkdir "%dest%\%%D" || exit /b 1
set /a count=0 >nul
for /f "usebackq skip=1 tokens=1,2" %%A in ("OBJECTS.tsv") do (
    echo Assembling %%A
    "%tools%\lean-assemble.exe" --expect %%B "Sources\%%A.s" "%dest%\obj\%%A.o" || exit /b 1
    "%tools%\lean-object.exe" --image "%dest%\obj\%%A.o" "%dest%\obj\%%A.s" || exit /b 1
    fc.exe /b "Sources\%%A.s" "%dest%\obj\%%A.s" >nul || exit /b 1
    set /a count+=1 >nul
)
if not "%count%"=="157" exit /b 1
call "Link-All.cmd" || exit /b 1
for %%T in (lean-assemble lean-object lean-link) do (
    fc.exe /b "bin\%%T.exe" "%dest%\bin\%%T.exe" >nul || exit /b 1
)
exit /b 0

:compare
for /f "usebackq skip=1 tokens=1" %%A in ("OBJECTS.tsv") do (
    fc.exe /b "%root%\First\obj\%%A.o" "%dest%\obj\%%A.o" >nul || exit /b 1
)
set /a count=0 >nul
for %%D in (bin test elan) do (
    for %%F in ("%root%\First\%%D\*.exe") do (
        fc.exe /b "%%F" "%dest%\%%D\%%~nxF" >nul || exit /b 1
        set /a count+=1 >nul
    )
)
if not "%count%"=="45" exit /b 1
exit /b 0

:examples
"%dest%\bin\lean.exe" --version || exit /b 1
"%dest%\bin\selftest.exe" || exit /b 1
"%dest%\bin\lean-math-check.exe" || exit /b 1
"%dest%\elan\elan-asm-descriptor.exe" dir leanprover/lean4:v4.39.0 || exit /b 1
"%dest%\bin\mathlib-pairing.exe" fib 10 >"%root%\Fib.txt" || exit /b 1
"%SystemRoot%\System32\fc.exe" /b "Expected\Fib.txt" "%root%\Fib.txt" >nul || exit /b 1
for %%K in (Mix Mix5) do (
    "%dest%\bin\lean.exe" --compile-u64 "%%K.lean" >"%root%\%%K.s" || exit /b 1
    "%dest%\bin\lean.exe" --assemble-u64 "%root%\%%K.s" "%root%\%%K.o" || exit /b 1
    "%dest%\bin\lean.exe" --compile-u64-o "%%K.lean" "%root%\%%K-direct.o" || exit /b 1
    fc.exe /b "%root%\%%K.o" "%root%\%%K-direct.o" >nul || exit /b 1
    "%dest%\bin\lean.exe" --link-u64-o "%root%\%%K.o" "%root%\%%K.exe" || exit /b 1
    "%dest%\bin\lean.exe" --compile-u64-exe "%%K.lean" "%root%\%%K-direct.exe" || exit /b 1
    fc.exe /b "%root%\%%K.exe" "%root%\%%K-direct.exe" >nul || exit /b 1
    "%root%\%%K.exe" 7 2 >"%root%\%%K.txt" || exit /b 1
)
"%SystemRoot%\System32\fc.exe" /b "Expected\Mix.txt" "%root%\Mix.txt" >nul || exit /b 1
"%SystemRoot%\System32\fc.exe" /b "Expected\Mix5.txt" "%root%\Mix5.txt" >nul || exit /b 1
exit /b 0

:failed
echo FAIL - no new MATCH.txt. Check %root%\Build.log
popd
if not defined batch pause
exit /b 1
