@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "errorlevel="
set "rc=1"
set "num=%~1"
echo LeanAsm 165  ^|  Module initialization and x86-64 assembly
echo Find a row in Index.html. Examples
echo   21223   Mathlib.Data.Nat.Basic
echo   23121   Mathlib.GroupTheory.GroupAction.Hom
echo   30622   Mathlib.Tactic
echo   8612    Mathlib root with 8808 calls
echo   4       A module with no dependencies
if not defined num set /p "num=Function number 0 to 33859 [21223] "
if not defined num set "num=21223"
setlocal EnableDelayedExpansion
set "rest=!num!"
for %%D in (0 1 2 3 4 5 6 7 8 9) do if defined rest set "rest=!rest:%%D=!"
if defined rest goto bad
if not "!num:~6!"=="" goto bad
endlocal
set "digits=000000%num%"
set /a "num=1%digits:~-6%-1000000" >nul
if %num% gtr 33859 goto done
set /a "batch=num/512, slot=num-batch*512" >nul
if %num% geq 8610 set /a "batch=17, slot=num-8610" >nul
if %num% geq 8612 set /a "batch=18, slot=num-8612" >nul
if %num% geq 8890 set /a "batch=19+(num-8890)/512, slot=num-8890-(batch-19)*512" >nul
set "key=000%batch%"
set "file=C\C%key:~-3%.batch"
set "RANDOM="
set "out=Function-%num%-%RANDOM%-%RANDOM%"
mkdir "%out%" || goto done
set "tool=Windows\lean-c-init.exe"
"%tool%" --pick %slot% "%file%" "%out%\Input.c" || goto done
echo.
echo ==== Lean-generated C ====
for %%F in ("%out%\Input.c") do if %%~zF leq 6144 (type "%%~fF") else (echo Large source saved as Input.c.)
echo.
for %%T in (coff elf) do (
  "%tool%" --%%T "%out%\Input.c" "%out%\%%T.o" || goto done
  "%tool%" --recover "%out%\%%T.o" "%out%\%%T.s" || goto done
  "%tool%" --assemble "%out%\%%T.s" "%out%\%%T-again.o" || goto done
  fc.exe /b "%out%\%%T.o" "%out%\%%T-again.o" >nul || goto done
  echo.
  echo ==== %%T assembly from object ====
  for %%F in ("%out%\%%T.s") do if %%~zF leq 12288 (type "%%~fF") else (echo Large listing saved as %%T.s.)
  echo PASS - %%T object is identical after reassembly.
)
echo.
echo Linking also requires the matching runtime and all dependency definitions.
echo Output folder "%CD%\%out%"
set "rc=0"
goto done
:bad
endlocal
:done
if not "%rc%"=="0" echo FAIL - use 0 to 33859 and a writable directory.
if /i not "%~2"=="--batch" pause
popd
exit /b %rc%
