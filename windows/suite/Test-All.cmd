@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "rc=1"
set "R=Full-%RANDOM%-%RANDOM%"
mkdir "%R%" || goto failed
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
call :one "[1/8] Portable tests for Windows x64" "." "Win7-Test.cmd" || goto failed
call :one "[2/8] Lean 4.39, Mathlib and Lake" "Lean-4.39" "Offline-Test.cmd" || goto failed
call :one "[3/8] Studio and C compiler" "Lean-Builder" "Builder-Test.cmd" || goto failed
call :one "[4/8] Kernel replay" "Kernel-Replay" "Replay-Test.cmd" || goto failed
call :one "[5/8] Elan and local toolchain" "Elan-4.2.4" "Elan-Test.cmd" || goto failed
call :one "[6/8] Elan assembly rebuild" "Elan-Rebuild" "Build-Elan.cmd" || goto failed
call :one "[7/8] Lean assembly rebuild" "Lean-Rebuild" "Build-Lean.cmd" || goto failed
call :one "[8/8] Two routes to native code" "." "Compare-Routes.cmd" || goto failed
echo PASS - all fourteen checks on this computer.
echo PASS - all fourteen checks on this computer. >>"%log%"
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
