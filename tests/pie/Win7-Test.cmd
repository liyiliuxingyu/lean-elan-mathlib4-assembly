@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "rc=1"
set "full="
if /i "%~1"=="--full" (
    set "full=1"
    shift
)
set "out=PIE-%RANDOM%-%RANDOM%"
mkdir "%out%" 2>nul || goto done
set "TEMP=%CD%\%out%"
set "TMP=%TEMP%"
echo Results in "%CD%\%out%"
ver >"%out%\Report.txt"
echo [1/4] Checking tools and sample inputs
if not exist Core.sha256 goto done
for /f "usebackq tokens=1,2" %%A in ("Core.sha256") do (
    call :sum "%%B" %%A || goto done
)
echo PASS - checked the tools, sample inputs and scripts.>>"%out%\Report.txt"
echo [2/4] Rebuilding Windows and Linux tools from assembly
call :bootstrap >"%out%\Tools.log" 2>&1 || goto done
echo PASS - six objects and four programs rebuilt from assembly.>>"%out%\Report.txt"
echo [3/4] Linking an ELF program with the original Mathlib Bool.xor3
call :example >"%out%\Sample.log" 2>&1 || goto done
echo PASS - 11 relocations, all six kinds and the exact 3528-byte Linux executable.>>"%out%\Report.txt"
echo [4/4] Checking wrong order, altered data, wrong layout and an occupied output
call :refusals >"%out%\Refusals.log" 2>&1 || goto done
echo PASS - four expected failures and unchanged output.>>"%out%\Report.txt"
if defined full (
    echo Building the complete Linux libraries from 12120 modules and 172 support objects
    call :all || goto done
)
set "rc=0"
:done
if "%rc%"=="0" type "%out%\Report.txt"
if not "%rc%"=="0" echo FAIL - see the log files in "%out%". Check the kit, free space and the path.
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
for /f "usebackq tokens=1,2,3" %%A in ("Sources\Objects.txt") do (
    Windows\lean-assemble-elf.exe --expect %%C "Sources\%%A\%%B.s" "%out%\%%A\%%B.o" || exit /b 1
    Windows\lean-object-elf.exe --image "%out%\%%A\%%B.o" "%out%\%%A\%%B.s" || exit /b 1
    fc.exe /b "Sources\%%A\%%B.s" "%out%\%%A\%%B.s" >nul || exit /b 1
)
for /f "usebackq tokens=1,2,3,4" %%A in ("Sources\Programs.txt") do (
    if "%%A"=="Windows" (
        Windows\lean-link.exe --expect %%D win_start "%out%\Windows\%%B.exe" "%out%\Windows\%%C.o" "%out%\Windows\sha256.o" || exit /b 1
        fc.exe /b "Windows\%%B.exe" "%out%\Windows\%%B.exe" >nul || exit /b 1
    ) else (
        Windows\lean-link-elf.exe --expect %%D _start "%out%\Linux\%%B" "%out%\Linux\%%C.o" "%out%\Linux\sha256.o" || exit /b 1
        fc.exe /b "Linux\%%B" "%out%\Linux\%%B" >nul || exit /b 1
    )
)
set "fixed=%out%\Windows\lean-fixed.exe"
set "linker=%out%\Windows\lean-link-pie.exe"
exit /b 0

:example
"%fixed%" Sample\Linux "%out%\Box" || exit /b 1
for /f "usebackq tokens=1,2" %%A in ("Demo\Objects.txt") do (
    Windows\lean-assemble-elf.exe --expect %%B "Demo\%%A.s" "%out%\%%A.o" || exit /b 1
)
set "archive=%out%\Box\libLeanAsm.a"
set "exe=%out%\xor3"
"%linker%" Demo\xor3.layout "%exe%" "%out%\Entry.o" "%out%\Data.o" "%archive%" || exit /b 1
call :sum "%exe%" ee78e629e91746c22207b4ca0e4eba20f341fed4dc6ab631ba5db9cb3b1ab987 || exit /b 1
exit /b 0

:refusals
set "bad=%out%\Rejected"
copy /b "%out%\Data.o" "%out%\Changed.o" >nul || exit /b 1
echo X>>"%out%\Changed.o"
call :reject Demo\xor3.layout "%bad%" "%out%\Data.o" "%out%\Entry.o" "%archive%" || exit /b 1
call :reject Demo\xor3.layout "%bad%" "%out%\Entry.o" "%out%\Changed.o" "%archive%" || exit /b 1
call :reject Demo\Info.json "%bad%" "%out%\Entry.o" "%out%\Data.o" "%archive%" || exit /b 1
call :reject Demo\xor3.layout "%exe%" "%out%\Entry.o" "%out%\Data.o" "%archive%" || exit /b 1
call :sum "%exe%" ee78e629e91746c22207b4ca0e4eba20f341fed4dc6ab631ba5db9cb3b1ab987 || exit /b 1
exit /b 0

:reject
"%linker%" %*
if not "%errorlevel%"=="1" exit /b 1
if exist "%bad%" exit /b 1
exit /b 0

:all
if not exist Profiles\Targets.txt exit /b 1
"%fixed%" Modules "%out%\Native" >"%out%\Modules.log" 2>&1 || exit /b 1
"%fixed%" --images Runtime "%out%\Support" >"%out%\Runtime.log" 2>&1 || exit /b 1
mkdir "%out%\bin" || exit /b 1
set "sup=%out%\Support"
set "nat=%out%\Native"
for /f "usebackq tokens=1,2" %%A in ("Startup\Objects.txt") do (
    Windows\lean-assemble-elf.exe --expect %%B "Startup\%%A.s" "%out%\%%A.o" || exit /b 1
)
echo PASS - modules, archives, runtime and three startup objects.>>"%out%\Report.txt"
for /f "usebackq tokens=1,2,3,4" %%A in ("Profiles\Targets.txt") do (
    call :target %%A %%B %%C %%D || exit /b 1
)
for %%A in (lean lake leanir leanchecker leanexport leanc everything) do if not exist "%out%\bin\%%A" exit /b 1
echo PASS - all seven Linux programs linked from assembly.>>"%out%\Report.txt"
exit /b 0

:target
echo Linking %2
set driver="%nat%\programs\%3.o"
if "%1"=="shell" set driver="%sup%\lean.o" "%sup%\shell.o"
if "%1"=="everything" set driver="%sup%\Everything.o"
"%linker%" "Profiles\%1.layout" "%out%\bin\%2" "%out%\Scrt1.o" "%out%\crti.o" "%sup%\dso-handle.o" %driver% "%sup%\platform.o" "%nat%\libLeanAsm.a" "%sup%\libLeanCoreAsm.a" "%sup%\libLeanRuntimeAsm.a" "%sup%\libCadicalAsm.a" "%out%\crtn.o" >"%out%\%2.log" 2>&1 || exit /b 1
call :sum "%out%\bin\%2" %4 || exit /b 1
>>"%out%\Report.txt" echo %4  %2
exit /b 0
