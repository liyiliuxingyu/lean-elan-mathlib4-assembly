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
set "tool=%out%\lean-c-scalar.exe"
set "driver=Windows\lean.exe"
ver
ver >"%out%\Report.txt"
echo Results in "%CD%\%out%"
set "link=%out%\lean-link-scalar.exe"
echo [1/5] Rebuilding the reader, linker and table entry from six assembly files
call :assemble Compiler || goto done
call :assemble Link || goto done
set "pin="
set /p pin=<"Sources\Compiler\IMAGE.txt"
if not defined pin goto done
Windows\lean-link.exe --expect "%pin%" win_start "%tool%" "%out%\system.o" "%out%\main.o" "%out%\uint64-compiler.o" || goto done
fc.exe /b "%tool%" Windows\lean-c-scalar.exe >nul || goto done
set "pin="
set /p pin=<"Sources\Link\IMAGE.txt"
if not defined pin goto done
Windows\lean-link.exe --expect "%pin%" win_start "%link%" "%out%\linker.o" "%out%\sha256.o" || goto done
fc.exe /b "%link%" Windows\lean-link-scalar.exe >nul || goto done
"%link%" --expect "%pin%" win_start "%out%\Second.exe" "%out%\linker.o" "%out%\sha256.o" || goto done
fc.exe /b "%link%" "%out%\Second.exe" >nul || goto done
echo PASS - six objects, scalar compiler and two linker generations.>>"%out%\Report.txt"
echo [2/5] Compiling actual Mathlib.Data.UInt exports from input.c
for %%N in (Upper Lower Alpha Digit Alphanum) do (
    call :compile %%N lp_mathlib_UInt8_isASCII%%N || goto done
)
call :compile ToChar lp_mathlib_UInt8_toChar || goto done
echo [3/5] Linking six separately compiled functions into a single executable
set "pin="
set /p pin=<"Sources\Link\TABLE.txt"
if not defined pin goto done
"%link%" --expect "%pin%" win_start "%out%\Byte-Table.exe" "%out%\entry.o" --group Upper "%out%\Upper\Rebuilt.o" --end --group Lower "%out%\Lower\Rebuilt.o" --end --group Alpha "%out%\Alpha\Rebuilt.o" --end --group Digit "%out%\Digit\Rebuilt.o" --end --group Alphanum "%out%\Alphanum\Rebuilt.o" --end --group ToChar "%out%\ToChar\Rebuilt.o" --end || goto done
fc.exe /b "%out%\Byte-Table.exe" Windows\Byte-Table.exe >nul || goto done
echo PASS - linked PE matches the GNU build byte for byte.>>"%out%\Report.txt"
echo [4/5] Checking all 256 inputs against a Lean 4.39 reference
"%out%\Byte-Table.exe" >"%out%\Actual.txt" || goto done
fc.exe /b "%out%\Actual.txt" Expected.txt >nul || goto done
"%out%\Byte-Table.exe" 65 >"%out%\A.txt" || goto done
for %%F in ("%out%\A.txt") do if %%~zF NEQ 16 goto done
findstr.exe /b /l /c:"65 1 0 1 0 1 65" "%out%\A.txt" >nul || goto done
echo byte upper lower alpha digit alphanum codepoint
type "%out%\A.txt"
echo PASS - all 1536 function results agree with Lean.>>"%out%\Report.txt"
echo [5/5] Checking refusals
"%out%\Byte-Table.exe" 256 >"%out%\Invalid.txt" 2>"%out%\Usage.txt"
if not "%errorlevel%"=="2" goto done
for %%F in ("%out%\Invalid.txt") do if %%~zF NEQ 0 goto done
for %%F in ("%out%\Usage.txt") do if %%~zF EQU 0 goto done
for %%S in (lp_mathlib_UInt8_toChar___boxed lp_mathlib_UInt8_noSuchFunction) do (
    call :refuse %%S || goto done
)
"%link%" --entry win_start "%out%\Incomplete.exe" "%out%\entry.o" --group Upper "%out%\Upper\Direct.o" --end 2>"%out%\Missing.txt"
if not "%errorlevel%"=="1" goto done
if exist "%out%\Incomplete.exe" goto done
echo PASS - invalid argument, boxed or absent export and incomplete link rejected.>>"%out%\Report.txt"
set "rc=0"
:done
if "%rc%"=="0" type "%out%\Report.txt"
if not "%rc%"=="0" echo FAIL - see the last command and keep this folder for diagnosis.
echo Results in "%CD%\%out%"
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:assemble
for /f "usebackq tokens=1,2" %%A in ("Sources\%~1\OBJECTS.txt") do (
    Windows\lean-assemble.exe --expect %%B "Sources\%~1\%%A.s" "%out%\%%A.o" || exit /b 1
    Windows\lean-object.exe --image "%out%\%%A.o" "%out%\%%A.s" || exit /b 1
    fc.exe /b "Sources\%~1\%%A.s" "%out%\%%A.s" >nul || exit /b 1
)
exit /b 0

:compile
set "dir=%out%\%~1"
mkdir "%dir%" || exit /b 1
"%tool%" --asm %~2 "input.c" >"%dir%\Code.s" || exit /b 1
"%tool%" --object %~2 "input.c" "%dir%\Direct.o" || exit /b 1
fc.exe /b "%dir%\Code.s" "Selected\Windows\%~1.s" >nul || exit /b 1
"%driver%" --disassemble-u64-o "%dir%\Direct.o" >"%dir%\Recovered.s" || exit /b 1
fc.exe /b "%dir%\Code.s" "%dir%\Recovered.s" >nul || exit /b 1
"%driver%" --assemble-u64 "%dir%\Recovered.s" "%dir%\Rebuilt.o" || exit /b 1
fc.exe /b "%dir%\Direct.o" "%dir%\Rebuilt.o" >nul || exit /b 1
"%tool%" --program %~2 "input.c" "%dir%\Program.exe" || exit /b 1
"%driver%" --link-u64-o "%dir%\Rebuilt.o" "%dir%\Linked.exe" || exit /b 1
fc.exe /b "%dir%\Program.exe" "%dir%\Linked.exe" >nul || exit /b 1
echo PASS - %~1 assembly, object and executable.>>"%out%\Report.txt"
exit /b 0

:refuse
"%tool%" --program %~1 input.c "%out%\Invalid.exe" 2>"%out%\%~1.txt"
if not "%errorlevel%"=="1" exit /b 1
if exist "%out%\Invalid.exe" exit /b 1
for %%F in ("%out%\%~1.txt") do if %%~zF EQU 0 exit /b 1
exit /b 0
