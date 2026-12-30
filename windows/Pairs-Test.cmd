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
set "tool=%out%\lean-c-pair.exe"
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
fc.exe /b "%tool%" Windows\lean-c-pair.exe >nul || goto done
echo PASS - rebuilt compiler and three object files.>>"%out%\Report.txt"
echo [2/3] Compiling four exports from two pairs of Lean modules
call :compile TraceFailure lp_mathlib___private_Init_Data_Array_Basic_0__Array_forIn_x27Unsafe_loop___at___00__private_Mathlib_Tactic_DefEqAbuse_0__Mathlib_Tactic_DefEqAbuse_analyzeTraces_spec__0___lam__0 Mathlib\Tactic\DefEqAbuse.c Lean\Message.c Mathlib\Basic\Sign\Defs.c || goto done
call :compile TraceSuccess lp_mathlib___private_Init_Data_Array_Basic_0__Array_forIn_x27Unsafe_loop___at___00__private_Mathlib_Tactic_DefEqAbuse_0__Mathlib_Tactic_DefEqAbuse_analyzeTraces_spec__0___lam__1 Mathlib\Tactic\DefEqAbuse.c Lean\Message.c Mathlib\Basic\Sign\Defs.c || goto done
call :compile Different lp_mathlib_List_signVariations___redArg___lam__0 Mathlib\Data\List\SignVariations.c Mathlib\Basic\Sign\Defs.c Lean\Message.c || goto done
call :compile Nonzero lp_mathlib_List_signVariations___redArg___lam__1 Mathlib\Data\List\SignVariations.c Mathlib\Basic\Sign\Defs.c Lean\Message.c || goto done
echo [3/3] Running each linked program on all valid constructor tags
for %%N in (0 1 2) do (
  call :expect TraceFailure 0 %%N 1 || goto done
  call :expect TraceSuccess 0 %%N 0 || goto done
  call :expect Nonzero 1 %%N 0 || goto done
  for %%M in (0 1 2) do call :expect Different 1 %%N %%M %%M || goto done
)
echo PASS - 18 results, four wrong providers refused.>>"%out%\Report.txt"
type "%out%\Report.txt"
set "rc=0"
:done
if not "%rc%"=="0" echo FAIL - see files in "%out%".
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:compile
set "dir=%out%\%~1"
mkdir "%dir%" || exit /b 1
"%tool%" --asm %~2 "%~3" "%~4" >"%dir%\Code.s" || exit /b 1
fc.exe /b "%dir%\Code.s" "Selected\Windows\%~1.s" >nul || exit /b 1
"%tool%" --object %~2 "%~3" "%~4" "%dir%\Direct.o" || exit /b 1
"%driver%" --disassemble-u64-o "%dir%\Direct.o" >"%dir%\Recovered.s" || exit /b 1
fc.exe /b "%dir%\Code.s" "%dir%\Recovered.s" >nul || exit /b 1
"%driver%" --assemble-u64 "%dir%\Recovered.s" "%dir%\Rebuilt.o" || exit /b 1
fc.exe /b "%dir%\Direct.o" "%dir%\Rebuilt.o" >nul || exit /b 1
fc.exe /b "%dir%\Direct.o" "Selected\Windows\%~1.o" >nul || exit /b 1
"%tool%" --program %~2 "%~3" "%~4" "%dir%\Program.exe" || exit /b 1
"%driver%" --link-u64-o "%dir%\Rebuilt.o" "%dir%\Linked.exe" || exit /b 1
fc.exe /b "%dir%\Program.exe" "%dir%\Linked.exe" >nul || exit /b 1
fc.exe /b "%dir%\Program.exe" "Windows\%~1.exe" >nul || exit /b 1
"%tool%" --program %~2 "%~3" "%~5" "%dir%\Bad.exe" 2>"%dir%\Wrong.txt"
if not "%errorlevel%"=="1" exit /b 1
if exist "%dir%\Bad.exe" exit /b 1
for %%F in ("%dir%\Wrong.txt") do if %%~zF EQU 0 exit /b 1
echo PASS - %~1 assembly, COFF and EXE.>>"%out%\Report.txt"
exit /b 0

:expect
set "want=%~2"
if "%~3"=="%~4" set /a want=1-%~2 >nul
"%out%\%~1\Linked.exe" %~3 %~5 >"%out%\%~1\%~3-%~4.txt" || exit /b 1
fc.exe /b "%out%\%~1\%~3-%~4.txt" "Expected\%want%.txt" >nul || exit /b 1
exit /b 0
