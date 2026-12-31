@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
if "%~1"=="" goto usage
set "src=%~f1"
set "mode="
if /i "%~x1"==".o" set "mode=--inspect"
if /i "%~x1"==".obj" set "mode=--inspect"
if /i "%~x1"==".s" set "mode=--assemble-native-only"
if not defined mode goto usage
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "rc=1"
call :reserve View || goto done
set "run=%run%\Result"
"Ready\LeanFieldInspect.exe" %mode% "%src%" "%run%" || goto done
if not exist "%run%\Program.disasm.txt" goto done
echo Read "%CD%\%run%\Program.disasm.txt"
echo Rebuilt object "%CD%\%run%\Program.o"
set "rc=0"
:done
if not "%rc%"=="0" echo FAIL - expected a supported x64 COFF, ELF or .field64 input.
popd
if /i not "%~2"=="--batch" pause
exit /b %rc%
:usage
echo Drop a trusted .o, .obj or .field64 .s file onto this script.
if /i not "%~2"=="--batch" pause
exit /b 2

:reserve
set "RANDOM="
set "attempt=0"
:again
set /a attempt+=1 >nul
if %attempt% gtr 48 exit /b 1
set "run=%1-%RANDOM%-%RANDOM%"
mkdir "%run%" 2>nul && exit /b 0
if exist "%run%" goto again
exit /b 1
