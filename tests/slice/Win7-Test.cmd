@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "errorlevel="
set "rc=1"
set "out=Slice-%RANDOM%-%RANDOM%"
mkdir "%out%" 2>nul || goto done
set "TEMP=%CD%\%out%"
set "TMP=%TEMP%"
ver >"%out%\Report.txt"
echo Results in "%CD%\%out%"
echo [1/5] Verifying input files
if not exist Core.sha256 goto done
for /f "usebackq tokens=1,2" %%A in ("Core.sha256") do (
    call :sum "%%B" %%A || goto done
)
echo PASS - verified offline inputs.>>"%out%\Report.txt"
echo [2/5] Building lean-slice for Windows and Linux from Intel assembly
call :bootstrap >"%out%\Tools.log" 2>&1 || goto done
echo PASS - rebuilt both lean-slice programs.>>"%out%\Report.txt"
echo [3/5] Reconstructing 18 full GCC and Clang objects
call :objects >"%out%\Objects.log" 2>&1 || goto done
echo PASS - 18 complete objects, byte for byte.>>"%out%\Report.txt"
echo [4/5] Recovering 10 versions of Bool.xor3 and running five Windows programs
call :calls >"%out%\Calls.log" 2>&1 || goto done
echo PASS - 10 functions, 10 linked programs, 40 Windows results, each mask 150.>>"%out%\Report.txt"
echo [5/5] Checking refusals and occupied output
call :refusals >"%out%\Refusals.log" 2>&1 || goto done
echo PASS - five refusals, no partial file, existing file preserved.>>"%out%\Report.txt"
set "rc=0"
:done
if "%rc%"=="0" type "%out%\Report.txt"
if not "%rc%"=="0" echo FAIL - see the logs in "%out%". Check inputs, path and free space.
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:sum
Windows\VerifyAssembly.exe --batch --sum "%~1" >"%out%\Digest.txt" || exit /b 1
findstr.exe /l /x /c:"SHA-256 %~2" "%out%\Digest.txt" >nul || exit /b 1
exit /b 0

:bootstrap
mkdir "%out%\Windows" || exit /b 1
mkdir "%out%\Linux" || exit /b 1
for /f "usebackq tokens=1,2,3" %%A in ("Tools.txt") do (
    Windows\lean-assemble-elf.exe --expect %%B "Sources\%%A\slice.s" "%out%\%%A\slice.o" || exit /b 1
    Windows\lean-object-elf.exe --image "%out%\%%A\slice.o" "%out%\%%A\slice.s" || exit /b 1
    fc.exe /b "Sources\%%A\slice.s" "%out%\%%A\slice.s" >nul || exit /b 1
    if "%%A"=="Windows" (
        Windows\lean-link.exe --expect %%C win_start "%out%\Windows\lean-slice.exe" "%out%\Windows\slice.o" || exit /b 1
        fc.exe /b Windows\lean-slice.exe "%out%\Windows\lean-slice.exe" >nul || exit /b 1
    ) else (
        Windows\lean-link-elf.exe --expect %%C _start "%out%\Linux\lean-slice" "%out%\Linux\slice.o" || exit /b 1
        fc.exe /b Linux\lean-slice "%out%\Linux\lean-slice" >nul || exit /b 1
    )
)
set "slice=%out%\Windows\lean-slice.exe"
if not exist "%slice%" exit /b 1
if not exist "%out%\Linux\lean-slice" exit /b 1
exit /b 0

:objects
set /a n=0
for /f "usebackq tokens=1,2,3" %%A in ("Objects.txt") do (
    Windows\lean-object-elf.exe --image "Objects\%%A\%%B\Direct.o" "%out%\%%A\%%B.s" || exit /b 1
    fc.exe /b "Objects\%%A\%%B\Recovered.s" "%out%\%%A\%%B.s" >nul || exit /b 1
    Windows\lean-assemble-elf.exe --expect %%C "%out%\%%A\%%B.s" "%out%\%%A\%%B.o" || exit /b 1
    fc.exe /b "Objects\%%A\%%B\Direct.o" "%out%\%%A\%%B.o" >nul || exit /b 1
    set /a n+=1
)
if not "%n%"=="18" exit /b 1
exit /b 0

:calls
set /a n=0
set /a runs=0
for /f "usebackq tokens=1-6" %%A in ("Calls.txt") do (
    call :probe %%A %%B %%C %%D %%E %%F || exit /b 1
    set /a n+=1
)
if not "%n%-%runs%"=="10-5" exit /b 1
exit /b 0

:probe
set "id=%~1%~2"
set "dst=%out%\%~1%~2"
mkdir "%dst%" || exit /b 1
"%slice%" "%out%\%~1\Basic%~2.o" lp_mathlib_Bool_xor3 "%dst%\Body.inc" %~3 || exit /b 1
call :sum "%dst%\Body.inc" %~4 || exit /b 1
copy /b "Calls\%id%\Start.inc"+"%dst%\Body.inc"+"Calls\%id%\End.inc" "%dst%\Call.s" >nul || exit /b 1
Windows\lean-assemble-elf.exe --expect %~5 "%dst%\Call.s" "%dst%\Call.o" || exit /b 1
if "%~1"=="Windows" goto run
Windows\lean-link-elf.exe --expect %~6 _start "%dst%\check" "%dst%\Call.o" || exit /b 1
exit /b 0
:run
Windows\lean-link.exe --expect %~6 win_start "%dst%\Check.exe" "%dst%\Call.o" || exit /b 1
"%dst%\Check.exe"
if not "%errorlevel%"=="150" exit /b 1
echo PASS %id% 150
set /a runs+=1
exit /b 0

:refusals
set "obj=%out%\Windows\Basic0.o"
set "bad=%out%\Rejected.inc"
call :reject "%obj%" missing "%bad%" || exit /b 1
call :reject "%obj%" lp_mathlib_Bool_xor3 "%bad%" ffffffff || exit /b 1
call :reject "%obj%" initialize_mathlib_Mathlib_Data_Bool_Basic "%bad%" || exit /b 1
call :reject "%out%\Linux\Basic0.o" initialize_mathlib_Mathlib_Data_Bool_Basic "%bad%" || exit /b 1
copy /b Calls.txt "%out%\Taken.inc" >nul || exit /b 1
call :reject "%obj%" lp_mathlib_Bool_xor3 "%out%\Taken.inc" || exit /b 1
fc.exe /b Calls.txt "%out%\Taken.inc" >nul || exit /b 1
exit /b 0

:reject
"%slice%" %*
if not "%errorlevel%"=="1" exit /b 1
if exist "%bad%" exit /b 1
exit /b 0
