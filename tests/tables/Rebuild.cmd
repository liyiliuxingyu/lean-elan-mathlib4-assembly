@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
if "%~1"=="" goto usage
if /i not "%~x1"==".s" goto usage
set "src=%~f1"
if not exist "%src%" goto usage
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "rc=1"
set "out=Object-%RANDOM%-%RANDOM%"
set "app=Tools\Windows\lean-table.exe"
mkdir "%out%" 2>nul || goto done
"%app%" build "%src%" "%out%\Result.o" || goto done
"%app%" dump "%out%\Result.o" "%out%\Result.s" || goto done
fc.exe /b "%src%" "%out%\Result.s" >nul || goto done
Tools\Windows\VerifyAssembly.exe --batch --sum "%out%\Result.o" >"%out%\SHA256.txt" || goto done
echo PASS - source reproduced. Compare the object hash with Index.html.
echo "%CD%\%out%\Result.o"
type "%out%\SHA256.txt"
set "rc=0"
:done
if not "%rc%"=="0" echo Failed to rebuild the input.
popd
if /i not "%~2"=="--batch" pause
exit /b %rc%
:usage
echo Drag one trusted .table64 assembly file onto Rebuild.cmd.
if /i not "%~2"=="--batch" pause
exit /b 2
