@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
if "%~1"=="" goto usage
set "lib=%~f1"
if not exist "%lib%\Mathlib.olean" goto usage
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "rc=1"
set "out=Graphs-%RANDOM%-%RANDOM%"
mkdir "%out%" 2>nul || goto done
set "TEMP=%CD%\%out%"
set "TMP=%TEMP%"
echo Results in "%CD%\%out%"
ver >"%out%\Report.txt"
set /a total=0 >nul
for /f "usebackq tokens=1,2,3,4,*" %%A in ("Expected\Groups.txt") do (
    echo Reading %%E
    Windows\lean-edges.exe --modules "%lib%" %%E >"%out%\%%A.mods" || goto done
    Windows\VerifyAssembly.exe --batch --sum "%out%\%%A.mods" >"%out%\Hash.txt" || goto done
    findstr.exe /l /x /c:"SHA-256 %%B" "%out%\Hash.txt" >nul || goto done
    Windows\lean-edges.exe --graph "%lib%" %%E >"%out%\%%A.bin" || goto done
    Windows\VerifyAssembly.exe --batch --sum "%out%\%%A.bin" >"%out%\Hash.txt" || goto done
    findstr.exe /l /x /c:"SHA-256 %%C" "%out%\Hash.txt" >nul || goto done
    Windows\lean-axioms.exe --digest "%out%\%%A.bin" >"%out%\%%A.txt" || goto done
    for %%Z in ("%out%\%%A.txt") do if %%~zZ NEQ 65 goto done
    findstr.exe /l /b /c:"%%D" "%out%\%%A.txt" >nul || goto done
    echo PASS - %%A order, graph and axiom sets.>>"%out%\Report.txt"
    set /a total+=1 >nul
)
if not "%total%"=="7" goto done
Windows\lean-axioms.exe --path 213440 Classical.choice "%out%\Mathlib.bin" >"%out%\Prime.tsv" || goto done
findstr.exe /l /c:"Nat.exists_infinite_primes" "%out%\Prime.tsv" >nul || goto done
type "%out%\Prime.tsv"
echo PASS - found a path from Nat.exists_infinite_primes to Classical.choice.>>"%out%\Report.txt"
set "rc=0"
:done
if "%rc%"=="0" type "%out%\Report.txt"
if not "%rc%"=="0" echo FAIL - keep the output directory for diagnosis.
echo Results in "%CD%\%out%"
popd
if /i not "%~2"=="--batch" pause
exit /b %rc%
:usage
echo Pass the full path to the matching lib\lean directory as argument 1.
exit /b 2
