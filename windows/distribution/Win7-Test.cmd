@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "rc=1"
set "log="
rem Separate cmd processes can produce the same pair of random numbers.
set "folder=Check-%RANDOM%-%RANDOM%"
set "R=%folder%"
set /a tries=0 >nul
:reserve
mkdir "%R%" 2>nul && goto reserved
if not exist "%R%" goto failed
if %tries% GEQ 32 goto failed
set /a tries+=1 >nul
set "R=%folder%-%tries%"
goto reserve
:reserved
set "TEMP=%CD%\%R%"
set "TMP=%TEMP%"
set "LEAN_PATH="
set "LEAN_SYSROOT="
set "LEAN_SRC_PATH="
set "HOME=%TEMP%"
set "USERPROFILE=%TEMP%"
set "ELAN_HOME=%TEMP%\elan"
set "log=%R%\Report.txt"
ver
ver >"%log%"
echo LeanAsm / Windows x64 / offline test
echo Report in "%CD%\%log%"
call :one "[1/16] Assembly desktop, compiler and linker" "LeanAsm-Windows-x64" "Win7-Test.cmd" || goto failed
call :one "[2/16] Windows COFF tool" "LeanInspect-Windows-x64" "Win7-Test.cmd" || goto failed
call :one "[3/16] Linux ELF tool" "LeanELF-Windows-x64" "Win7-Test.cmd" || goto failed
call :one "[4/16] ZIP search, verify and extract" "LeanModule-Windows-x64" "Win7-Test.cmd" || goto failed
call :one "[5/16] 125 proof results" "LeanAsm-Examples" "Test-Examples.cmd" || goto failed
call :one "[6/16] Mathlib.Data.UInt on both targets" "." "Test-Mathlib.cmd" || goto failed
call :one "[7/16] UInt64 assembly edit and executable" "." "Test-UInt64.cmd" || goto failed
call :one "[8/16] UInt64 interval and 32 native executions" "LeanAsm-Window" "Test-Window.cmd" || goto failed
call :one "[9/16] Proof history and wrong input" "LeanAsm-Kernel" "Win7-Test.cmd" || goto failed
call :one "[10/16] Theorem index and saved diagnostics" "LeanAsm-Theorems" "Win7-Test.cmd" || goto failed
call :one "[11/16] Two generations of 38 assembly programs" "LeanAsm-Assembly-Build" "Win7-Test.cmd" || goto failed
call :one "[12/16] Lean-generated C to native UInt64" "LeanAsm-From-C" "Win7-Test.cmd" || goto failed
call :one "[13/16] Mathlib byte table from six exports" "LeanAsm-Mathlib-C" "Win7-Test.cmd" || goto failed
call :one "[14/16] Mathlib 8-bit adder, all inputs" "LeanAsm-Add8" "Win7-Test.cmd" || goto failed
call :one "[15/16] Four scalar functions from paired modules" "LeanAsm-Pairs" "Win7-Test.cmd" || goto failed
call :one "[16/16] Link sign predicates and compare 6561 answers" "LeanAsm-Signs" "Win7-Test.cmd" || goto failed
echo PASS - sixteen portable checks on this computer.
echo PASS - sixteen portable checks on this computer. >>"%log%"
set "rc=0"
goto done
:failed
echo FAIL - see the last test above. Keep the complete folder on a writable disk.
if defined log echo FAIL >>"%log%"
:done
if defined log echo Report in "%CD%\%log%"
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:one
echo %~1
echo %~1 >>"%log%"
pushd "%~2" || exit /b 2
"%SystemRoot%\System32\cmd.exe" /d /c %~3 --batch >>"%TEMP%\Report.txt" 2>&1
set "status=%errorlevel%"
popd
if not "%status%"=="0" exit /b 1
echo PASS
exit /b 0
