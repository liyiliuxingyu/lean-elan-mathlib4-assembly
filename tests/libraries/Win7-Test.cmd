@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "errorlevel="
set "rc=1"
set "out=Libraries-%RANDOM%-%RANDOM%"
mkdir "%out%" 2>nul || goto done
set "TEMP=%CD%\%out%"
set "TMP=%TEMP%"
echo Results in "%CD%\%out%"
ver >"%out%\Report.txt"
set "tools=%out%\Windows"
set "check=%tools%\VerifyAssembly.exe"
set "rel=%tools%\lean-library.exe"
echo [1/4] Building the verifier from assembly and checking the offline kit
if not exist Core.sha256 goto done
mkdir "%out%\Windows" || goto done
mkdir "%out%\Linux" || goto done
for %%A in (verify sha256) do (
    Windows\lean-reloc.exe build "Sources\Windows\%%A.s" "%tools%\%%A.o" || goto done
)
Windows\lean-link.exe --expect 19217e4527ff67bbf9b86b725e095509a916d19fe5f80f49c1e41ec1d33eb969 win_start "%check%" "%tools%\verify.o" "%tools%\sha256.o" || goto done
for /f "usebackq tokens=1,2" %%A in ("Core.sha256") do (
    call :sum "%%B" %%A || goto done
)
echo PASS - verifier rebuilt. Core inputs verified.>>"%out%\Report.txt"
echo [2/4] Rebuilding 11 objects and eight tools for both platforms
call :tools >"%out%\Tools.log" 2>&1 || goto done
echo PASS - 11 objects, five PE tools, three ELF tools and all four seeds.>>"%out%\Report.txt"
echo [3/4] Building all 29 libraries and three standalone inputs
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
echo [4/4] Checking symbol annotations, digests and occupied destinations
call :refusals >"%out%\Refusals.log" 2>&1 || goto done
echo PASS - four expected refusals. Existing files preserved.>>"%out%\Report.txt"
set "rc=0"
:done
if "%rc%"=="0" findstr.exe /b /c:"PASS - " "%out%\Report.txt"
if not "%rc%"=="0" echo FAIL - check "%out%" and free space before starting again.
popd
if /i not "%~1"=="--batch" pause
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
        Windows\lean-reloc.exe build "Sources\%%A\%%B.s" "%out%\%%A\%%B.o" || exit /b 1
    )
    call :sum "%out%\%%A\%%B.o" %%C || exit /b 1
    set /a n+=1
)
if not "%n%"=="11" exit /b 1
set /a n=0
for /f "usebackq tokens=1,2,3,*" %%A in ("Programs.txt") do (
    if not "%%B"=="VerifyAssembly.exe" call :link %%A %%B %%C %%D || exit /b 1
    call :sum "%out%\%%A\%%B" %%C || exit /b 1
    set /a n+=1
)
if not "%n%"=="8" exit /b 1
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
