@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "rc=1"
set "log="
rem Separate cmd processes can produce the same pair of random numbers.
set "folder=Full-%RANDOM%-%RANDOM%"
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
set "LEANASM_COMPLETE=%CD%"
ver
ver >"%log%"
echo LeanAsm / Windows x64 / offline test
echo Report in "%CD%\%log%"
call :one "[1/20] Portable tests for Windows x64" "." "Win7-Test.cmd" || goto failed
call :one "[2/20] Lean 4.39, Mathlib and Lake" "Lean-4.39" "Offline-Test.cmd" || goto failed
call :one "[3/20] Studio and C compiler" "Lean-Builder" "Builder-Test.cmd" || goto failed
call :one "[4/20] Kernel replay" "Kernel-Replay" "Replay-Test.cmd" || goto failed
call :one "[5/20] Elan and local toolchain" "Elan-4.2.4" "Elan-Test.cmd" || goto failed
call :one "[6/20] Rebuild from three tools and compare proof and code" "." "Test-Bootstrap.cmd" || goto failed
call :one "[7/20] Real Lean module to C and two native targets" "Nat-Routes" "Rebuild.cmd" || goto failed
call :one "[8/20] Two routes to native code" "." "Compare-Routes.cmd" || goto failed
call :one "[9/20] Proof erasure with Mathlib" "Proof-Lab" "Test-Erasure.cmd" || goto failed
call :one "[10/20] Interval via Lean and generated C" "LeanAsm-Window" "Test-Window-Full.cmd" || goto failed
call :one "[11/20] Rebuild Mathlib.Data.UInt, C and both native targets" "LeanAsm-Mathlib-C" "Full.cmd .." || goto failed
call :one "[12/20] Rebuild Mathlib.Data.Bool.Basic and verify all sums" "LeanAsm-Add8" "Full.cmd .." || goto failed
call :one "[13/20] Regenerate four Lean modules and both targets" "LeanAsm-Pairs" "Full.cmd .." || goto failed
call :one "[14/20] Check the proof of sign variations and rebuild" "LeanAsm-Signs" "Full.cmd .." || goto failed
call :one "[15/20] Lean source and reference C - CastMode tags and decision tables" "LeanAsm-Cast" "Full.cmd .." || goto failed
call :one "[16/20] Lean source and reference C - Trailing-zero counters and guarded inputs" "LeanAsm-Ctz" "Full.cmd .." || goto failed
call :one "[17/20] Lean source and reference C - UnicodeLinter character set and UTF-8 scan" "LeanAsm-MathChars" "Full.cmd .." || goto failed
call :one "[18/20] Lean source and reference C - SignType order and JSX characters" "LeanAsm-Closed" "Full.cmd .." || goto failed
call :one "[19/20] Lean source and reference C - Long symbols and external calls" "LeanAsm-Extern" "Full.cmd .." || goto failed
call :one "[20/20] Recompile 96 Lean modules and link 212 exports" "LeanAsm-216" "Full.cmd .." || goto failed
echo PASS - all 42 checks on this computer.
echo PASS - all 42 checks on this computer. >>"%log%"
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
