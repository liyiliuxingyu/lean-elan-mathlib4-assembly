@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "errorlevel="
set "rc=1"
set "num=%~1"
echo LeanAsm 173  ^|  Lean object functions and x86-64 assembly
echo Open Index.html to look up a function number.
echo   16053  AddConstMap.addLeftHom - allocate a closure
echo   16052  AddConstMap.addLeftHom - initialize and apply
echo   16055  AddConstMap.mkFract - build a constructor and a closure
echo   16072  AddConstMap - manage object references
if not defined num set /p "num=Function number 0 to 35355 [16055] "
if not defined num set "num=16055"
setlocal EnableDelayedExpansion
set "rest=!num!"
for %%D in (0 1 2 3 4 5 6 7 8 9) do if defined rest set "rest=!rest:%%D=!"
if defined rest goto bad
if not "!num:~6!"=="" goto bad
endlocal
set "digits=000000%num%"
set /a "num=1%digits:~-6%-1000000" >nul
if %num% gtr 35355 goto done
set /a "batch=num/512, slot=num-batch*512" >nul
set "key=000%batch%"
set "file=C\C%key:~-3%.bin"
set "RANDOM="
set "out=Function-%num%-%RANDOM%-%RANDOM%"
mkdir "%out%" || goto done
set "tool=Windows\lean-c-body.exe"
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
  "Windows\lean-fieldview.exe" dump "%out%\%%T.o" "%out%\%%T.field64" || goto done
  "Windows\lean-fieldview.exe" build "%out%\%%T.field64" "%out%\%%T-fields.o" || goto done
  fc.exe /b "%out%\%%T.o" "%out%\%%T-fields.o" >nul || goto done
  "Windows\lean-fieldview.exe" list "%out%\%%T.o" "%out%\%%T.txt" || goto done
  echo.
  echo ==== %%T assembly from object ====
  type "%out%\%%T.s"
  echo PASS - %%T is identical after assembly and field reconstruction.
)
echo.
echo Linking also requires module symbols and a matching Lean runtime.
echo Output folder "%CD%\%out%"
set "rc=0"
goto done
:bad
endlocal
:done
if not "%rc%"=="0" echo FAIL - use 0 to 35355 and a writable directory.
if /i not "%~2"=="--batch" pause
popd
exit /b %rc%
