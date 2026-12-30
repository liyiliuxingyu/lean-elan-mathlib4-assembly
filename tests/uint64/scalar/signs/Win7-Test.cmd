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
echo Results in "%CD%\%out%"
set "link=%out%\lean-link-scalar.exe"
echo [1/5] Rebuilding the reader, linker and sign change entry from six assembly files
call :assemble Compiler || goto done
call :assemble Link || goto done
set "pin="
set /p pin=<"Sources\Compiler\IMAGE.txt"
if not defined pin goto done
Windows\lean-link.exe --expect "%pin%" win_start "%tool%" "%out%\system.o" "%out%\main.o" "%out%\uint64-compiler.o" || goto done
fc.exe /b "%tool%" Windows\lean-c-pair.exe >nul || goto done
set "pin="
set /p pin=<"Sources\Link\IMAGE.txt"
if not defined pin goto done
Windows\lean-link.exe --expect "%pin%" win_start "%link%" "%out%\linker.o" "%out%\sha256.o" || goto done
fc.exe /b "%link%" Windows\lean-link-scalar.exe >nul || goto done
"%link%" --expect "%pin%" win_start "%out%\Second.exe" "%out%\linker.o" "%out%\sha256.o" || goto done
fc.exe /b "%link%" "%out%\Second.exe" >nul || goto done
echo PASS - six objects, scalar compiler and two linker generations.>>"%out%\Report.txt"
set "call=Mathlib\Data\List\SignVariations.c"
set "dep=Mathlib\Basic\Sign\Defs.c"
echo [2/5] Rebuilding the two predicates using both real modules
call :compile Different lp_mathlib_List_signVariations___redArg___lam__0 || goto done
call :compile Nonzero lp_mathlib_List_signVariations___redArg___lam__1 || goto done
echo [3/5] Linking the chain of calls
set "pin="
set /p pin=<"Sources\Link\SIGNS.txt"
if not defined pin goto done
"%link%" --expect "%pin%" win_start "%out%\SignChanges.exe" "%out%\entry.o" --group Different "%out%\Different\Rebuilt.o" --end --group Nonzero "%out%\Nonzero\Rebuilt.o" --end || goto done
fc.exe /b "%out%\SignChanges.exe" Windows\SignChanges.exe >nul || goto done
echo PASS - linked PE matches the GNU build byte for byte.>>"%out%\Report.txt"
echo [4/5] Comparing every 8-character sequence with Mathlib
"%out%\SignChanges.exe" || goto done
"%out%\SignChanges.exe" --all >"%out%\Actual.txt" || goto done
fc.exe /b "%out%\Actual.txt" Expected.txt >nul || goto done
"%out%\SignChanges.exe" --trace +0-++- >"%out%\Trace.txt" || goto done
fc.exe /b "%out%\Trace.txt" Trace.txt >nul || goto done
type "%out%\Trace.txt"
echo PASS - 6561 rows and step-by-step output agree.>>"%out%\Report.txt"
echo [5/5] Checking invalid input and swapped dependencies
"%out%\SignChanges.exe" 1+ >"%out%\Invalid.txt" 2>"%out%\Usage.txt"
if not "%errorlevel%"=="2" goto done
for %%F in ("%out%\Invalid.txt") do if %%~zF NEQ 0 goto done
for %%F in ("%out%\Usage.txt") do if %%~zF EQU 0 goto done
"%link%" --entry win_start "%out%\Swapped.exe" "%out%\entry.o" --group Different "%out%\Nonzero\Direct.o" --end --group Nonzero "%out%\Different\Direct.o" --end || goto done
"%out%\Swapped.exe" --all >"%out%\Wrong.txt"
if not "%errorlevel%"=="3" goto done
for %%F in ("%out%\Wrong.txt") do if %%~zF NEQ 0 goto done
echo PASS - invalid input and swapped functions refused.>>"%out%\Report.txt"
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
"%tool%" --asm %~2 "%call%" "%dep%" >"%dir%\Code.s" || exit /b 1
"%tool%" --object %~2 "%call%" "%dep%" "%dir%\Direct.o" || exit /b 1
fc.exe /b "%dir%\Code.s" "Selected\Windows\%~1.s" >nul || exit /b 1
"%driver%" --disassemble-u64-o "%dir%\Direct.o" >"%dir%\Recovered.s" || exit /b 1
fc.exe /b "%dir%\Code.s" "%dir%\Recovered.s" >nul || exit /b 1
"%driver%" --assemble-u64 "%dir%\Recovered.s" "%dir%\Rebuilt.o" || exit /b 1
fc.exe /b "%dir%\Direct.o" "%dir%\Rebuilt.o" >nul || exit /b 1
"%tool%" --program %~2 "%call%" "%dep%" "%dir%\Program.exe" || exit /b 1
"%driver%" --link-u64-o "%dir%\Rebuilt.o" "%dir%\Linked.exe" || exit /b 1
fc.exe /b "%dir%\Program.exe" "%dir%\Linked.exe" >nul || exit /b 1
echo PASS - %~1 assembly, object and executable.>>"%out%\Report.txt"
exit /b 0
