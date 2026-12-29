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
set "folder=Objects-%RANDOM%-%RANDOM%"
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
set "sample=Mathlib.Data.UInt"
set "a=LeanAsm-Windows-x64\bin\lean-assemble.exe"
set "o=LeanAsm-Windows-x64\bin\lean-object.exe"
set "elf=LeanELF-Windows-x64\lean-elf.exe"
echo [1/2] Windows AMD64 / COFF
set "p=%sample%\Windows"
set "q=%d%\Windows"
mkdir "%q%" || goto failed
"%a%" "%p%\Code.s" "%q%\FromSource.o" || goto failed
"%o%" "%p%\Module.o" "%q%\Recovered.s" || goto failed
"%o%" --listing "%p%\Module.o" "%q%\Listing.txt" || goto failed
"%a%" "%q%\Recovered.s" "%q%\Rebuilt.o" || goto failed
call :compare || goto failed
echo [2/2] Linux x86-64 / ELF
set "p=%sample%\Linux"
set "q=%d%\Linux"
mkdir "%q%" || goto failed
"%elf%" "%p%\Code.s" "%q%\FromSource.o" || goto failed
"%elf%" --recover "%p%\Module.o" "%q%\Recovered.s" || goto failed
"%elf%" --listing "%p%\Module.o" "%q%\Listing.txt" || goto failed
"%elf%" "%q%\Recovered.s" "%q%\Rebuilt.o" || goto failed
call :compare || goto failed
echo PASS - both Mathlib objects, assembly files and listings match byte for byte.
echo Output in "%CD%\%d%"
set "rc=0"
goto done
:failed
echo FAIL - check the installation, output folder and test above.
:done
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:compare
fc.exe /b "%q%\FromSource.o" "%p%\Module.o" >nul || exit /b 1
fc.exe /b "%q%\Rebuilt.o" "%p%\Module.o" >nul || exit /b 1
fc.exe /b "%q%\Recovered.s" "%p%\Code.s" >nul || exit /b 1
fc.exe /b "%q%\Listing.txt" "%p%\Listing.txt" >nul || exit /b 1
exit /b 0
