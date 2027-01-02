@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0Lean-Builder" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "errorlevel="
set "rc=1"
set "RANDOM="
set "run=Translate-%RANDOM%-%RANDOM%"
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
call :check "examples\TranslatedSquare.lean" @SOURCE@ || goto done
call :check "examples\Translated.expected" @OUTPUT@ || goto done
call :check "..\Checks\Dispatch.exe" @DISPATCH@ || goto done
call :check "..\Checks\Dispatch.txt" @DISPATCH_TEXT@ || goto done
call :check "lib\libLeanAsm.a" @LIBRARY@ || goto done
echo PASS - 33854 initializers, 9663 wrappers and 15011 global accessors in the pinned static library.>>"%run%\Report.txt"
echo [2/4] Compile Lean, verify the proof and rebuild the object from fields
LeanFieldBuild.exe "examples\TranslatedSquare.lean" "%run%\Fields" >"%run%\Fields.log" 2>&1 || goto done
type "%run%\Fields.log"
fc.exe /b "%run%\Fields\Direct.obj" "%run%\Fields\Program.o" >nul || goto done
call :check "%run%\Fields\Program.o" @OBJ@ || goto done
call :check "%run%\Fields\Program.c" @C@ || goto done
findstr.exe /l /c:"lp_mathlib_translate___redArg(" "%run%\Fields\Program.c" >nul || goto done
echo PASS - Lean source accepted and complete object reproduced.>>"%run%\Report.txt"
echo [3/4] Compare the Intel assembly route
LeanFieldBuild.exe --clang "examples\TranslatedSquare.lean" "%run%\Intel" >"%run%\Intel.log" 2>&1 || goto done
for %%I in (Program.lean Program.olean Program.c Direct.obj Program.o Program.disasm.txt Program.exe) do (
  fc.exe /b "%run%\Fields\%%I" "%run%\Intel\%%I" >nul || goto done
)
call :check "%run%\Fields\Program.exe" @EXE@ || goto done
echo PASS - both routes produce identical binaries.>>"%run%\Report.txt"
echo [4/4] Verify the translated square, range limit and closure calls
"%run%\Fields\Program.exe" >"%run%\Translated.txt" || goto done
fc.exe /b "%run%\Translated.txt" examples\Translated.expected >nul || goto done
type "%run%\Translated.txt"
"%run%\Intel\Program.exe" 0 -23171 >"%run%\Range.txt"
if not "%errorlevel%"=="2" goto done
for %%G in ("%run%\Range.txt") do if not %%~zG==0 goto done
"..\Checks\Dispatch.exe" >"%run%\Dispatch.txt" || goto done
fc.exe /b "%run%\Dispatch.txt" "..\Checks\Dispatch.txt" >nul || goto done
type "%run%\Dispatch.txt"
echo PASS - values, range limit and all closure calls.>>"%run%\Report.txt"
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
