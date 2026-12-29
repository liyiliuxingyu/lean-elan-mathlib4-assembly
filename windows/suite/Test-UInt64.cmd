@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "LEAN_PATH="
set "LEAN_SYSROOT="
set "LEAN_SRC_PATH="
set "LEAN_NUM_THREADS=2"
set "rc=1"
rem Separate cmd processes can produce the same pair of random numbers.
set "folder=UInt64-%RANDOM%-%RANDOM%"
set "d=%folder%"
set /a tries=0 >nul
:reserve
mkdir "%d%" 2>nul && goto reserved
if not exist "%d%" goto failed
if %tries% GEQ 32 goto failed
set /a tries+=1 >nul
set "d=%folder%-%tries%"
goto reserve
:reserved
set "TEMP=%CD%\%d%"
set "TMP=%TEMP%"
set "tool=LeanAsm-Windows-x64\bin\lean.exe"
echo [1/2] Direct compiler for the UInt64 subset
"%tool%" --compile-u64-o "Compare\Mix.lean" "%d%\Original.o" || goto failed
"%tool%" --disassemble-u64-o "%d%\Original.o" >"%d%\Original.s" || goto failed
"%tool%" --assemble-u64 "%d%\Original.s" "%d%\RoundTrip.o" || goto failed
fc.exe /b "%d%\Original.o" "%d%\RoundTrip.o" >nul || goto failed
"%tool%" --link-u64-o "%d%\Original.o" "%d%\Original.exe" || goto failed
"%d%\Original.exe" 7 2 >"%d%\Original.txt" || goto failed
fc.exe /b "Compare\22.txt" "%d%\Original.txt" >nul || goto failed
echo Original: 7 2 = 22
echo [2/2] Change the multiplier from 3 to 5 in assembly
"%tool%" --assemble-u64 "Compare\Edited.s" "%d%\Edited.o" || goto failed
"%tool%" --compile-u64-o "Compare\Mix5.lean" "%d%\Changed.o" || goto failed
fc.exe /b "%d%\Edited.o" "%d%\Changed.o" >nul || goto failed
"%tool%" --link-u64-o "%d%\Edited.o" "%d%\Edited.exe" || goto failed
"%d%\Edited.exe" 7 2 >"%d%\Edited.txt" || goto failed
fc.exe /b "Compare\32.txt" "%d%\Edited.txt" >nul || goto failed
echo Edited: 7 2 = 32
echo PASS - assembly edit matches the new Lean source.
echo Output in "%CD%\%d%"
set "rc=0"
goto done
:failed
echo FAIL - check the installation, output folder and test above.
:done
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%
