@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "errorlevel="
set "rc=1"
set "out="
call :reserve || goto done
set "TEMP=%CD%\%out%"
set "TMP=%TEMP%"
ver >"%out%\Report.txt"
echo Results in "%CD%\%out%"
echo [1/5] Verify native programs and test data
@CHECK@
echo PASS - verified program and input hashes.>>"%out%\Report.txt"
echo [2/5] Rebuild runtime and drivers from object fields
for %%K in (Runtime Run Shared Stress) do (
  Windows\lean-fieldview.exe build "Windows\%%K.field64" "%out%\%%K.o" || goto done
  fc.exe /b "Windows\%%K.o" "%out%\%%K.o" >nul || goto done
)
echo PASS - all four COFF objects reconstructed.>>"%out%\Report.txt"
echo [3/5] Run the functions from original objects and reassembled source
for %%K in (Object Listing) do (
  echo Running %%K
  Windows\%%K.exe >"%out%\%%K.txt" || goto done
  fc.exe /b Expected.txt "%out%\%%K.txt" >nul || goto done
  echo %%K>>"%out%\Report.txt"
  type "%out%\%%K.txt">>"%out%\Report.txt"
  for %%I in (0 511 512 1516 3290 6929 7480 9662) do (
    Windows\%%K.exe %%I >"%out%\%%K-%%I.txt" || goto done
    fc.exe /b "Example\Row%%I.txt" "%out%\%%K-%%I.txt" >nul || goto done
  )
)
echo PASS - row samples agree.>>"%out%\Report.txt"
echo [4/5] Verify depth, capture limits and concurrent access
for %%K in (Stress Shared) do (
  Windows\%%K.exe >"%out%\%%K.txt" || goto done
  fc.exe /b "Example\%%K.txt" "%out%\%%K.txt" >nul || goto done
  type "%out%\%%K.txt">>"%out%\Report.txt"
)
echo [5/5] Extract function 3290 and round-trip COFF and ELF
set "cc=Windows\lean-c-apply.exe"
"%cc%" --pick 218 C\C006.batch "%out%\Test.c" || goto done
for %%T in (coff elf) do (
  "%cc%" --%%T "%out%\Test.c" "%out%\%%T.o" || goto done
  "%cc%" --recover "%out%\%%T.o" "%out%\%%T.s" || goto done
  "%cc%" --assemble "%out%\%%T.s" "%out%\%%T.back" || goto done
  fc.exe /b "%out%\%%T.o" "%out%\%%T.back" >nul || goto done
  fc.exe /b "Example\%%T.s" "%out%\%%T.s" >nul || goto done
)
echo PASS - both formats rebuilt from assembly.>>"%out%\Report.txt"
echo PASS - all native runtime tests completed.>>"%out%\Report.txt"
set "rc=0"
:done
if defined out if exist "%out%\Report.txt" type "%out%\Report.txt"
if not "%rc%"=="0" echo FAIL - inspect the last attempted step.
if /i not "%~1"=="--batch" pause
popd
exit /b %rc%

:check
Windows\VerifyAssembly.exe --batch --sum "%~1" >"%out%\Digest.txt" || exit /b 1
findstr.exe /x /l /c:"SHA-256 %~2" "%out%\Digest.txt" >nul || exit /b 1
exit /b 0

:reserve
set "RANDOM="
set "attempt=0"
:another
set /a attempt+=1 >nul
if %attempt% gtr 48 exit /b 1
set "out=Check-%RANDOM%-%RANDOM%"
mkdir "%out%" 2>nul && exit /b 0
if exist "%out%" goto another
set "out="
exit /b 1
