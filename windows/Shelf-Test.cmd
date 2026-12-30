@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
set "ir=%~f2"
pushd "%~dp0" || exit /b 2
if not defined ir set "ir=%CD%\C"
set "PATH=%SystemRoot%\System32"
set "rc=1"
set "out=Check-%RANDOM%-%RANDOM%"
mkdir "%out%" 2>nul || goto done
set "TEMP=%CD%\%out%"
set "TMP=%TEMP%"
ver
ver >"%out%\Report.txt"
echo Output in "%CD%\%out%"
echo [1/4] Restoring linker and entry objects
for /f "usebackq tokens=1,2" %%A in ("Windows\Native.txt") do (
  if "%%B"=="Link.o" Windows\lean-assemble.exe --expect %%A Windows\Records\Link.s "%out%\Link.o" || goto done
  if "%%B"=="Hash.o" Windows\lean-assemble.exe --expect %%A Windows\Records\Hash.s "%out%\Hash.o" || goto done
  if "%%B"=="Entry.o" Windows\lean-assemble.exe --expect %%A Windows\Records\Entry.s "%out%\Entry.o" || goto done
  if "%%B"=="lean-link-library.exe" set "linksha=%%A"
  if "%%B"=="Lean216.exe" set "imagesha=%%A"
)
Windows\lean-link.exe --expect %linksha% win_start "%out%\lean-link-library.exe" "%out%\Link.o" "%out%\Hash.o" || goto done
fc.exe /b Windows\lean-link-library.exe "%out%\lean-link-library.exe" >nul || goto done
echo PASS - linker and driver objects.>>"%out%\Report.txt"
echo [2/4] Compiling 212 exports in 83 modules and checking their assembly
set "count=0"
for /f "usebackq tokens=1-5" %%A in ("Windows\Jobs.txt") do (
  call :unit %%A %%B %%C %%D %%E || goto done
)
if not "%count%"=="212" goto done
echo PASS - 212 original C exports, assembler records and COFF objects.>>"%out%\Report.txt"
echo [3/4] Linking the complete 212-function executable
pushd "%out%" || goto done
.\lean-link-library.exe --expect %imagesha% win_start Lean216.exe Entry.o @@GROUPS@@ || goto bad
fc.exe /b Lean216.exe ..\Windows\Lean216.exe >nul || goto bad
echo PASS - both executable images match.>>Report.txt
echo [4/4] Testing names, examples, invalid input and official C results
.\Lean216.exe --test >>Report.txt || goto bad
.\Lean216.exe --list >Actual.txt || goto bad
fc.exe /b ..\Index.txt Actual.txt >nul || goto bad
.\Lean216.exe --batch ..\Examples.txt >Examples.txt || goto bad
fc.exe /b ..\Expected.txt Examples.txt >nul || goto bad
.\Lean216.exe --batch ..\Control\Inputs.txt >Observed.txt || goto bad
fc.exe /b ..\Control\Golden.txt Observed.txt >nul || goto bad
.\Lean216.exe --batch ..\Control\Rejected.txt >Empty.txt 2>Reason.txt
if not "%errorlevel%"=="7" goto bad
for %%A in (Empty.txt) do if not "%%~zA"=="0" goto bad
echo PASS - all 216 IDs, 16324 reference results and atomic batch rejection.>>Report.txt
type Report.txt
popd
set "rc=0"
goto done
:bad
popd
:done
if not "%rc%"=="0" echo FAIL - keep the output directory for diagnosis.
echo Results in "%CD%\%out%"
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:unit
set "dep="
if not "%~5"=="-" set dep="%ir%\%~5"
set "dest=%out%\%~1"
Windows\lean-c-%~2.exe --asm %~3 "%ir%\%~4" %dep% >"%dest%.s" || exit /b 1
fc.exe /b "%dest%.s" "Windows\Records\%~1.s" >nul || exit /b 1
Windows\lean-c-%~2.exe --object %~3 "%ir%\%~4" %dep% "%dest%.direct.o" || exit /b 1
Windows\lean.exe --assemble-u64 "%dest%.s" "%dest%.o" || exit /b 1
fc.exe /b "%dest%.o" "%dest%.direct.o" >nul || exit /b 1
set /a count+=1 >nul
if "%count%"=="50" echo Checked 50
if "%count%"=="100" echo Checked 100
if "%count%"=="150" echo Checked 150
if "%count%"=="200" echo Checked 200
exit /b 0
