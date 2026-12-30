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
set "tool=%out%\lean-span.exe"
ver
ver >"%out%\Report.txt"
echo Results in "%CD%\%out%"
echo [1/4] Rebuilding the Windows tool from two x86-64 assembly sources
for /f "usebackq tokens=1,2" %%A in ("Sources\Windows\OBJECTS.txt") do (
    Windows\lean-assemble.exe --expect %%B "Sources\Windows\%%A.s" "%out%\%%A.o" || goto done
    Windows\lean-object.exe --image "%out%\%%A.o" "%out%\%%A.s" || goto done
    fc.exe /b "Sources\Windows\%%A.s" "%out%\%%A.s" >nul || goto done
)
set "pin="
set /p pin=<"Sources\Windows\IMAGE.txt"
if not defined pin goto done
Windows\lean-link.exe --expect "%pin%" win_start "%tool%" "%out%\span.o" "%out%\sha256.o" || goto done
fc.exe /b "%tool%" Windows\lean-span.exe >nul || goto done
echo PASS - lean-span from two reassembled COFF objects.>>"%out%\Report.txt"
echo [2/4] Recovering the same Lean module from COFF and ELF
Windows\lean-object.exe Windows\Basic.o "%out%\Windows.s" || goto done
Windows\lean-assemble.exe "%out%\Windows.s" "%out%\Windows.o" || goto done
Windows\lean-elf.exe --recover Linux\Basic.o "%out%\Linux.s" || goto done
Windows\lean-elf.exe "%out%\Linux.s" "%out%\Linux.o" || goto done
for %%T in (Windows Linux) do (
    fc.exe /b "%out%\%%T.s" "%%T\Recovered.s" >nul || goto done
    fc.exe /b "%out%\%%T.o" "%%T\Basic.o" >nul || goto done
)
echo PASS - complete module restored on both targets.>>"%out%\Report.txt"
echo [3/4] Comparing every range, code hash and the 36-byte function
for %%T in (Windows Linux) do (
    "%tool%" --table "%out%\%%T.o" >"%out%\%%T.tsv" || goto done
    fc.exe /b "%out%\%%T.tsv" "%%T\Functions.tsv" >nul || goto done
    "%tool%" --find xor3 "%out%\%%T.o" >"%out%\%%T-find.tsv" || goto done
    fc.exe /b "%out%\%%T-find.tsv" "%%T\Find.tsv" >nul || goto done
    "%tool%" --show lp_mathlib_Bool_xor3 "%out%\%%T.o" >"%out%\%%T.txt" || goto done
    fc.exe /b "%out%\%%T.txt" "%%T\Code.txt" >nul || goto done
    type "%out%\%%T.txt"
)
echo PASS - ranges, digests and hex output on both platforms.>>"%out%\Report.txt"
echo [4/4] Checking an absent symbol and an invalid object
"%tool%" --show xor3 Windows\Basic.o >"%out%\None.tsv" 2>"%out%\Miss.txt"
if not "%errorlevel%"=="1" goto done
"%tool%" --table Basic.c >"%out%\Bad.tsv" 2>"%out%\Format.txt"
if not "%errorlevel%"=="4" goto done
for %%F in ("%out%\None.tsv" "%out%\Bad.tsv") do if %%~zF NEQ 0 goto done
echo PASS - no partial output for invalid input or missing names.>>"%out%\Report.txt"
set "rc=0"
:done
if "%rc%"=="0" type "%out%\Report.txt"
if not "%rc%"=="0" echo FAIL - keep the output directory for diagnosis.
echo Results in "%CD%\%out%"
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%
