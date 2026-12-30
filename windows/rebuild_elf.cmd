@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "rc=1"
set "out=Build-Windows-%RANDOM%-%RANDOM%"
mkdir "%out%" 2>nul || goto done
set "TEMP=%CD%\%out%"
set "TMP=%TEMP%"
ver
ver >"%out%\Report.txt"
echo Results in "%CD%\%out%"
echo [1/5] Checking the kit
if not exist SHA256SUMS.txt goto done
for /f "usebackq tokens=1,2" %%A in ("SHA256SUMS.txt") do (
    Windows\VerifyAssembly.exe --batch --sum "%%B" >"%out%\Digest.txt" || goto done
    findstr.exe /l /x /c:"SHA-256 %%A" "%out%\Digest.txt" >nul || goto done
)
echo PASS - input hashes.>>"%out%\Report.txt"
echo [2/5] Rebuilding the Windows tools and Linux files
call :round First ..\..\Windows >"%out%\First.log" 2>&1 || goto done
echo PASS - generation 1 from assembly.>>"%out%\Report.txt"
echo [3/5] Rebuilding everything with generation 1
call :round Second ..\First\Win >"%out%\Second.log" 2>&1 || goto done
echo PASS - generation 2 from generation 1.>>"%out%\Report.txt"
echo [4/5] Checking both generations
for /f "usebackq tokens=1,2" %%A in ("Expected\Windows.txt") do (
    fc.exe /b "%out%\First\%%A" "%out%\Second\%%A" >nul || goto done
    "%out%\Second\Win\VerifyAssembly.exe" --batch --sum "%out%\Second\%%A" >"%out%\Digest.txt" || goto done
    findstr.exe /l /x /c:"SHA-256 %%B" "%out%\Digest.txt" >nul || goto done
)
echo PASS - 7 COFF objects, 5 Windows programs and 224 Linux outputs.>>"%out%\Report.txt"
echo [5/5] Checking refusal paths
set "link=%out%\Second\Win\lean-link-elf.exe"
set "obj=%out%\Second\lean4\link-elf.o"
set "sha=%out%\Second\lean4\pack-sha256.o"
"%link%" --entry _start "%out%\Second\bin\lean" "%obj%" "%sha%" 2>"%out%\Exists.err"
if not "%errorlevel%"=="2" goto done
fc.exe /b "%out%\First\bin\lean" "%out%\Second\bin\lean" >nul || goto done
"%link%" --entry _start "%out%\Invalid" "%obj%" 2>"%out%\Missing.err"
if not "%errorlevel%"=="2" goto done
if exist "%out%\Invalid" goto done
"%link%" --expect 0000000000000000000000000000000000000000000000000000000000000000 _start "%out%\Invalid" "%obj%" "%sha%" 2>"%out%\Digest.err"
if not "%errorlevel%"=="2" goto done
if exist "%out%\Invalid" goto done
for %%F in ("%out%\Missing.err" "%out%\Digest.err" "%out%\Exists.err") do if %%~zF EQU 0 goto done
echo PASS - three refusals and no overwritten output.>>"%out%\Report.txt"
set "rc=0"
:done
if "%rc%"=="0" type "%out%\Report.txt"
if "%rc%"=="0" echo The ELF files are for Linux x86-64. Test on Linux with sh Linux.sh path-to-Second
if not "%rc%"=="0" echo FAIL - keep First.log and Second.log for diagnosis.
echo Results in "%CD%\%out%"
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:round
setlocal
set "seed=%~2"
mkdir "%out%\%~1" || exit /b 1
pushd "%out%\%~1" || exit /b 1
mkdir Win bin lean4\core-frontend lean4\frontend mathlib4 elan Aliases || goto failed
set /a cnt=0
for /f "usebackq tokens=1,2" %%A in ("..\..\Sources\Windows\OBJECTS.txt") do (
    "%seed%\lean-assemble-elf.exe" --expect %%B "..\..\Sources\Windows\%%A.s" "Win\%%A.o" || goto failed
    "%seed%\lean-object-elf.exe" --image "Win\%%A.o" "Win\%%A.s" || goto failed
    fc.exe /b "..\..\Sources\Windows\%%A.s" "Win\%%A.s" >nul || goto failed
    set /a cnt+=1 >nul
)
if not "%cnt%"=="7" goto failed
for /f "usebackq tokens=1,2,*" %%A in ("..\..\Expected\Tools.txt") do (
    "%seed%\lean-link.exe" --expect %%B win_start "Win\%%A" %%C || goto failed
    fc.exe /b "Win\%%A" "..\..\Windows\%%A" >nul || goto failed
    set /a cnt+=1 >nul
)
if not "%cnt%"=="12" goto failed
echo PASS - five Windows programs.
for /f "usebackq tokens=1,2" %%A in ("..\..\Expected\ELF.txt") do (
    Win\lean-assemble-elf.exe --expect %%B "..\..\Sources\ELF\%%A.s" "%%A.o" || goto failed
    Win\lean-object-elf.exe --image "%%A.o" "%%A.s" || goto failed
    fc.exe /b "..\..\Sources\ELF\%%A.s" "%%A.s" >nul || goto failed
    set /a cnt+=1 >nul
)
if not "%cnt%"=="189" goto failed
echo PASS - 177 ELF object round trips.
for /f "usebackq tokens=1,2,3,*" %%A in ("..\..\Expected\Links.txt") do (
    if "%%C"=="-" (
        Win\lean-link-elf.exe --archive-expect %%B "%%A" %%D || goto failed
    ) else (
        Win\lean-link-elf.exe --expect %%B %%C "%%A" %%D || goto failed
    )
    set /a cnt+=1 >nul
)
if not "%cnt%"=="229" goto failed
for /f "usebackq tokens=1" %%A in ("..\..\Expected\Aliases.txt") do (
    copy /b "bin\elan" "Aliases\%%A" >nul || goto failed
    set /a cnt+=1 >nul
)
if not "%cnt%"=="236" goto failed
echo PASS - 2 archives, 38 programs and 7 Elan names.
popd
exit /b 0
:failed
echo FAIL - round stopped after %cnt% outputs.
popd
exit /b 1
