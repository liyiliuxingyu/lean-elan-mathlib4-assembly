@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "errorlevel="
set "rc=1"
set "out=Symbols-%RANDOM%-%RANDOM%"
mkdir "%out%" 2>nul || goto done
set "TEMP=%CD%\%out%"
set "TMP=%TEMP%"
echo Results in "%CD%\%out%"
ver >"%out%\Report.txt"
set "tools=%out%\Windows"
set "check=%tools%\VerifyAssembly.exe"
set "rel=%tools%\lean-symbol.exe"
set "boot=%out%\Boot"
echo [1/5] Building the symbol assembler from three bootstrap listings
if not exist Core.sha256 goto done
for %%A in (Boot Windows Linux Examples) do mkdir "%out%\%%A" || goto done
for %%A in (symbol inflate sha256) do (
    Windows\lean-reloc.exe build "Boot\Windows\%%A.s" "%boot%\%%A.o" || goto done
)
Windows\lean-link.exe --expect ad8c58dec603e7ac8caea423754067a1ee1d263797d43519dec485d8cdbfc46e win_start "%boot%\lean-symbol.exe" "%boot%\symbol.o" "%boot%\inflate.o" "%boot%\sha256.o" || goto done
for %%A in (verify sha256) do (
    "%boot%\lean-symbol.exe" build "Sources\Windows\%%A.s" "%tools%\%%A.o" || goto done
)
Windows\lean-link.exe --expect 19217e4527ff67bbf9b86b725e095509a916d19fe5f80f49c1e41ec1d33eb969 win_start "%check%" "%tools%\verify.o" "%tools%\sha256.o" || goto done
for /f "usebackq tokens=1,2" %%A in ("Core.sha256") do (
    call :sum "%%B" %%A || goto done
)
echo PASS - symbol assembler and verifier built. Core inputs verified.>>"%out%\Report.txt"
echo [2/5] Rebuilding 13 objects and eight tools from explicit symbols
call :tools >"%out%\Tools.log" 2>&1 || goto done
fc.exe /b "%boot%\lean-symbol.exe" "%rel%" >nul || goto done
echo PASS - 13 objects, five PE tools, three ELF tools and all four seeds.>>"%out%\Report.txt"
echo [3/5] Checking the original objects, names and auxiliary records
call :examples >"%out%\Examples.log" 2>&1 || goto done
echo PASS - 16 original objects, two callers, two Mathlib modules and four function tables.>>"%out%\Report.txt"
echo [4/5] Linking both examples and running the Windows programs
call :demo >"%out%\Demo.log" 2>&1 || goto done
echo PASS - two changed bytes. Windows sum mask 150 and carry mask 232.>>"%out%\Report.txt"
echo [5/5] Checking incorrect names, indices and destinations
call :refusals >"%out%\Refusals.log" 2>&1 || goto done
echo PASS - six expected refusals. Existing files preserved.>>"%out%\Report.txt"
set "rc=0"
:done
if "%rc%"=="0" findstr.exe /b /c:"PASS - " "%out%\Report.txt"
if not "%rc%"=="0" echo FAIL - check "%out%" and available disk space.
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:examples
set /a n=0
for /f "usebackq tokens=1,2" %%A in ("Examples.txt") do (
    "%rel%" build "%%A.s" "%out%\%%A.o" || exit /b 1
    call :sum "%out%\%%A.o" %%B || exit /b 1
    "%rel%" check "%out%\%%A.o" "%%A.s" || exit /b 1
    echo %%B  %%A.o>>"%out%\Report.txt"
    set /a n+=1
)
if not "%n%"=="24" exit /b 1
exit /b 0

:demo
set /a n=0
for /f "usebackq tokens=1,2,3,4,5" %%A in ("Programs-Demo.txt") do (
    call :program %%A %%B %%C %%D %%E || exit /b 1
    set /a n+=1
)
if not "%n%"=="4" exit /b 1
exit /b 0

:program
set "dir=%out%\%~1"
set "linker=%tools%\lean-link-elf.exe"
set "symbol=_start"
if "%~1"=="Windows" (
    set "linker=%tools%\lean-link.exe"
    set "symbol=win_start"
)
"%linker%" --expect %~4 %symbol% "%dir%\%~3" "%dir%\Main.o" "%dir%\%~2.o" || exit /b 1
call :sum "%dir%\%~3" %~4 || exit /b 1
if "%~1"=="Linux" exit /b 0
"%dir%\%~3"
if not "%errorlevel%"=="%~5" exit /b 1
echo %~3 %~5>>"%out%\Report.txt"
exit /b 0

:refusals
set "bad=%out%\Rejected.o"
for %%A in (BadIndex BadNote Legacy Truncated) do (
    "%rel%" build "%%A.txt" "%bad%"
    if errorlevel 2 exit /b 1
    if not errorlevel 1 exit /b 1
    if exist "%bad%" exit /b 1
)
"%rel%" check "%tools%\Original.o" "Windows\Swapped.s"
if not "%errorlevel%"=="1" exit /b 1
"%rel%" build "Windows\Original.s" "%tools%\Swapped.o"
if not "%errorlevel%"=="1" exit /b 1
"%rel%" check "%tools%\Swapped.o" "Windows\Swapped.s" || exit /b 1
exit /b 0

:sum
"%check%" --batch --sum "%~1" >"%out%\Digest.txt" || exit /b 1
findstr.exe /l /x /c:"SHA-256 %~2" "%out%\Digest.txt" >nul || exit /b 1
exit /b 0

:tools
set /a n=0
for /f "usebackq tokens=1,2,3" %%A in ("Objects.txt") do (
    if not exist "%out%\%%A\%%B.o" (
        "%boot%\lean-symbol.exe" build "Sources\%%A\%%B.s" "%out%\%%A\%%B.o" || exit /b 1
    )
    call :sum "%out%\%%A\%%B.o" %%C || exit /b 1
    set /a n+=1
)
if not "%n%"=="13" exit /b 1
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
