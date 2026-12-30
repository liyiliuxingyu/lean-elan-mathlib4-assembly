@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "rc=1"
set "out=Check-%RANDOM%-%RANDOM%"
mkdir "%out%" 2>nul || goto done
set "TEMP=%CD%\%out%"
set "TMP=%TEMP%"
set "tool=%out%\lean-axioms.exe"
ver
ver >"%out%\Report.txt"
echo Results in "%CD%\%out%"
echo [1/5] Checking all source files, graphs, programs and offline pages
for /f "usebackq tokens=1,2" %%A in ("SHA256SUMS.txt") do (
    Windows\VerifyAssembly.exe --batch --sum "%%B" >"%out%\Hash.txt" || goto done
    findstr.exe /l /x /c:"SHA-256 %%A" "%out%\Hash.txt" >nul || goto done
)
echo PASS - checked all entries in SHA256SUMS.txt.>>"%out%\Report.txt"
echo [2/5] Rebuilding the Windows tool from two x86-64 assembly sources
for /f "usebackq tokens=1,2" %%A in ("Sources\Windows\OBJECTS.txt") do (
    Windows\lean-assemble.exe --expect %%B "Sources\Windows\%%A.s" "%out%\%%A.o" || goto done
    Windows\lean-object.exe --image "%out%\%%A.o" "%out%\%%A.s" || goto done
    fc.exe /b "Sources\Windows\%%A.s" "%out%\%%A.s" >nul || goto done
)
set "pin="
set /p pin=<"Sources\Windows\IMAGE.txt"
if not defined pin goto done
Windows\lean-link.exe --expect "%pin%" win_start "%tool%" "%out%\axioms.o" "%out%\sha256.o" || goto done
fc.exe /b "%tool%" Windows\lean-axioms.exe >nul || goto done
echo PASS - lean-axioms from two reassembled COFF objects.>>"%out%\Report.txt"
echo [3/5] Computing axiom sets from direct edges in all six imports plus the small sample
for %%G in (Init Mathlib Lake Leanc LeanChecker LeanExport LeanIR) do (
    "%tool%" --digest "Graphs\%%G.bin" >"%out%\%%G.txt" || goto done
    fc.exe /b "%out%\%%G.txt" "Expected\%%G.txt" >nul || goto done
    echo PASS - %%G matches the checked mask stream.>>"%out%\Report.txt"
)
echo [4/5] Comparing individual records and shortest paths
"%tool%" --table Graphs\Init.bin >"%out%\Init.tsv" || goto done
"%tool%" --show 965 Graphs\Mathlib.bin >"%out%\Add.tsv" || goto done
"%tool%" --find List.zipWith.eq_def Graphs\Mathlib.bin >"%out%\Same.tsv" || goto done
"%tool%" --show 1730 Graphs\Lake.bin >"%out%\Other.tsv" || goto done
"%tool%" --path 1438 Classical.choice Graphs\Mathlib.bin >"%out%\Choice.tsv" || goto done
"%tool%" --path 213440 Classical.choice Graphs\Mathlib.bin >"%out%\Prime.tsv" || goto done
"%tool%" --path 7 Quot.sound Graphs\Init.bin >"%out%\Quot.tsv" || goto done
"%tool%" --path 240 propext Graphs\Init.bin >"%out%\Ext.tsv" || goto done
"%tool%" --routes Classical.choice Graphs\Mathlib.bin >"%out%\Routes.bin" || goto done
Windows\VerifyAssembly.exe --batch --sum "%out%\Routes.bin" >"%out%\Hash.txt" || goto done
set "pin="
set /p pin=<"Expected\Next.sha256"
if not defined pin goto done
findstr.exe /l /x /c:"SHA-256 %pin%" "%out%\Hash.txt" >nul || goto done
for %%K in (Init Add Same Other Choice Prime Quot Ext) do (
    fc.exe /b "%out%\%%K.tsv" "Expected\%%K.tsv" >nul || goto done
)
type "%out%\Prime.tsv"
echo PASS - eight text reports and all Mathlib-group next hops for Classical.choice.>>"%out%\Report.txt"
echo [5/5] Checking absent paths and malformed input
"%tool%" --path 1730 Classical.choice Graphs\Lake.bin >"%out%\None.tsv" 2>"%out%\Miss.txt"
if not "%errorlevel%"=="1" goto done
"%tool%" --masks Expected\Init.tsv >"%out%\Bad.bin" 2>"%out%\Format.txt"
if not "%errorlevel%"=="4" goto done
for %%F in ("%out%\None.tsv" "%out%\Bad.bin") do if %%~zF NEQ 0 goto done
echo PASS - no partial output on absent paths or invalid input.>>"%out%\Report.txt"
set "rc=0"
:done
if "%rc%"=="0" type "%out%\Report.txt"
if not "%rc%"=="0" echo FAIL - keep the output directory for diagnosis.
echo Results in "%CD%\%out%"
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%
