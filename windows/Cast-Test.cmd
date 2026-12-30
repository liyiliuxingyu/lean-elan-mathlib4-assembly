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
set "tool=%out%\lean-c-tags.exe"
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
fc.exe /b "%tool%" Windows\lean-c-tags.exe >nul || goto done
echo PASS - rebuilt compiler and three object files.>>"%out%\Report.txt"
set "key=lp_mathlib_Mathlib_Tactic_DepRewrite_instDecidableLECastMode"
set "src=Mathlib\Tactic\DepRewrite.c"
echo [2/3] Compiling the original Mathlib comparison and an internal helper
"%tool%" --asm %key% "%src%" >"%out%\CastMode.s" || goto done
fc.exe /b "%out%\CastMode.s" Selected\Windows\CastMode.s >nul || goto done
"%tool%" --object %key% "%src%" "%out%\Direct.o" || goto done
fc.exe /b "%out%\Direct.o" Selected\Windows\CastMode.o >nul || goto done
"%driver%" --disassemble-u64-o "%out%\Direct.o" >"%out%\Recovered.s" || goto done
fc.exe /b "%out%\CastMode.s" "%out%\Recovered.s" >nul || goto done
"%driver%" --assemble-u64 "%out%\Recovered.s" "%out%\Again.o" || goto done
fc.exe /b "%out%\Direct.o" "%out%\Again.o" >nul || goto done
"%tool%" --program %key% "%src%" "%out%\Direct.exe" || goto done
"%driver%" --link-u64-o "%out%\Again.o" "%out%\Linked.exe" || goto done
fc.exe /b "%out%\Linked.exe" "%out%\Direct.exe" >nul || goto done
fc.exe /b "%out%\Linked.exe" Windows\CastMode.exe >nul || goto done
echo PASS - helper, assembly, COFF and PE.>>"%out%\Report.txt"
echo [3/3] Checking four original modes, byte conversions and object refusal
call :test 0 0 1 || goto done
call :test 0 1 1 || goto done
call :test 1 0 0 || goto done
call :test 1 1 1 || goto done
fc.exe /b Expected\Rows-CRLF.txt "%out%\Rows.txt" >nul || goto done
call :test 2 0 0 || goto done
call :test 255 255 1 || goto done
call :test 256 0 1 || goto done
call :test 257 256 0 || goto done
"%tool%" --object lp_mathlib_Mathlib_Tactic_DepRewrite_CastMode_toNat "%src%" "%out%\bad.o" >"%out%\Rejected.txt" 2>&1
if not "%errorlevel%"=="1" goto done
if exist "%out%\bad.o" goto done
echo PASS - four Lean cases, four byte controls and a rejected object entry.>>"%out%\Report.txt"
type "%out%\Report.txt"
set "rc=0"
:done
if not "%rc%"=="0" echo FAIL - keep this folder and the last report.
echo Results in "%CD%\%out%"
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:test
"%out%\Linked.exe" %~1 %~2 >"%out%\Value-%~1-%~2.txt" || exit /b 1
fc.exe /b "%out%\Value-%~1-%~2.txt" "Expected\%~3.txt" >nul || exit /b 1
set "actual="
set /p actual=<"%out%\Value-%~1-%~2.txt"
if not defined actual exit /b 1
if "%~1"=="0" >>"%out%\Rows.txt" echo %~1 %~2 %actual%
if "%~1"=="1" >>"%out%\Rows.txt" echo %~1 %~2 %actual%
exit /b 0
