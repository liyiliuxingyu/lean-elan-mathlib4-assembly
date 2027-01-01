@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0Lean-Builder" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "errorlevel="
set "rc=1"
set "RANDOM="
set "run=Binomial-%RANDOM%-%RANDOM%"
mkdir "%run%" || goto done
set "TEMP=%CD%\%run%"
set "TMP=%TEMP%"
set "HOME=%TEMP%"
set "USERPROFILE=%TEMP%"
set "ELAN_HOME=%TEMP%\elan"
set "LEAN_SYSROOT="
set "LEAN_PATH="
set "LEAN_SRC_PATH="
echo Output in "%CD%\%run%"
ver >"%run%\Report.txt"
echo [1/4] Check the sample and the combined assembly library
call :check "examples\BinomialRows.lean" @SOURCE@ || goto done
call :check "examples\Rows.expected" @OUTPUT@ || goto done
call :check "lib\libLeanAsm.a" @LIBRARY@ || goto done
echo PASS - 33854 replacement functions in the pinned static library.>>"%run%\Report.txt"
echo [2/4] Compile Lean, verify the proof and rebuild the object from fields
LeanFieldBuild.exe "examples\BinomialRows.lean" "%run%\Fields" >"%run%\Fields.log" 2>&1 || goto done
type "%run%\Fields.log"
fc.exe /b "%run%\Fields\Direct.obj" "%run%\Fields\Program.o" >nul || goto done
call :check "%run%\Fields\Program.o" @OBJ@ || goto done
echo PASS - Lean source accepted and complete object reproduced.>>"%run%\Report.txt"
echo [3/4] Compare the Intel assembly route
LeanFieldBuild.exe --clang "examples\BinomialRows.lean" "%run%\Intel" >"%run%\Intel.log" 2>&1 || goto done
for %%I in (Program.lean Program.olean Program.c Direct.obj Program.o Program.disasm.txt Program.exe) do (
  fc.exe /b "%run%\Fields\%%I" "%run%\Intel\%%I" >nul || goto done
)
call :check "%run%\Fields\Program.exe" @EXE@ || goto done
echo PASS - both routes produce identical binaries.>>"%run%\Report.txt"
echo [4/4] Run Pascal's triangle and check the range limit
"%run%\Fields\Program.exe" >"%run%\Rows.txt" || goto done
fc.exe /b "%run%\Rows.txt" examples\Rows.expected >nul || goto done
type "%run%\Rows.txt"
"%run%\Intel\Program.exe" 19 2>"%run%\Range.txt"
if not "%errorlevel%"=="2" goto done
echo PASS - rows and invalid argument status.>>"%run%\Report.txt"
type "%run%\Report.txt"
set "rc=0"
:done
if not "%rc%"=="0" echo FAIL - see "%run%" for the first unsuccessful step.
if /i not "%~1"=="--batch" pause
popd
exit /b %rc%
:check
VerifyAssembly.exe --batch --sum "%~1" >"%run%\Digest.txt" || exit /b 1
findstr.exe /l /x /c:"SHA-256 %~2" "%run%\Digest.txt" >nul || exit /b 1
exit /b 0
