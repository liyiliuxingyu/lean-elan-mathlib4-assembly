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
set "tool=%out%\lean-c-extern.exe"
set "wide=%out%\lean-link-wide.exe"
ver
ver >"%out%\Report.txt"
echo Output in "%CD%\%out%"
echo [1/3] Rebuilding the compiler and long-name linker
for /f "usebackq tokens=1,2" %%A in ("Sources\OBJECTS.txt") do (
  Windows\lean-assemble.exe --expect %%B "Sources\%%A.s" "%out%\%%A.o" || goto done
  Windows\lean-object.exe --image "%out%\%%A.o" "%out%\%%A.s" || goto done
  fc.exe /b "Sources\%%A.s" "%out%\%%A.s" >nul || goto done
)
call :tool lean-c-extern extern || goto done
call :tool lean-link-wide wide || goto done
echo PASS - four objects and two tools restored.>>"%out%\Report.txt"
echo [2/3] Rebuilding the four runtime entries for both platforms
call :entry Root Cache\IO.c lp_mathlib_Cache_IO_isMathlibRoot || goto done
call :entry Empty Mathlib\CategoryTheory\PEmpty.c lp_mathlib_CategoryTheory_functorOfIsEmpty___at___00CategoryTheory_equivalenceOfIsEmpty___at___00CategoryTheory_emptyEquivalence_spec__0_spec__0___redArg___lam__0 || goto done
call :entry Semigroup Mathlib\Algebra\Group\Semigroup.c lp_mathlib_instSemigroupPEmpty___lam__0 || goto done
call :entry Fin Batteries\Data\Fin\Coding.c lp_batteries_Fin_decodeEmpty___redArg || goto done
echo PASS - 8 objects and their exact GNU assembly sources.>>"%out%\Report.txt"
set "pin="
set /p pin=<Sources\RootProbe.exe.txt
if not defined pin goto done
"%wide%" --expect "%pin%" win_start "%out%\RootProbe.exe" "%out%\host.o" "%out%\Root.coff.o" "%out%\Empty.coff.o" "%out%\Semigroup.coff.o" "%out%\Fin.coff.o" || goto done
fc.exe /b "%out%\RootProbe.exe" Windows\RootProbe.exe >nul || goto done
echo PASS - host executable matches GNU ld.>>"%out%\Report.txt"
echo [3/3] Testing the file query and three intercepted panic calls
set "probe=%CD%\%out%\RootProbe.exe"
set "expected=%CD%\Expected"
pushd "%out%" || goto done
mkdir Absent Directory File Other || goto bad
mkdir Directory\Mathlib Other\Mathlib2 || goto bad
>File\Mathlib echo file
call :case Absent 0 || goto bad
call :case Directory 1 || goto bad
call :case File 1 || goto bad
call :case Other 0 || goto bad
"%probe%" 1
if not "%errorlevel%"=="91" goto bad
"%probe%" 2
if not "%errorlevel%"=="92" goto bad
"%probe%" 3
if not "%errorlevel%"=="93" goto bad
echo PASS - 4 path cases and 3 nonreturning probes.>>Report.txt
type Report.txt
popd
set "rc=0"
goto done
:bad
popd
:done
if not "%rc%"=="0" echo FAIL - keep this folder and the last report.
echo Results in "%CD%\%out%"
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:case
pushd "%~1" || exit /b 1
"%probe%" >Value.txt || goto casebad
fc.exe /b Value.txt "%expected%\%~2.txt" >nul || goto casebad
popd
exit /b 0
:casebad
popd
exit /b 1

:tool
set "pin="
set /p pin=<"Sources\%~1.exe.txt"
if not defined pin exit /b 1
Windows\lean-link.exe --expect "%pin%" win_start "%out%\%~1.exe" "%out%\%~2.o" "%out%\sha256.o" || exit /b 1
fc.exe /b "%out%\%~1.exe" "Windows\%~1.exe" >nul || exit /b 1
exit /b 0

:entry
call :build %1 %2 %3 coff Windows || exit /b 1
call :build %1 %2 %3 elf Linux || exit /b 1
"%tool%" --program %3 %2 "%out%\Unexpected.exe" >"%out%\Rejected.txt" 2>&1
if not "%errorlevel%"=="2" exit /b 1
if exist "%out%\Unexpected.exe" exit /b 1
exit /b 0

:build
set "p=%out%\%~1.%~4"
"%tool%" --asm-%4 %3 %2 >"%p%.s" || exit /b 1
fc.exe /b "%p%.s" "Selected\%5\%1.s" >nul || exit /b 1
"%tool%" --%4 %3 %2 "%p%.o" || exit /b 1
fc.exe /b "%p%.o" "Selected\%5\%1.o" >nul || exit /b 1
"%tool%" --recover "%p%.o" "%p%.recovered.s" || exit /b 1
fc.exe /b "%p%.s" "%p%.recovered.s" >nul || exit /b 1
"%tool%" --assemble "%p%.recovered.s" "%p%.again.o" || exit /b 1
fc.exe /b "%p%.again.o" "%p%.o" >nul || exit /b 1
exit /b 0
