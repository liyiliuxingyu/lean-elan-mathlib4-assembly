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
echo [1/4] Verify program and sample hashes
@CHECK@
echo PASS - checked the pinned files.>>"%out%\Report.txt"
echo [2/4] Create COFF and ELF from the Mathlib C wrapper and recover assembly
set "cc=Windows\lean-c-apply.exe"
for %%T in (coff elf) do (
  "%cc%" --%%T Example\Input.c "%out%\%%T.o" || goto done
  "%cc%" --recover "%out%\%%T.o" "%out%\%%T.s" || goto done
  "%cc%" --assemble "%out%\%%T.s" "%out%\%%T.back" || goto done
  fc.exe /b "%out%\%%T.o" "%out%\%%T.back" >nul || goto done
  fc.exe /b "Example\%%T.s" "%out%\%%T.s" >nul || goto done
)
fc.exe /b Windows\Translation.o "%out%\coff.o" >nul || goto done
fc.exe /b Linux\Translation.o "%out%\elf.o" >nul || goto done
echo PASS - two object formats and two assembly round trips.>>"%out%\Report.txt"
echo [3/4] Recover the four Windows object files from their fields
for %%K in (Driver Runtime Translation Back) do (
  Windows\lean-fieldview.exe build "Windows\%%K.field64" "%out%\%%K.o" || goto done
  fc.exe /b "Windows\%%K.o" "%out%\%%K.o" >nul || goto done
)
echo PASS - all four COFF objects reconstructed.>>"%out%\Report.txt"
echo [4/4] Compare default, signed, boundary and invalid inputs
for %%K in (Object Listing) do (
  call :exercise %%K || goto done
)
type "%out%\Listing.txt">>"%out%\Report.txt"
echo PASS - both translation programs and invalid argument checks.>>"%out%\Report.txt"
set "rc=0"
goto done

:exercise
set "exe=Windows\%~1.exe"
"%exe%" >"%out%\%~1.txt" || exit /b 1
fc.exe /b Example\Default.txt "%out%\%~1.txt" >nul || exit /b 1
"%exe%" 00001 -00 -7 -10 >"%out%\%~1-Signed.txt" || exit /b 1
fc.exe /b Example\Signed.txt "%out%\%~1-Signed.txt" >nul || exit /b 1
"%exe%" -42 19 10 >"%out%\%~1-Prefix.txt"
if not "%errorlevel%"=="2" exit /b 1
fc.exe /b Example\Prefix.txt "%out%\%~1-Prefix.txt" >nul || exit /b 1
for %%A in (-23171 +3 x 1.1 -) do (
  "%exe%" %%A 0 >"%out%\%~1-Bad.txt"
  if errorlevel 3 exit /b 1
  if not errorlevel 2 exit /b 1
  for %%B in ("%out%\%~1-Bad.txt") do if not %%~zB==0 exit /b 1
)
exit /b 0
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
