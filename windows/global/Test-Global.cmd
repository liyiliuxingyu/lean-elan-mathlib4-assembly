@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0Lean-Builder" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "errorlevel="
set "rc=1"
set "RANDOM="
set "run=Globals-%RANDOM%-%RANDOM%"
mkdir "%run%" || goto done
set "builder=%CD%"
set "kit=..\Global\LeanAsm-Global"
set "TEMP=%CD%\%run%"
set "TMP=%TEMP%"
set "HOME=%TEMP%"
set "USERPROFILE=%TEMP%"
set "LEAN_NUM_THREADS=2"
set "LIB="
set "LIBRARY_PATH="
set "INCLUDE="
ver >"%run%\Report.txt"
echo Output in "%CD%\%run%"
echo [1/5] Check the library, assembly and expected results
call :check "lib\libLeanAsm.a" @LIBRARY@ || goto done
call :check "lean-fieldview.exe" @VIEWER@ || goto done
call :check "%kit%\Windows\lean-c-global.exe" @CC@ || goto done
call :check "%kit%\C\C028.bin" @SAMPLE@ || goto done
call :check "..\Checks\Live.s" @DRIVER@ || goto done
call :check "..\Checks\Globals.inc" @TABLE@ || goto done
call :check "..\Checks\Live.txt" @TRACE@ || goto done
echo PASS - library and driver verified.>>"%run%\Report.txt"
echo [2/5] Compile Mathlib function 14384 and rebuild both object formats from fields
set "cc=%kit%\Windows\lean-c-global.exe"
"%cc%" --pick 48 "%kit%\C\C028.bin" "%run%\Input.c" || goto done
for %%T in (coff elf) do (
  "%cc%" --%%T "%run%\Input.c" "%run%\%%T.o" || goto done
  "%cc%" --recover "%run%\%%T.o" "%run%\%%T.s" || goto done
  "%cc%" --assemble "%run%\%%T.s" "%run%\%%T-again.o" || goto done
  fc.exe /b "%run%\%%T.o" "%run%\%%T-again.o" >nul || goto done
  lean-fieldview.exe dump "%run%\%%T.o" "%run%\%%T.field64" || goto done
  lean-fieldview.exe build "%run%\%%T.field64" "%run%\%%T-fields.o" || goto done
  fc.exe /b "%run%\%%T.o" "%run%\%%T-fields.o" >nul || goto done
  lean-fieldview.exe list "%run%\%%T.o" "%run%\%%T.txt" || goto done
)
call :check "%run%\coff.field64" @COFF@ || goto done
call :check "%run%\elf.field64" @ELF@ || goto done
type "%run%\coff.txt"
echo PASS - C, COFF, ELF, assembly and field round trips.>>"%run%\Report.txt"
echo [3/5] Assemble the test driver for all 15011 functions
copy /b "..\Checks\Globals.inc" "%run%\Globals.inc" >nul || goto done
copy /b "..\Checks\Live.s" "%run%\Program.s" >nul || goto done
set "PATH=%builder%\llvm\bin;%SystemRoot%\System32"
pushd "%run%" || goto done
"%builder%\llvm\bin\clang.exe" @ASFLAGS@ >Assemble.txt 2>&1 || goto failed
popd
call :check "%run%\Program.o" @OBJECT@ || goto done
echo PASS - assembled all function references.>>"%run%\Report.txt"
echo [4/5] Link the driver and the full Lean runtime
pushd "%run%" || goto done
"%builder%\llvm\bin\clang++.exe" @LINKFLAGS@ -Wl,-Map,Program.map -Wl,--threads=3 >Link.txt 2>&1 || goto failed
popd
call :check "%run%\Program.exe" @PROGRAM@ || goto done
echo PASS - linked program verified.>>"%run%\Report.txt"
echo [5/5] Call each library function twice and compare the complete state record
"%run%\Program.exe" >"%run%\Execution.txt" 2>"%run%\Errors.txt" || goto done
for %%F in ("%run%\Errors.txt") do if not %%~zF==0 goto done
fc.exe /b "%run%\Execution.txt" "..\Checks\Live.txt" >nul || goto done
echo PASS - 30022 calls, 4830 cold, 2837 warm, 7265 static addresses, 79 loads.>>"%run%\Report.txt"
type "%run%\Report.txt"
set "rc=0"
goto done
:failed
popd
:done
if not "%rc%"=="0" echo FAIL - inspect "%run%" for details.
if /i not "%~1"=="--batch" pause
popd
exit /b %rc%

:check
VerifyAssembly.exe --batch --sum "%~1" >"%run%\Digest.txt" || exit /b 1
findstr.exe /l /x /c:"SHA-256 %~2" "%run%\Digest.txt" >nul || exit /b 1
exit /b 0
