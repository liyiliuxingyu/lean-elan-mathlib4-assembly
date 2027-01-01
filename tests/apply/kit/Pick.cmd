@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "errorlevel="
set "rc=1"
set "num=%~1"
echo LeanAsm 167  ^|  Closure calls and x86-64 assembly
echo Find a row in Index.html. Examples
echo   3290  Two calls via a retained field, Mathlib.Algebra.Group.Translate
echo   7480  Seven successive calls, Mathlib
echo   1516  A closure with 16 arguments
echo   6929  A wrapper with 23 parameters
if not defined num set /p "num=Function number 0 to 9662 [3290] "
if not defined num set "num=3290"
setlocal EnableDelayedExpansion
set "rest=!num!"
for %%D in (0 1 2 3 4 5 6 7 8 9) do if defined rest set "rest=!rest:%%D=!"
if defined rest goto bad
if not "!num:~6!"=="" goto bad
endlocal
set "digits=000000%num%"
set /a "num=1%digits:~-6%-1000000" >nul
if %num% gtr 9662 goto done
set /a "batch=num/512, slot=num-batch*512" >nul
set "key=000%batch%"
set "file=C\C%key:~-3%.batch"
set "RANDOM="
set "out=Function-%num%-%RANDOM%-%RANDOM%"
mkdir "%out%" || goto done
set "tool=Windows\lean-c-apply.exe"
"%tool%" --pick %slot% "%file%" "%out%\Input.c" || goto done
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
echo Linking also requires the matching Lean closure runtime.
echo Output folder "%CD%\%out%"
set "rc=0"
goto done
:bad
endlocal
:done
if not "%rc%"=="0" echo FAIL - use 0 to 9662 and a writable directory.
if /i not "%~2"=="--batch" pause
popd
exit /b %rc%
