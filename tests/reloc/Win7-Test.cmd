@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "errorlevel="
set "rc=1"
set "out=Reloc-%RANDOM%-%RANDOM%"
mkdir "%out%" 2>nul || goto done
set "TEMP=%CD%\%out%"
set "TMP=%TEMP%"
echo Results in "%CD%\%out%"
ver >"%out%\Report.txt"
echo [1/5] Verifying the offline kit
if not exist Core.sha256 goto done
for /f "usebackq tokens=1,2" %%A in ("Core.sha256") do (
    call :sum "%%B" %%A || goto done
)
echo PASS - offline inputs.>>"%out%\Report.txt"
echo [2/5] Rebuilding all eight tools from 11 assembly files
call :tools >"%out%\Tools.log" 2>&1 || goto done
echo PASS - 11 objects, five PE tools and three ELF tools.>>"%out%\Report.txt"
echo [3/5] Extracting xor3 and carry from two complete Mathlib objects
call :modules >"%out%\Modules.log" 2>&1 || goto done
echo PASS - two complete Basic.o files and four original functions.>>"%out%\Report.txt"
echo [4/5] Selecting a symbol, assembling the caller and linking four programs
call :calls >"%out%\Calls.log" 2>&1 || goto done
echo PASS - Windows sum 150, carry 232, 16 results. Both ELF programs matched.>>"%out%\Report.txt"
echo [5/5] Rejecting inconsistent rows and occupied outputs
call :refuse >"%out%\Refusals.log" 2>&1 || goto done
echo PASS - five refusals, both callers preserved.>>"%out%\Report.txt"
set "rc=0"
:done
if "%rc%"=="0" type "%out%\Report.txt"
if not "%rc%"=="0" echo FAIL - check "%out%", the inputs, free space and the path.
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:sum
Windows\VerifyAssembly.exe --batch --sum "%~1" >"%out%\Digest.txt" || exit /b 1
findstr.exe /l /x /c:"SHA-256 %~2" "%out%\Digest.txt" >nul || exit /b 1
exit /b 0

:tools
mkdir "%out%\Windows" || exit /b 1
mkdir "%out%\Linux" || exit /b 1
set /a n=0
for /f "usebackq tokens=1,2,3" %%A in ("Objects.txt") do (
    Windows\lean-reloc.exe build "Sources\%%A\%%B.s" "%out%\%%A\%%B.o" || exit /b 1
    call :sum "%out%\%%A\%%B.o" %%C || exit /b 1
    set /a n+=1
)
if not "%n%"=="11" exit /b 1
set /a n=0
for /f "usebackq tokens=1,2,3,*" %%A in ("Programs.txt") do (
    call :link %%A %%B %%C %%D || exit /b 1
    set /a n+=1
)
if not "%n%"=="8" exit /b 1
set "tools=%out%\Windows"
set "rel=%out%\Windows\lean-reloc.exe"
for /f "usebackq tokens=1,2" %%A in ("Objects.txt") do (
    "%rel%" dump "%out%\%%A\%%B.o" "%out%\%%A\%%B.s" || exit /b 1
    fc.exe /b "Sources\%%A\%%B.s" "%out%\%%A\%%B.s" >nul || exit /b 1
)
exit /b 0

:link
set "root=%out%\%~1"
set "dll=Windows\lean-link-elf.exe"
set "symbol=_start"
if "%~1"=="Windows" (
    set "dll=Windows\lean-link.exe"
    set "symbol=win_start"
)
set "units=%root%\%~4.o"
if not "%~5"=="" set "units=%units% %root%\%~5.o"
if not "%~6"=="" set "units=%units% %root%\%~6.o"
"%dll%" --expect %~3 %symbol% "%root%\%~2" %units% || exit /b 1
fc.exe /b "%~1\%~2" "%root%\%~2" >nul || exit /b 1
exit /b 0

:modules
set /a n=0
for /f "usebackq tokens=1-5" %%A in ("Modules.txt") do (
    call :module %%A %%B %%C %%D %%E || exit /b 1
    set /a n+=1
)
if not "%n%"=="2" exit /b 1
exit /b 0

:module
set "src=Demo\%~1"
set "d=%out%\%~1"
"%rel%" build "%src%\Basic.s" "%d%\Basic.o" || exit /b 1
call :sum "%d%\Basic.o" %~4 || exit /b 1
"%tools%\lean-slice.exe" "%d%\Basic.o" lp_mathlib_Bool_xor3 "%d%\Xor.inc" %~2 || exit /b 1
"%tools%\lean-slice.exe" "%d%\Basic.o" lp_mathlib_Bool_carry "%d%\Carry.inc" %~3 || exit /b 1
copy /b "%src%\Start.inc"+"%d%\Xor.inc"+"%src%\Gap.inc"+"%d%\Carry.inc"+"%src%\End.inc" "%d%\Functions.s" >nul || exit /b 1
"%rel%" build "%d%\Functions.s" "%d%\Functions.o" || exit /b 1
call :sum "%d%\Functions.o" %~5 || exit /b 1
exit /b 0

:calls
set /a n=0
for /f "usebackq tokens=1-5" %%A in ("Masks.txt") do (
    call :caller %%A %%B %%C %%D %%E || exit /b 1
    set /a n+=1
)
if not "%n%"=="4" exit /b 1
exit /b 0

:caller
set "src=Demo\%~1"
set "d=%out%\%~1"
set "dst=%out%\%~1\%~2"
copy /b "%src%\Header.inc"+"%src%\Call%~2.inc"+"%src%\Middle.inc"+"%src%\Reloc%~2.inc"+"%src%\Tail.inc" "%dst%.s" >nul || exit /b 1
"%rel%" build "%dst%.s" "%dst%.o" || exit /b 1
call :sum "%dst%.o" %~4 || exit /b 1
if "%~1"=="Windows" goto win
"%tools%\lean-link-elf.exe" --expect %~5 _start "%dst%" "%dst%.o" "%d%\Functions.o" || exit /b 1
exit /b 0
:win
"%tools%\lean-link.exe" --expect %~5 win_start "%dst%.exe" "%dst%.o" "%d%\Functions.o" || exit /b 1
"%dst%.exe"
if not "%errorlevel%"=="%~3" exit /b 1
echo PASS %~2 %~3
exit /b 0

:refuse
set "src=Demo\Windows"
set "d=%out%\Windows"
set "bad=%out%\Rejected.o"
copy /b "%src%\Header.inc"+"%src%\CallSum.inc"+"%src%\Middle.inc"+"%src%\RelocCarry.inc"+"%src%\Tail.inc" "%out%\Mixed.s" >nul || exit /b 1
call :reject build "%out%\Mixed.s" "%bad%" || exit /b 1
call :reject dump "%d%\Sum.o" "%d%\Carry.s" || exit /b 1
call :reject build "%d%\Carry.s" "%d%\Sum.o" || exit /b 1
call :reject check "%d%\Sum.o" "%d%\Carry.s" || exit /b 1
call :reject build "%d%\Xor.inc" "%bad%" || exit /b 1
"%rel%" check "%d%\Sum.o" "%d%\Sum.s" || exit /b 1
"%rel%" check "%d%\Carry.o" "%d%\Carry.s" || exit /b 1
exit /b 0

:reject
"%rel%" %*
if not "%errorlevel%"=="1" exit /b 1
if exist "%bad%" exit /b 1
exit /b 0
