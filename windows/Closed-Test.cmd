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
set "tool=%out%\lean-c-closed.exe"
set "driver=Windows\lean.exe"
ver
ver >"%out%\Report.txt"
echo Output in "%CD%\%out%"
echo [1/3] Rebuilding the compiler from four assembly files
for /f "usebackq tokens=1,2" %%A in ("Sources\OBJECTS.txt") do (
  Windows\lean-assemble.exe --expect %%B "Sources\%%A.s" "%out%\%%A.o" || goto done
  Windows\lean-object.exe --image "%out%\%%A.o" "%out%\%%A.s" || goto done
  fc.exe /b "Sources\%%A.s" "%out%\%%A.s" >nul || goto done
)
set "pin="
set /p pin=<"Sources\IMAGE.txt"
if not defined pin goto done
Windows\lean-link.exe --expect "%pin%" win_start "%tool%" "%out%\system.o" "%out%\main.o" "%out%\uint64-compiler.o" "%out%\sha256.o" || goto done
fc.exe /b "%tool%" Windows\lean-c-closed.exe >nul || goto done
echo PASS - rebuilt compiler and four object files.>>"%out%\Report.txt"
echo [2/3] Regenerating a comparison and character predicate
set "src=Mathlib\Basic\Sign\Defs.c"
call :build SignCmp lp_mathlib_SignType_instLinearOrder___lam__2 || goto done
set "src=ProofWidgets\Data\Html\Jsx.c"
call :build JsxChar lp_proofwidgets_ProofWidgets_Jsx_jsxText___lam__2 || goto done
echo PASS - both programs, assembly, COFF, PE and negative inputs.>>"%out%\Report.txt"
echo [3/3] Testing all nine sign comparisons and the five forbidden characters
for %%A in (0 1 2) do for %%B in (0 1 2) do call :sign %%A %%B || goto done
for %%X in (36 60 62 123 125) do call :char %%X 0 || goto done
for %%X in (0 32 47 65 945 1114111 4294967295) do call :char %%X 1 || goto done
call :char 4294967332 0 || goto done
fc.exe /b Expected\Cases-CRLF.txt "%out%\Actual.txt" >nul || goto done
echo PASS - all 22 answers including narrowing and non-ASCII values.>>"%out%\Report.txt"
type "%out%\Report.txt"
type "%out%\Actual.txt"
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
fc.exe /b "%d%\Code.s" "Selected\Windows\%~1.s" >nul || exit /b 1
"%tool%" --object %key% "%src%" "%d%\Direct.o" || exit /b 1
fc.exe /b "%d%\Direct.o" "Selected\Windows\%~1.o" >nul || exit /b 1
"%driver%" --disassemble-u64-o "%d%\Direct.o" >"%d%\Recovered.s" || exit /b 1
fc.exe /b "%d%\Code.s" "%d%\Recovered.s" >nul || exit /b 1
"%driver%" --assemble-u64 "%d%\Recovered.s" "%d%\Again.o" || exit /b 1
fc.exe /b "%d%\Direct.o" "%d%\Again.o" >nul || exit /b 1
"%tool%" --program %key% "%src%" "%d%\Direct.exe" || exit /b 1
"%driver%" --link-u64-o "%d%\Again.o" "%d%\Linked.exe" || exit /b 1
fc.exe /b "%d%\Linked.exe" "%d%\Direct.exe" >nul || exit /b 1
fc.exe /b "%d%\Linked.exe" "Windows\%~1.exe" >nul || exit /b 1
"%tool%" --object %key%___boxed "%src%" "%d%\bad.o" >"%d%\Rejected.txt" 2>&1
if not "%errorlevel%"=="1" exit /b 1
if exist "%d%\bad.o" exit /b 1
exit /b 0

:sign
"%out%\WSignCmp\Linked.exe" %1 %2 >"%out%\Value.txt" || exit /b 1
set "actual="
set /p actual=<"%out%\Value.txt"
if not defined actual exit /b 1
>>"%out%\Actual.txt" echo %1 %2 %actual%
exit /b 0

:char
"%out%\WJsxChar\Linked.exe" %1 >"%out%\Value.txt" || exit /b 1
set "actual="
set /p actual=<"%out%\Value.txt"
if not "%actual%"=="%2" exit /b 1
>>"%out%\Actual.txt" echo %1 %actual%
exit /b 0
