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
set "tool=%out%\lean-c-chars.exe"
set "driver=Windows\lean.exe"
ver
ver >"%out%\Report.txt"
echo Results in "%CD%\%out%"
set "link=%out%\lean-link-scalar.exe"
echo [1/5] Rebuilding the reader, linker and character scanner from seven assembly files
call :assemble Compiler || goto done
call :assemble Link || goto done
set "pin="
set /p pin=<"Sources\Compiler\IMAGE.txt"
if not defined pin goto done
Windows\lean-link.exe --expect "%pin%" win_start "%tool%" "%out%\Compiler\system.o" "%out%\Compiler\main.o" "%out%\Compiler\uint64-compiler.o" "%out%\Compiler\sha256.o" || goto done
fc.exe /b "%tool%" Windows\lean-c-chars.exe >nul || goto done
set "pin="
set /p pin=<"Sources\Link\IMAGE.txt"
if not defined pin goto done
Windows\lean-link.exe --expect "%pin%" win_start "%link%" "%out%\Link\linker.o" "%out%\Link\sha256.o" || goto done
fc.exe /b "%link%" Windows\lean-link-scalar.exe >nul || goto done
"%link%" --expect "%pin%" win_start "%out%\Second.exe" "%out%\Link\linker.o" "%out%\Link\sha256.o" || goto done
fc.exe /b "%link%" "%out%\Second.exe" >nul || goto done
echo PASS - seven objects, scalar compiler and two linker generations.>>"%out%\Report.txt"
set "call=Mathlib\Tactic\Linter\TextBased\UnicodeLinter.c"
echo [2/5] Building all four predicates from the complete module
call :compile Space lp_mathlib___private_Mathlib_Tactic_Linter_TextBased_UnicodeLinter_0__Mathlib_Linter_TextBased_UnicodeLinter_ASCII_allowedWhitespace || goto done
call :compile Printable lp_mathlib___private_Mathlib_Tactic_Linter_TextBased_UnicodeLinter_0__Mathlib_Linter_TextBased_UnicodeLinter_ASCII_printable || goto done
call :compile Ascii lp_mathlib___private_Mathlib_Tactic_Linter_TextBased_UnicodeLinter_0__Mathlib_Linter_TextBased_UnicodeLinter_ASCII_allowed || goto done
call :compile Allowed lp_mathlib_Mathlib_Linter_TextBased_UnicodeLinter_isAllowedCharacter || goto done
echo [3/5] Linking MathChars from four independent COFF objects
set "pin="
set /p pin=<"Sources\Link\CHARS.txt"
if not defined pin goto done
"%link%" --expect "%pin%" win_start "%out%\MathChars.exe" "%out%\Link\entry.o" --group Space "%out%\Space\Rebuilt.o" --end --group Printable "%out%\Printable\Rebuilt.o" --end --group Ascii "%out%\Ascii\Rebuilt.o" --end --group Allowed "%out%\Allowed\Rebuilt.o" --end || goto done
fc.exe /b "%out%\MathChars.exe" Windows\MathChars.exe >nul || goto done
echo PASS - linked PE matches the GNU build byte for byte.>>"%out%\Report.txt"
echo [4/5] Comparing all 1112064 Unicode scalar values with Lean
"%out%\MathChars.exe" --all >"%out%\Actual.txt" || goto done
fc.exe /b "%out%\Actual.txt" Expected.txt >nul || goto done
"%out%\MathChars.exe" --file Example.lean >"%out%\Example.txt"
if not "%errorlevel%"=="1" goto done
fc.exe /b "%out%\Example.txt" Example.txt >nul || goto done
type "%out%\Example.txt"
echo PASS - complete Lean table and file locations.>>"%out%\Report.txt"
echo [5/5] Rejecting invalid usage, a modified module and mislinked predicates
"%out%\MathChars.exe" --file >"%out%\Bad.txt" 2>"%out%\Usage.txt"
if not "%errorlevel%"=="2" goto done
for %%F in ("%out%\Bad.txt") do if %%~zF NEQ 0 goto done
copy /b "%call%" "%out%\Changed.c" >nul || goto done
>>"%out%\Changed.c" echo changed
"%tool%" --object lp_mathlib_Mathlib_Linter_TextBased_UnicodeLinter_isAllowedCharacter "%out%\Changed.c" "%out%\bad.o" >"%out%\Rejected.txt" 2>&1
if not "%errorlevel%"=="1" goto done
if exist "%out%\bad.o" goto done
"%link%" --entry win_start "%out%\Swapped.exe" "%out%\Link\entry.o" --group Space "%out%\Space\Direct.o" --end --group Printable "%out%\Allowed\Direct.o" --end --group Ascii "%out%\Ascii\Direct.o" --end --group Allowed "%out%\Printable\Direct.o" --end || goto done
"%out%\Swapped.exe" --all >"%out%\Wrong.txt" 2>"%out%\Mismatch.txt"
if not "%errorlevel%"=="6" goto done
for %%F in ("%out%\Wrong.txt") do if %%~zF NEQ 0 goto done
echo PASS - wrong usage, changed module and swapped functions refused.>>"%out%\Report.txt"
set "rc=0"
:done
if "%rc%"=="0" type "%out%\Report.txt"
if not "%rc%"=="0" echo FAIL - see the last command and keep this folder for diagnosis.
echo Results in "%CD%\%out%"
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:assemble
mkdir "%out%\%~1" || exit /b 1
for /f "usebackq tokens=1,2" %%A in ("Sources\%~1\OBJECTS.txt") do (
    Windows\lean-assemble.exe --expect %%B "Sources\%~1\%%A.s" "%out%\%~1\%%A.o" || exit /b 1
    Windows\lean-object.exe --image "%out%\%~1\%%A.o" "%out%\%~1\%%A.s" || exit /b 1
    fc.exe /b "Sources\%~1\%%A.s" "%out%\%~1\%%A.s" >nul || exit /b 1
)
exit /b 0

:compile
set "dir=%out%\%~1"
mkdir "%dir%" || exit /b 1
"%tool%" --asm %~2 "%call%" >"%dir%\Code.s" || exit /b 1
"%tool%" --object %~2 "%call%" "%dir%\Direct.o" || exit /b 1
fc.exe /b "%dir%\Code.s" "Selected\Windows\%~1.s" >nul || exit /b 1
fc.exe /b "%dir%\Direct.o" "Selected\Windows\%~1.o" >nul || exit /b 1
"%driver%" --disassemble-u64-o "%dir%\Direct.o" >"%dir%\Recovered.s" || exit /b 1
fc.exe /b "%dir%\Code.s" "%dir%\Recovered.s" >nul || exit /b 1
"%driver%" --assemble-u64 "%dir%\Recovered.s" "%dir%\Rebuilt.o" || exit /b 1
fc.exe /b "%dir%\Direct.o" "%dir%\Rebuilt.o" >nul || exit /b 1
"%tool%" --program %~2 "%call%" "%dir%\Program.exe" || exit /b 1
"%driver%" --link-u64-o "%dir%\Rebuilt.o" "%dir%\Linked.exe" || exit /b 1
fc.exe /b "%dir%\Program.exe" "%dir%\Linked.exe" >nul || exit /b 1
echo PASS - %~1 assembly, object and executable.>>"%out%\Report.txt"
exit /b 0
