@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "errorlevel="
set "rc=1"
set "run=Compare-%RANDOM%-%RANDOM%"
mkdir "%run%" || goto done
set "TEMP=%CD%\%run%"
set "TMP=%TEMP%"
set "HOME=%TEMP%"
set "USERPROFILE=%TEMP%"
set "ELAN_HOME=%TEMP%\elan"
set "LEAN_SYSROOT="
set "LEAN_PATH="
set "LEAN_SRC_PATH="
echo Results in "%CD%\%run%"
ver >"%run%\Report.txt"
call :check "examples\ConditionDemo.lean" d3b2c03bc2e4bbca0fc6d0c3cb1450a615010a3974ce4fc835aa88ab94b88ea2 || goto done
echo [1/5] Compiling Lean through the object and .field64
LeanFieldBuild.exe "examples\ConditionDemo.lean" "%run%\Fields" >"%run%\Fields.log" 2>&1 || goto done
type "%run%\Fields.log"
fc.exe /b "%run%\Fields\Direct.obj" "%run%\Fields\Program.o" >nul || goto done
call :check "%run%\Fields\Program.o" 89a1ada1a29ac0d76a1c421f5af51c5b00a92cb970615e44a3b2ad51aa4e1842 || goto done
echo PASS - complete .field64 round trip including timestamp.>>"%run%\Report.txt"
echo [2/5] Compiling the same input through Intel assembly
LeanFieldBuild.exe --clang "examples\ConditionDemo.lean" "%run%\Clang" >"%run%\Clang.log" 2>&1 || goto done
type "%run%\Clang.log"
for %%f in (Program.lean Program.c Program.olean Program.o Program.disasm.txt Program.exe) do (
    fc.exe /b "%run%\Fields\%%f" "%run%\Clang\%%f" >nul || goto done
)
fc.exe /b "%run%\Fields\Program.s" "%run%\Clang\Program.s" >nul
if not "%errorlevel%"=="1" goto done
echo PASS - different assembly texts, identical objects, listings and executables.>>"%run%\Report.txt"
echo [3/5] Running the verified demo and checking all eight inputs
call :check "%run%\Fields\Program.exe" 90d88801a783e0aa7db79a81b1f7201206a503ececed2d83351f625af90ec859 || goto done
"%run%\Fields\Program.exe" >"%run%\Truth.txt" || goto done
fc.exe /b "%run%\Truth.txt" "examples\Truth.txt" >nul || goto done
type "%run%\Truth.txt"
"%run%\Clang\Program.exe" 8
if not "%errorlevel%"=="2" goto done
echo PASS - masks 150 and 40 and refusal of input 8.>>"%run%\Report.txt"
echo [4/5] Checking the independent inspector and refusing a bad proof
LeanFieldInspect.exe "%run%\Fields\Program.o" "%run%\Inspect" || goto done
for %%f in (Direct.obj Program.s Program.o Program.disasm.txt) do (
    fc.exe /b "%run%\Fields\%%f" "%run%\Inspect\%%f" >nul || goto done
)
LeanFieldBuild.exe --via-object-only "examples\Rejected.lean" "%run%\Rejected" >"%run%\Rejected.log" 2>&1
if not "%errorlevel%"=="1" goto done
findstr.exe /i /c:"type mismatch" "%run%\Rejected.log" >nul || goto done
if exist "%run%\Rejected\Program.o" goto done
if exist "%run%\Rejected\Program.exe" goto done
echo PASS - matching inspection and invalid proof refused.>>"%run%\Report.txt"
echo [5/5] Testing all three previews in the background
start "" /wait "%CD%\LeanFieldStudio.exe" --smoke "%run%\Studio"
if not "%errorlevel%"=="0" goto done
fc.exe /b "%run%\Studio\Direct.obj" "%run%\Studio\Program.o" >nul || goto done
if exist "%run%\Studio\Program.exe" goto done
echo PASS - studio previews and object-only proof build.>>"%run%\Report.txt"
type "%run%\Report.txt"
set "rc=0"
:done
if not "%rc%"=="0" echo FAIL - check the report and logs in "%run%".
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:check
VerifyAssembly.exe --batch --sum "%~1" >"%run%\Digest.txt" || exit /b 1
findstr.exe /l /x /c:"SHA-256 %~2" "%run%\Digest.txt" >nul || exit /b 1
exit /b 0
