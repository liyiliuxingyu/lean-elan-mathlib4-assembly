@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
set "kit=%~f2"
if not defined kit set "kit=%LEANASM_COMPLETE%"
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "rc=1"
if defined kit goto selected
if exist "..\Lean-Builder\LeanAsmBuild.exe" set "kit=.."
if not defined kit if exist "..\Full-105\LeanAsm\Lean-Builder\LeanAsmBuild.exe" set "kit=..\Full-105\LeanAsm"
if not defined kit if exist "..\LeanAsm\Lean-Builder\LeanAsmBuild.exe" set "kit=..\LeanAsm"
:selected
if not defined kit goto missing
set "build=%kit%\Lean-Builder\LeanAsmBuild.exe"
if not exist "%build%" goto missing
if not exist "%kit%\Compare-Routes.cmd" goto missing
if not exist "%kit%\Lean-4.39\bin\lean.exe" goto missing
set "run=Proof-%RANDOM%-%RANDOM%"
mkdir "%run%" || goto failed
set "TEMP=%CD%\%run%"
set "TMP=%TEMP%"
set "ELAN_HOME=%TEMP%\unused"
set "HOME=%TEMP%"
set "LEAN_PATH="
set "LEAN_SYSROOT="
set "LEAN_SRC_PATH="
set "LEAN_NUM_THREADS=2"
echo Output in "%CD%\%run%"
echo [1/4] Check the first proof and build through C and assembly
call :buildone Left || goto failed
echo [2/4] Use a different proof of the same theorem
call :buildone Right || goto failed
echo [3/4] Compare the two independent builds
for %%f in (Program.lean Program.olean) do (
  call :different %%f
  if errorlevel 1 goto failed
)
for %%f in (Program.c Direct.obj Program.s Program.o Program.disasm.txt Program.exe) do (
  call :equal %%f
  if errorlevel 1 goto failed
)
echo [4/4] Reject an invalid proof before compiling the program
"%build%" --via-object "Invalid.lean" "%run%\Invalid" >"%run%\Invalid.log" 2>&1
if not "%errorlevel%"=="1" goto failed
findstr.exe /l /c:"rfl" "%run%\Invalid.log" >nul || goto failed
findstr.exe /l /c:"error:" "%run%\Invalid.log" >nul || goto failed
for %%f in (Program.c Program.olean Program.o Program.s Direct.obj Program.exe) do if exist "%run%\Invalid\%%f" goto failed
echo PASS - no C or EXE for the invalid proof.
echo PASS - both valid proofs produced identical native code.
set "rc=0"
goto done
:missing
echo Put Proof-Lab beside the unpacked LeanAsm folder of the complete kit.
echo Or run Test-Erasure.cmd --batch "path to LeanAsm".
goto done
:failed
echo FAIL - see the build logs and check free memory and disk space.
:done
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:buildone
"%build%" --via-object "%~1.lean" "%run%\%~1" >"%run%\%~1.log" 2>&1 || exit /b 1
fc.exe /b "%run%\%~1\Direct.obj" "%run%\%~1\Program.o" >nul || exit /b 1
"%run%\%~1\Program.exe" 7 2 >"%run%\%~1.txt" || exit /b 1
set "v="
set /p "v="<"%run%\%~1.txt"
if not "%v%"=="22" exit /b 1
for %%q in ("%run%\%~1.txt") do if not "%%~zq"=="3" exit /b 1
echo %~1 returned 22.
exit /b 0

:different
fc.exe /b "%run%\Left\%~1" "%run%\Right\%~1" >nul
if not "%errorlevel%"=="1" exit /b 1
echo DIFFERENT  %~1
exit /b 0

:equal
fc.exe /b "%run%\Left\%~1" "%run%\Right\%~1" >nul || exit /b 1
echo MATCH      %~1
exit /b 0
