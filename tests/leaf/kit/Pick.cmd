@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "errorlevel="
set "rc=1"
set "num=%~1"
echo LeanAsm 160  ^|  C to x86-64 objects and assembly
echo Find a row in Index.html. Examples
echo   658     Eq.ndrec
echo   926     Lake.ExternLib.linkArgs, four projections
echo   3620    Mathlib AddConstEquiv, first field
echo   4714    Mathlib Group.toDivisionMonoid
echo   7799    Mathlib continuousLinearMapOfTendsto, 28 inputs
echo   10547   Mathlib Turing machine, boxed 6
if not defined num set /p "num=Function number 0 to 17555 [3620] "
if not defined num set "num=3620"
setlocal EnableDelayedExpansion
set "rest=!num!"
for %%D in (0 1 2 3 4 5 6 7 8 9) do if defined rest set "rest=!rest:%%D=!"
if defined rest goto bad
if not "!num:~5!"=="" goto bad
endlocal
set "RANDOM="
set "out=Function-%num%-%RANDOM%-%RANDOM%"
mkdir "%out%" || goto done
set "tool=Windows\lean-c-leaf.exe"
"%tool%" --pick "%num%" Library.bin "%out%\Input.c" || goto done
echo.
echo ==== Lean-generated C ====
type "%out%\Input.c"
echo.
for %%T in (coff elf) do (
  "%tool%" --%%T "%out%\Input.c" "%out%\%%T.o" || goto done
  "%tool%" --recover "%out%\%%T.o" "%out%\%%T.s" || goto done
  "%tool%" --assemble "%out%\%%T.s" "%out%\%%T-again.o" || goto done
  fc.exe /b "%out%\%%T.o" "%out%\%%T-again.o" >nul || goto done
  echo.
  echo ==== %%T assembly from object ====
  type "%out%\%%T.s"
  echo PASS - %%T object is identical after reassembly.
)
echo.
echo Output folder "%CD%\%out%"
set "rc=0"
goto done
:bad
endlocal
:done
if not "%rc%"=="0" echo FAIL - use 0 to 17555 and a writable directory.
if /i not "%~2"=="--batch" pause
popd
exit /b %rc%
