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
set "tool=%out%\lean-c-u64.exe"
set "driver=Windows\lean.exe"
ver
ver >"%out%\Report.txt"
echo Results in "%CD%\%out%"
echo [1/4] Rebuilding the C reader from three assembly files
for /f "usebackq tokens=1,2" %%A in ("Sources\OBJECTS.txt") do (
    Windows\lean-assemble.exe --expect %%B "Sources\%%A.s" "%out%\%%A.o" || goto done
    Windows\lean-object.exe --image "%out%\%%A.o" "%out%\%%A.s" || goto done
    fc.exe /b "Sources\%%A.s" "%out%\%%A.s" >nul || goto done
)
set "pin="
set /p pin=<"Sources\IMAGE.txt"
if not defined pin goto done
Windows\lean-link.exe --expect "%pin%" win_start "%tool%" "%out%\system.o" "%out%\main.o" "%out%\uint64-compiler.o" || goto done
fc.exe /b Windows\lean-c-u64.exe "%tool%" >nul || goto done
echo PASS - compiler rebuilt from assembly.>>"%out%\Report.txt"
echo [2/4] Generating assembly, COFF and EXE from Lean compiler output
call :compile Mix l_mix Arith || goto done
call :compile Changed l_mix Changed || goto done
call :compile Six l_six Arith || goto done
call :compile Quotient l_quotient Arith || goto done
fc.exe /b "%out%\Mix\Direct.o" "%out%\Changed\Direct.o" >nul
if not "%errorlevel%"=="1" goto done
echo [3/4] Running the rebuilt programs
"%driver%" --compile-u64-exe Example\Mix.lean "%out%\Original.exe" || goto done
"%out%\Original.exe" 7 2 >"%out%\Original.txt" || goto done
"%out%\Mix\Linked.exe" 7 2 >"%out%\Mix.txt" || goto done
fc.exe /b "%out%\Mix.txt" "%out%\Original.txt" >nul || goto done
"%out%\Changed\Linked.exe" 7 2 >"%out%\Changed.txt" || goto done
"%out%\Six\Linked.exe" 2 3 5 7 11 13 >"%out%\Six.txt" || goto done
"%out%\Quotient\Linked.exe" 17 0 >"%out%\Zero.txt" || goto done
"%out%\Quotient\Linked.exe" 17 3 >"%out%\Divide.txt" || goto done
copy /b "%out%\Mix.txt"+"%out%\Changed.txt"+"%out%\Six.txt"+"%out%\Zero.txt"+"%out%\Divide.txt" "%out%\Actual.txt" >nul || goto done
fc.exe /b "%out%\Actual.txt" Example\Answers.txt >nul || goto done
echo Mix 7 2 yields 22. Changing 3ULL to 5ULL yields 32.
echo PASS - matches the direct Lean path, one edit, six arguments and division by zero.>>"%out%\Report.txt"
echo [4/4] Refusing unsupported or missing exports
for %%N in (l_guarded l_nested l_missing) do (
    call :refuse %%N || goto done
)
echo PASS - generated C to COFF, four assembly and link checks, results 22 and 32, six arguments, division by zero and three rejections.>>"%out%\Report.txt"
set "rc=0"
:done
if "%rc%"=="0" type "%out%\Report.txt"
if not "%rc%"=="0" echo FAIL - see the last step above.
echo Results in "%CD%\%out%"
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:compile
set "dir=%out%\%~1"
mkdir "%dir%" || exit /b 1
"%tool%" --asm %~2 "Example\%~3.c" >"%dir%\Code.s" || exit /b 1
"%tool%" --object %~2 "Example\%~3.c" "%dir%\Direct.o" || exit /b 1
"%driver%" --disassemble-u64-o "%dir%\Direct.o" >"%dir%\Recovered.s" || exit /b 1
fc.exe /b "%dir%\Code.s" "%dir%\Recovered.s" >nul || exit /b 1
"%driver%" --assemble-u64 "%dir%\Recovered.s" "%dir%\Rebuilt.o" || exit /b 1
fc.exe /b "%dir%\Direct.o" "%dir%\Rebuilt.o" >nul || exit /b 1
"%tool%" --program %~2 "Example\%~3.c" "%dir%\Program.exe" || exit /b 1
"%driver%" --link-u64-o "%dir%\Rebuilt.o" "%dir%\Linked.exe" || exit /b 1
fc.exe /b "%dir%\Program.exe" "%dir%\Linked.exe" >nul || exit /b 1
echo PASS - %~1 assembly, object and executable.>>"%out%\Report.txt"
exit /b 0

:refuse
"%tool%" --program %~1 Example\Arith.c "%out%\Invalid.exe" 2>"%out%\%~1.txt"
if not "%errorlevel%"=="1" exit /b 1
if exist "%out%\Invalid.exe" exit /b 1
for %%F in ("%out%\%~1.txt") do if %%~zF EQU 0 exit /b 1
exit /b 0
