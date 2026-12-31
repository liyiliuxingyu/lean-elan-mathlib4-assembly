@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "errorlevel="
set "rc=1"
set "out=Fields-%RANDOM%-%RANDOM%"
mkdir "%out%" 2>nul || goto done
set "TEMP=%CD%\%out%"
set "TMP=%TEMP%"
echo Results in "%CD%\%out%"
ver >"%out%\Report.txt"
set "tools=%out%\Windows"
set "check=%tools%\VerifyAssembly.exe"
set "rel=%tools%\lean-fieldlib.exe"
set "fixed=%tools%\lean-fieldpack.exe"
set "linker=%tools%\lean-link-pie.exe"
echo [1/5] Building the verifier from assembly and checking the offline kit
if not exist Core.sha256 goto done
mkdir "%out%\Windows" || goto done
mkdir "%out%\Linux" || goto done
for %%A in (verify sha256) do (
    Windows\lean-fields.exe build "Sources\Windows\%%A.s" "%tools%\%%A.o" || goto done
)
Windows\lean-link.exe --expect 19217e4527ff67bbf9b86b725e095509a916d19fe5f80f49c1e41ec1d33eb969 win_start "%check%" "%tools%\verify.o" "%tools%\sha256.o" || goto done
for /f "usebackq tokens=1,2" %%A in ("Core.sha256") do (
    call :sum "%%B" %%A || goto done
)
echo PASS - verifier rebuilt. Core inputs verified.>>"%out%\Report.txt"
echo [2/5] Rebuilding 17 objects and 12 tools for both platforms
call :tools >"%out%\Tools.log" 2>&1 || goto done
echo PASS - 17 objects, seven PE tools, five ELF tools and all four seeds.>>"%out%\Report.txt"
echo [3/5] Building and checking three startup objects with compressed debug sections
call :startup >"%out%\Startup.log" 2>&1 || goto done
echo PASS - 81 startup relocations. Modified source rejected.>>"%out%\Report.txt"
echo [4/5] Rebuilding Windows and Linux sample archives and exporting them again
for %%A in (Windows Linux) do (
    call :example %%A >"%out%\%%A.log" 2>&1 || goto done
)
echo PASS - 28 modules and both catalogs matched. Existing outputs preserved.>>"%out%\Report.txt"
echo [5/5] Assembling Windows link inputs and testing four refusal cases
mkdir "%out%\Inputs" || goto done
set /a n=0
for /f "usebackq tokens=1,2,3" %%A in ("Libraries.txt") do (
    echo Building %%C
    "%rel%" archive %%A %%B "Library\%%C.s" "%out%\Inputs\%%C" >>"%out%\Archive.log" 2>&1 || goto done
    call :sum "%out%\Inputs\%%C" %%B || goto done
    echo %%B  %%C>>"%out%\Report.txt"
    set /a n+=1
)
if not "%n%"=="32" goto done
echo PASS - all 32 inputs, 14001 members and 66062337 bytes matched.>>"%out%\Report.txt"
call :refusals >"%out%\Refusals.log" 2>&1 || goto done
echo PASS - four expected refusals. Existing files preserved.>>"%out%\Report.txt"
if /i "%~1"=="--full" (
    echo Building 12120 modules, 172 runtime objects and seven Linux programs
    call :all || goto done
)
set "rc=0"
:done
if "%rc%"=="0" findstr.exe /b /c:"PASS - " "%out%\Report.txt"
if not "%rc%"=="0" echo FAIL - check "%out%", the inputs, free space and the path.
popd
if /i not "%~1"=="--batch" if /i not "%~2"=="--batch" pause
exit /b %rc%

:refusals
set "bad=%out%\Rejected.o"
for /f "usebackq tokens=1,2,3" %%A in ("Example.txt") do (
    call :reject %%A %%B Changed.txt "%bad%" || exit /b 1
    call :reject %%A %%B Legacy.txt "%bad%" || exit /b 1
    call :reject %%A 0000000000000000000000000000000000000000000000000000000000000000 "Library\%%C.s" "%bad%" || exit /b 1
    call :reject %%A %%B "Library\%%C.s" "%out%\Inputs\%%C" || exit /b 1
    call :sum "%out%\Inputs\%%C" %%B || exit /b 1
    exit /b 0
)
exit /b 1

