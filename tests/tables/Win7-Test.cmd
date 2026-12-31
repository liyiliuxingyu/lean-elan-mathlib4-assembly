@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "errorlevel="
set "rc=1"
set "out=Tables-%RANDOM%-%RANDOM%"
mkdir "%out%" 2>nul || goto finish
set "TEMP=%CD%\%out%"
set "TMP=%TEMP%"
set "exe=Tools\Windows\lean-table.exe"
set "sum=Tools\Windows\VerifyAssembly.exe"
echo Results in "%CD%\%out%"
ver >"%out%\Report.txt"
if not exist Target.txt goto finish
if not exist SHA256SUMS.txt goto finish
set "count="
for /f "usebackq tokens=1,2,3" %%A in ("Target.txt") do (
    echo %%A target, %%B source files, %%C examples>>"%out%\Report.txt"
    set "count=%%C"
)
if not defined count goto finish
set /a n=0
for /f "usebackq tokens=1,2,3,4" %%A in ("Examples.txt") do (
    call :one "%%A" %%B %%C %%D >>"%out%\Build.log" 2>&1 || goto finish
    set /a n+=1
)
if not "%n%"=="%count%" goto finish
echo PASS - all examples matched the original objects and source files.>>"%out%\Report.txt"
"%exe%" build "Modules\07355.s" "%out%\Case00.o" >>"%out%\Refused.txt" 2>&1
if not "%errorlevel%"=="1" goto finish
for /f "usebackq tokens=1,2,3,4" %%A in ("Examples.txt") do (
    call :digest "%out%\%%D.o" %%B || goto finish
)
"%exe%" check "%out%\Case00.o" "%out%\Case01.s" >>"%out%\Refused.txt" 2>&1
if not "%errorlevel%"=="1" goto finish
echo PASS - occupied path and different object refused.>>"%out%\Report.txt"
set "rc=0"
:finish
if "%rc%"=="0" type "%out%\Report.txt"
if not "%rc%"=="0" echo FAIL - check Build.log, Report.txt and available disk space in "%out%".
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:one
echo Building %~1
call :digest "%~1" %~3 || exit /b 1
"%exe%" build "%~1" "%out%\%~4.o" || exit /b 1
call :digest "%out%\%~4.o" %~2 || exit /b 1
"%exe%" check "%out%\%~4.o" "%~1" || exit /b 1
"%exe%" dump "%out%\%~4.o" "%out%\%~4.s" || exit /b 1
fc.exe /b "%out%\%~4.s" "%~1" >nul || exit /b 1
echo %~2  %~1 -- %~4.o>>"%out%\Report.txt"
exit /b 0

:digest
"%sum%" --batch --sum "%~1" >"%out%\Digest.txt" || exit /b 1
findstr.exe /l /x /c:"SHA-256 %~2" "%out%\Digest.txt" >nul || exit /b 1
exit /b 0
