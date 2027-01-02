@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "errorlevel="
set "rc=1"
set "out="
call :reserve || goto done
set "TEMP=%CD%\%out%"
set "TMP=%TEMP%"
ver >"%out%\Report.txt"
echo Results in "%CD%\%out%"
echo [1/4] Check programs, data and expected responses
@CHECK@
echo PASS - verified file hashes.>>"%out%\Report.txt"
echo [2/4] Rebuild the two native reader objects
for %%F in (Windows Linux) do (
  Windows\lean-fieldview.exe build "%%F\Review.field64" "%out%\%%F.o" || goto done
  fc.exe /b "%%F\Review.o" "%out%\%%F.o" >nul || goto done
)
echo PASS - both COFF and ELF objects reproduced.>>"%out%\Report.txt"
echo [3/4] Compare all 585804 declarations and individual rows
set "scan=Windows\lean-proof-scan.exe"
"%scan%" <Review.bin >"%out%\Counts.txt" || goto done
fc.exe /b Example\Expected.txt "%out%\Counts.txt" >nul || goto done
for %%I in (0 1 10 386682 585803) do (
  "%scan%" %%I <Review.bin >"%out%\Row%%I.txt" || goto done
  fc.exe /b "Example\Row%%I.txt" "%out%\Row%%I.txt" >nul || goto done
)
"%scan%" 0 <Example\Damaged.bin >"%out%\Bad.txt" 2>"%out%\Error.txt"
if not "%errorlevel%"=="4" goto done
for %%I in ("%out%\Bad.txt") do if not %%~zI==0 goto done
type "%out%\Counts.txt"
echo PASS - all totals, five examples and a damaged report.>>"%out%\Report.txt"
echo [4/4] Run the assembly kernel on 56 real declarations
set "LEAN_PATH="
Windows\lean-v5-depth.exe --explain --packed-library <Example\Examples.bin >"%out%\Strict.tsv" 2>"%out%\Strict.err"
if not "%errorlevel%"=="1" goto done
Windows\lean-v5-depth.exe --with-propext --packed-library <Example\Examples.bin >"%out%\Direct.tsv" 2>"%out%\Direct.err"
if not "%errorlevel%"=="1" goto done
for %%M in (Strict Direct) do (
  for %%I in ("%out%\%%M.err") do if not %%~zI==0 goto done
  fc.exe /b "Example\%%M.tsv" "%out%\%%M.tsv" >nul || goto done
)
echo PASS - 12 unconditional, 2 requiring propext and 42 unsupported in the sample.>>"%out%\Report.txt"
set "rc=0"
:done
if defined out if exist "%out%\Report.txt" type "%out%\Report.txt"
if not "%rc%"=="0" echo FAIL - inspect the last attempted step.
if /i not "%~1"=="--batch" pause
popd
exit /b %rc%

:check
Windows\VerifyAssembly.exe --batch --sum "%~1" >"%out%\Digest.txt" || exit /b 1
findstr.exe /x /l /c:"SHA-256 %~2" "%out%\Digest.txt" >nul || exit /b 1
exit /b 0

:reserve
set "RANDOM="
set "attempt=0"
:another
set /a attempt+=1 >nul
if %attempt% gtr 48 exit /b 1
set "out=Check-%RANDOM%-%RANDOM%"
mkdir "%out%" 2>nul && exit /b 0
if exist "%out%" goto another
set "out="
exit /b 1
