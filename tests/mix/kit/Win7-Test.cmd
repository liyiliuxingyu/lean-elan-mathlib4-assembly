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
set "view=Windows\lean-fieldview.exe"
set "tool=%out%\lean-c-mix.exe"
ver >"%out%\Report.txt"
echo Results in "%CD%\%out%"
echo [1/8] Check the compiler and the test inputs
@WINCHECK@
call :check "C\C110.batch" @C/C110.batch@ || goto done
call :check "Quick.txt" @Quick.txt@ || goto done
set "jobs=Quick.txt"
set "expect=3"
set "size=1442"
if /i "%~2"=="--full" (
  set "jobs=Batches.txt"
  set "expect=112"
  set "size=57250"
)
call :check "Batches.txt" @Batches.txt@ || goto done
echo PASS - checked the tools and the C library.>>"%out%\Report.txt"
echo [2/8] Assemble the compiler from its COFF fields and link the program
"%view%" build Windows\Mix.field64 "%out%\Win.o" || goto done
Windows\lean-link.exe --expect @Windows/lean-c-mix.exe@ win_start "%tool%" "%out%\Win.o" || goto done
fc.exe /b Windows\lean-c-mix.exe "%tool%" >nul || goto done
echo PASS - Windows compiler rebuilt byte for byte.>>"%out%\Report.txt"
echo [3/8] Rebuild and verify the Linux compiler without running ELF
"%view%" build Linux\Mix.field64 "%out%\Linux.o" || goto done
Windows\lean-link-elf.exe --expect @Linux/lean-c-mix@ _start "%out%\lean-c-mix" "%out%\Linux.o" || goto done
fc.exe /b Linux\lean-c-mix "%out%\lean-c-mix" >nul || goto done
echo PASS - Linux compiler rebuilt byte for byte.>>"%out%\Report.txt"
echo [4/8] Check a real Mathlib integer call
"%tool%" --pick 133 C\C110.batch "%out%\Input.c" || goto done
fc.exe /b Example\Input.c "%out%\Input.c" >nul || goto done
for %%T in (coff elf) do (
  "%tool%" --%%T "%out%\Input.c" "%out%\%%T.o" || goto done
  "%tool%" --recover "%out%\%%T.o" "%out%\%%T.s" || goto done
  fc.exe /b "Example\%%T.s" "%out%\%%T.s" >nul || goto done
  "%tool%" --assemble "%out%\%%T.s" "%out%\%%T-again.o" || goto done
  fc.exe /b "%out%\%%T.o" "%out%\%%T-again.o" >nul || goto done
)
echo PASS - integer unboxing, early release and reboxing, two x86-64 calling conventions.>>"%out%\Report.txt"
echo [5/8] Reject malformed input and existing output
"%tool%" --coff Example\Invalid.c "%out%\Wrong.o" 2>"%out%\Invalid.txt"
if not "%errorlevel%"=="4" goto done
if exist "%out%\Wrong.o" goto done
"%tool%" --pick 0 C\C110.batch "%out%\Input.c" 2>"%out%\Exists.txt"
if not "%errorlevel%"=="3" goto done
fc.exe /b Example\Input.c "%out%\Input.c" >nul || goto done
echo PASS - malformed input rejected and prior output unchanged.>>"%out%\Report.txt"
echo [6/8] Run the four paths ending in two real Lean constructors
for %%T in (Direct Assembled Clang GCC) do (
  "Windows\%%T.exe" >"%out%\%%T.txt" || goto done
  fc.exe /b Example\Success.txt "%out%\%%T.txt" >nul || goto done
)
echo PASS - 4096 constructor results per build, four builds agree.>>"%out%\Report.txt"
echo [7/8] Compile %expect% batches for Windows and verify both directions
set "rounds=0"
for /f "tokens=1-6" %%A in (%jobs%) do (
  call :batch %%A %%B coff %%C %%D || goto done
  set /a rounds+=1 >nul
)
if not "%rounds%"=="%expect%" goto done
echo PASS - %size% COFF objects and assembly listings.>>"%out%\Report.txt"
echo [8/8] Compile %expect% batches for Linux and verify both directions
set "rounds=0"
for /f "tokens=1-6" %%A in (%jobs%) do (
  call :batch %%A %%B elf %%E %%F || goto done
  set /a rounds+=1 >nul
)
if not "%rounds%"=="%expect%" goto done
echo PASS - %size% ELF objects and assembly listings.>>"%out%\Report.txt"
set "rc=0"
goto done

:batch
echo Checking %~3 batch %~1
set "base=%out%\%~3%~1"
call :check "C\C%~1.batch" %~2 || exit /b 1
"%tool%" --batch-%~3 "C\C%~1.batch" "%base%.obj" || exit /b 1
call :check "%base%.obj" %~4 || exit /b 1
"%tool%" --batch-recover "%base%.obj" "%base%.asm" || exit /b 1
call :check "%base%.asm" %~5 || exit /b 1
"%tool%" --batch-assemble "%base%.asm" "%base%.back" || exit /b 1
fc.exe /b "%base%.obj" "%base%.back" >nul || exit /b 1
"%tool%" --batch-asm-%~3 "C\C%~1.batch" "%base%.direct" || exit /b 1
fc.exe /b "%base%.asm" "%base%.direct" >nul || exit /b 1
exit /b 0

:done
if defined out if exist "%out%\Report.txt" type "%out%\Report.txt"
if not "%rc%"=="0" echo FAIL - see the first unsuccessful step.
if /i not "%~1"=="--batch" pause
popd
exit /b %rc%

:check
"Windows\VerifyAssembly.exe" --batch --sum "%~1" >"%out%\Digest.txt" || exit /b 1
findstr.exe /l /x /c:"SHA-256 %~2" "%out%\Digest.txt" >nul || exit /b 1
exit /b 0

:reserve
set "RANDOM="
set "attempt=0"
:again
set /a attempt+=1 >nul
if %attempt% gtr 48 exit /b 1
set "out=Check-%RANDOM%-%RANDOM%"
mkdir "%out%" 2>nul && exit /b 0
if exist "%out%" goto again
exit /b 1
