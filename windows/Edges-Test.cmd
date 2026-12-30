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
set "read=%out%\lean-edges.exe"
set "solve=%out%\lean-axioms.exe"
ver
ver >"%out%\Report.txt"
echo Results in "%CD%\%out%"
echo [1/6] Checking file hashes
if not exist SHA256SUMS.txt goto done
for /f "usebackq tokens=1,2" %%A in ("SHA256SUMS.txt") do (
    Windows\VerifyAssembly.exe --batch --sum "%%B" >"%out%\Hash.txt" || goto done
    findstr.exe /l /x /c:"SHA-256 %%A" "%out%\Hash.txt" >nul || goto done
)
echo PASS - file hashes checked.>>"%out%\Report.txt"
echo [2/6] Rebuilding two native tools
for /f "usebackq tokens=1,2" %%A in ("Sources\Windows\OBJECTS.txt") do (
    Windows\lean-assemble.exe --expect %%B "Sources\Windows\%%A.s" "%out%\%%A.o" || goto done
    Windows\lean-object.exe --image "%out%\%%A.o" "%out%\%%A.s" || goto done
    fc.exe /b "Sources\Windows\%%A.s" "%out%\%%A.s" >nul || goto done
)
set "pin="
set /p pin=<"Sources\Windows\Edges.txt"
if not defined pin goto done
Windows\lean-link.exe --expect "%pin%" win_start "%read%" "%out%\system.o" "%out%\edges.o" "%out%\catalog_memory.o" || goto done
fc.exe /b "%read%" Windows\lean-edges.exe >nul || goto done
set "pin="
set /p pin=<"Sources\Windows\Axioms.txt"
if not defined pin goto done
Windows\lean-link.exe --expect "%pin%" win_start "%solve%" "%out%\axioms.o" "%out%\sha256.o" || goto done
fc.exe /b "%solve%" Windows\lean-axioms.exe >nul || goto done
echo PASS - rebuilt both tools from five COFF objects.>>"%out%\Report.txt"
echo [3/6] Reading the import order and ten declarations
"%read%" --modules Modules Init.Core >"%out%\Modules.txt" || goto done
fc.exe /b "%out%\Modules.txt" Expected\Modules.txt >nul || goto done
for /f "usebackq tokens=1,2,3" %%A in ("Expected\Names.txt") do (
    "%read%" --refs "Modules\Init\%%B.olean" "%%C" >"%out%\%%A.tsv" || goto done
    fc.exe /b "%out%\%%A.tsv" "Expected\%%A.tsv" >nul || goto done
)
echo PASS - six modules and ten declarations.>>"%out%\Report.txt"
echo [4/6] Generating the graph from public, server and private module files
"%read%" --graph Modules Init.Core >"%out%\Init.bin" || goto done
Windows\VerifyAssembly.exe --batch --sum "%out%\Init.bin" >"%out%\Hash.txt" || goto done
set "pin="
set /p pin=<"Expected\Graph.sha256"
if not defined pin goto done
findstr.exe /l /x /c:"SHA-256 %pin%" "%out%\Hash.txt" >nul || goto done
echo PASS - 4504 declarations, 662 theorem records and 48227 direct references.>>"%out%\Report.txt"
echo [5/6] Checking the reachable axioms and a shortest path
"%solve%" --digest "%out%\Init.bin" >"%out%\Masks.txt" || goto done
"%solve%" --table "%out%\Init.bin" >"%out%\Init.tsv" || goto done
"%solve%" --path 7 Quot.sound "%out%\Init.bin" >"%out%\Path.tsv" || goto done
for %%K in (Masks.txt Init.tsv Path.tsv) do (
    fc.exe /b "%out%\%%K" "Expected\%%K" >nul || goto done
)
type "%out%\Funext.tsv"
type "%out%\Path.tsv"
echo PASS - axiom masks, table and path to Quot.sound.>>"%out%\Report.txt"
echo [6/6] Checking refusals
"%read%" --refs Modules\Init\Core.olean Bogus.name >"%out%\Absent.tsv" 2>"%out%\Miss.txt"
if not "%errorlevel%"=="1" goto done
"%read%" --graph Modules Init/Prelude >"%out%\Wrong.bin" 2>"%out%\Invalid.txt"
if not "%errorlevel%"=="2" goto done
"%read%" --refs Expected\Init.tsv Bool >"%out%\Bad.tsv" 2>"%out%\Format.txt"
if not "%errorlevel%"=="2" goto done
for %%F in ("%out%\Absent.tsv" "%out%\Wrong.bin" "%out%\Bad.tsv") do if %%~zF NEQ 0 goto done
echo PASS - no partial output for three invalid requests.>>"%out%\Report.txt"
set "rc=0"
:done
if "%rc%"=="0" type "%out%\Report.txt"
if not "%rc%"=="0" echo FAIL - keep the output directory for diagnosis.
echo Results in "%CD%\%out%"
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%
