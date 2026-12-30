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
set "tool=%out%\lean-c-ctz.exe"
set "driver=Windows\lean.exe"
ver
ver >"%out%\Report.txt"
echo Output in "%CD%\%out%"
echo [1/3] Rebuilding the compiler from three assembly files
for /f "usebackq tokens=1,2" %%A in ("Sources\OBJECTS.txt") do (
  Windows\lean-assemble.exe --expect %%B "Sources\%%A.s" "%out%\%%A.o" || goto done
  Windows\lean-object.exe --image "%out%\%%A.o" "%out%\%%A.s" || goto done
  fc.exe /b "Sources\%%A.s" "%out%\%%A.s" >nul || goto done
)
set "pin="
set /p pin=<"Sources\IMAGE.txt"
if not defined pin goto done
Windows\lean-link.exe --expect "%pin%" win_start "%tool%" "%out%\system.o" "%out%\main.o" "%out%\uint64-compiler.o" || goto done
fc.exe /b "%tool%" Windows\lean-c-ctz.exe >nul || goto done
echo PASS - rebuilt compiler and three object files.>>"%out%\Report.txt"
set "src=Batteries\Data\Float\Basic.c"
echo [2/3] Rebuilding the two trailing-zero functions from Batteries
call :build 64 lp_batteries___private_Batteries_Data_Float_Basic_0__Float_toRatParts_x27_trailingZeros || goto done
call :build 32 lp_batteries___private_Batteries_Data_Float_Basic_0__Float32_toRatParts_x27_trailingZeros || goto done
echo PASS - two loops, assembly, COFF and PE.>>"%out%\Report.txt"
echo [3/3] Testing counters, narrowing, guarded zero and boxed refusal
for %%F in ("Examples.txt") do if %%~zF NEQ 290 goto done
set "rows=0"
for /f "usebackq tokens=1,2,3,4" %%A in ("Examples.txt") do (
  call :test %%A %%B %%C || goto done
  set /a "rows+=1" >nul
)
if not "%rows%"=="16" goto done
fc.exe /b Expected\Examples-CRLF.txt "%out%\Examples.txt" >nul || goto done
echo PASS - 16 edge cases, including guarded zero and wraparound, and two boxed refusals.>>"%out%\Report.txt"
type "%out%\Report.txt"
type "%out%\Examples.txt"
set "rc=0"
:done
if not "%rc%"=="0" echo FAIL - keep this folder and the last report.
echo Results in "%CD%\%out%"
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:build
set "key=%~2"
set "d=%out%\W%~1"
mkdir "%d%" || exit /b 1
"%tool%" --asm %key% "%src%" >"%d%\Code.s" || exit /b 1
fc.exe /b "%d%\Code.s" "Selected\Windows\Ctz%~1.s" >nul || exit /b 1
"%tool%" --object %key% "%src%" "%d%\Direct.o" || exit /b 1
fc.exe /b "%d%\Direct.o" "Selected\Windows\Ctz%~1.o" >nul || exit /b 1
"%driver%" --disassemble-u64-o "%d%\Direct.o" >"%d%\Recovered.s" || exit /b 1
fc.exe /b "%d%\Code.s" "%d%\Recovered.s" >nul || exit /b 1
"%driver%" --assemble-u64 "%d%\Recovered.s" "%d%\Again.o" || exit /b 1
fc.exe /b "%d%\Direct.o" "%d%\Again.o" >nul || exit /b 1
"%tool%" --program %key% "%src%" "%d%\Direct.exe" || exit /b 1
"%driver%" --link-u64-o "%d%\Again.o" "%d%\Linked.exe" || exit /b 1
fc.exe /b "%d%\Linked.exe" "%d%\Direct.exe" >nul || exit /b 1
fc.exe /b "%d%\Linked.exe" "Windows\Ctz%~1.exe" >nul || exit /b 1
"%tool%" --object %key%___boxed "%src%" "%d%\bad.o" >"%d%\Rejected.txt" 2>&1
if not "%errorlevel%"=="1" exit /b 1
if exist "%d%\bad.o" exit /b 1
exit /b 0

:test
"%out%\W%~1\Linked.exe" %~2 %~3 >"%out%\Value.txt" || exit /b 1
set "actual="
set /p actual=<"%out%\Value.txt"
if not defined actual exit /b 1
>>"%out%\Examples.txt" echo %~1 %~2 %~3 %actual%
exit /b 0
