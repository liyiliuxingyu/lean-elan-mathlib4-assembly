@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "rc=1"
set "out=Test-%RANDOM%-%RANDOM%"
mkdir "%out%" 2>nul || goto done
set "TEMP=%CD%\%out%"
set "TMP=%TEMP%"
ver >"%out%\Report.txt"
echo Results in "%CD%\%out%"
echo [1/4] Verifying the sample and tools
if not exist Core.sha256 goto done
for /f "usebackq tokens=1,2" %%A in ("Core.sha256") do (
    Windows\VerifyAssembly.exe --batch --sum "%%B" >"%out%\Digest.txt" || goto done
    findstr.exe /l /x /c:"SHA-256 %%A" "%out%\Digest.txt" >nul || goto done
)
echo PASS - sample files and tools matched Core.sha256.>>"%out%\Report.txt"
echo [2/4] Building both packers from assembly on Windows
call :tools >"%out%\Tools.log" 2>&1 || goto done
echo PASS - 4 objects and both packers rebuilt from assembly.>>"%out%\Report.txt"
echo [3/4] Rebuilding the Windows archive and exporting all its sources
call :round Windows >"%out%\Windows.log" 2>&1 || goto done
echo PASS - Windows 9 members, 5 drivers, all sources and 3 refusals.>>"%out%\Report.txt"
echo [4/4] Rebuilding the Linux archive and exporting all its sources
call :round Linux >"%out%\Linux.log" 2>&1 || goto done
echo PASS - Linux 9 members, 5 drivers, all sources and 3 refusals.>>"%out%\Report.txt"
set "rc=0"
:done
if "%rc%"=="0" type "%out%\Report.txt"
if not "%rc%"=="0" echo FAIL - extract the entire kit into a short writable path. See %out%.
popd
if not "%~1"=="--batch" pause
exit /b %rc%

:tools
mkdir "%out%\Windows" || exit /b 1
mkdir "%out%\Linux" || exit /b 1
for /f "usebackq tokens=1,2,3" %%A in ("Sources\Objects.txt") do (
    Windows\lean-assemble-elf.exe --expect %%C "Sources\%%A\%%B.s" "%out%\%%A\%%B.o" || exit /b 1
    Windows\lean-object-elf.exe --image "%out%\%%A\%%B.o" "%out%\%%A\%%B.s" || exit /b 1
    fc.exe /b "Sources\%%A\%%B.s" "%out%\%%A\%%B.s" >nul || exit /b 1
)
for /f "usebackq tokens=1,2" %%A in ("Sources\Programs.txt") do (
    if "%%A"=="Windows" (
        Windows\lean-link.exe --expect %%B win_start "%out%\Windows\lean-fixed.exe" "%out%\Windows\fixed.o" "%out%\Windows\sha256.o" || exit /b 1
    ) else (
        Windows\lean-link-elf.exe --expect %%B _start "%out%\Linux\lean-fixed" "%out%\Linux\fixed.o" "%out%\Linux\sha256.o" || exit /b 1
    )
)
fc.exe /b Windows\lean-fixed.exe "%out%\Windows\lean-fixed.exe" >nul || exit /b 1
fc.exe /b Linux\lean-fixed "%out%\Linux\lean-fixed" >nul || exit /b 1
exit /b 0

:round
set "tool=%out%\Windows\lean-fixed.exe"
set "native=%out%\%~1\Native"
set "text=%out%\%~1\Images"
"%tool%" --check "Sample\%~1" || exit /b 1
"%tool%" "Sample\%~1" "%native%" || exit /b 1
"%tool%" --export "%native%" "%text%" || exit /b 1
"%tool%" --check "%text%" || exit /b 1
"%tool%" --export "%native%" "%text%" && exit /b 1
if not "%errorlevel%"=="1" exit /b 1
"%tool%" "%text%" "%native%" && exit /b 1
if not "%errorlevel%"=="1" exit /b 1
"%tool%" "%native%" "%out%\Rejected" && exit /b 1
if not "%errorlevel%"=="1" exit /b 1
if exist "%out%\Rejected" exit /b 1
for /f "usebackq delims=" %%A in ("Sample\%~1.txt") do (
    call :compare "%~1" "%%A" || exit /b 1
)
exit /b 0

:compare
set "name=%~2"
set "name=%name:/=\%"
fc.exe /b "Sample\%~1\%name%" "%text%\%name%" >nul || exit /b 1
exit /b 0