:reject
"%rel%" archive %*
if not "%errorlevel%"=="1" exit /b 1
if exist "%bad%" exit /b 1
exit /b 0

:sum
"%check%" --batch --sum "%~1" >"%out%\Digest.txt" || exit /b 1
findstr.exe /l /x /c:"SHA-256 %~2" "%out%\Digest.txt" >nul || exit /b 1
exit /b 0

:tools
set /a n=0
for /f "usebackq tokens=1,2,3" %%A in ("Objects.txt") do (
    if not exist "%out%\%%A\%%B.o" (
        Windows\lean-fields.exe build "Sources\%%A\%%B.s" "%out%\%%A\%%B.o" || exit /b 1
    )
    call :sum "%out%\%%A\%%B.o" %%C || exit /b 1
    set /a n+=1
)
if not "%n%"=="17" exit /b 1
set /a n=0
for /f "usebackq tokens=1,2,3,*" %%A in ("Programs.txt") do (
    if not "%%B"=="VerifyAssembly.exe" call :link %%A %%B %%C %%D || exit /b 1
    call :sum "%out%\%%A\%%B" %%C || exit /b 1
    set /a n+=1
)
if not "%n%"=="12" exit /b 1
for /f "usebackq tokens=1,2" %%A in ("Objects.txt") do (
    "%rel%" dump "%out%\%%A\%%B.o" "%out%\%%A\%%B.s" || exit /b 1
    fc.exe /b "Sources\%%A\%%B.s" "%out%\%%A\%%B.s" >nul || exit /b 1
)
exit /b 0

:link
set "root=%out%\%~1"
set "dll=%tools%\lean-link-elf.exe"
set "symbol=_start"
if "%~1"=="Windows" (
    set "dll=Windows\lean-link.exe"
    set "symbol=win_start"
)
set "units=%root%\%~4.o"
if not "%~5"=="" set "units=%units% %root%\%~5.o"
if not "%~6"=="" set "units=%units% %root%\%~6.o"
"%dll%" --expect %~3 %symbol% "%root%\%~2" %units% || exit /b 1
if exist "%~1\%~2" fc.exe /b "%~1\%~2" "%root%\%~2" >nul || exit /b 1
exit /b 0

:startup
set /a n=0
for /f "usebackq tokens=1,2" %%A in ("Startup\Objects.txt") do (
    "%rel%" build "Startup\%%A.s" "%out%\%%A.o" || exit /b 1
    call :sum "%out%\%%A.o" %%B || exit /b 1
    "%rel%" dump "%out%\%%A.o" "%out%\%%A.s" || exit /b 1
    fc.exe /b "Startup\%%A.s" "%out%\%%A.s" >nul || exit /b 1
    set /a n+=1
)
if not "%n%"=="3" exit /b 1
copy /b Startup\Scrt1.s "%out%\Bad.s" >nul || exit /b 1
echo X>>"%out%\Bad.s"
"%rel%" build "%out%\Bad.s" "%out%\Rejected.o"
if not "%errorlevel%"=="1" exit /b 1
if exist "%out%\Rejected.o" exit /b 1
exit /b 0

:example
set "src=Sample\%1"
set "box=%out%\%1\Box"
set "ret=%out%\%1\Export"
"%fixed%" "%src%" "%box%" || exit /b 1
"%fixed%" "%src%" "%box%"
if not "%errorlevel%"=="1" exit /b 1
"%fixed%" --export "%box%" "%ret%" || exit /b 1
fc.exe /b "%src%\ASSEMBLY.json" "%ret%\ASSEMBLY.json" >nul || exit /b 1
"%fixed%" --check "%ret%" || exit /b 1
exit /b 0

:all
if not exist Profiles\Targets.txt exit /b 1
"%fixed%" Modules "%out%\Native" >"%out%\Modules.log" 2>&1 || exit /b 1
"%fixed%" --images Runtime "%out%\Support" >"%out%\Runtime.log" 2>&1 || exit /b 1
mkdir "%out%\bin" || exit /b 1
set "sup=%out%\Support"
set "nat=%out%\Native"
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
