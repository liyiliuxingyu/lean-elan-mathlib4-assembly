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
call :one "[1/29] Assembly desktop, compiler and linker" "LeanAsm-Windows-x64" "Win7-Test.cmd" || goto failed
call :one "[2/29] Windows COFF tool" "LeanInspect-Windows-x64" "Win7-Test.cmd" || goto failed
call :one "[3/29] Linux ELF tool" "LeanELF-Windows-x64" "Win7-Test.cmd" || goto failed
call :one "[4/29] ZIP search, verify and extract" "LeanModule-Windows-x64" "Win7-Test.cmd" || goto failed
call :one "[5/29] 125 proof results" "LeanAsm-Examples" "Test-Examples.cmd" || goto failed
call :one "[6/29] Mathlib.Data.UInt on both targets" "." "Test-Mathlib.cmd" || goto failed
call :one "[7/29] UInt64 assembly edit and executable" "." "Test-UInt64.cmd" || goto failed
call :one "[8/29] UInt64 interval and 32 native executions" "LeanAsm-Window" "Test-Window.cmd" || goto failed
call :one "[9/29] Proof history and wrong input" "LeanAsm-Kernel" "Win7-Test.cmd" || goto failed
call :one "[10/29] Theorem index and saved diagnostics" "LeanAsm-Theorems" "Win7-Test.cmd" || goto failed
call :one "[11/29] Two generations of 38 assembly programs" "LeanAsm-Assembly-Build" "Win7-Test.cmd" || goto failed
call :one "[12/29] Lean-generated C to native UInt64" "LeanAsm-From-C" "Win7-Test.cmd" || goto failed
call :one "[13/29] Mathlib byte table from six exports" "LeanAsm-Mathlib-C" "Win7-Test.cmd" || goto failed
call :one "[14/29] Mathlib 8-bit adder, all inputs" "LeanAsm-Add8" "Win7-Test.cmd" || goto failed
call :one "[15/29] Four scalar functions from paired modules" "LeanAsm-Pairs" "Win7-Test.cmd" || goto failed
call :one "[16/29] Link sign predicates and compare 6561 answers" "LeanAsm-Signs" "Win7-Test.cmd" || goto failed
call :one "[17/29] CastMode tags and decision tables" "LeanAsm-Cast" "Win7-Test.cmd" || goto failed
call :one "[18/29] Trailing-zero counters and guarded inputs" "LeanAsm-Ctz" "Win7-Test.cmd" || goto failed
call :one "[19/29] UnicodeLinter character set and UTF-8 scan" "LeanAsm-MathChars" "Win7-Test.cmd" || goto failed
call :one "[20/29] COFF and ELF function byte ranges" "LeanAsm-Span" "Win7-Test.cmd" || goto failed
call :one "[21/29] SignType order and JSX characters" "LeanAsm-Closed" "Win7-Test.cmd" || goto failed
call :one "[22/29] Long symbols and external calls" "LeanAsm-Extern" "Win7-Test.cmd" || goto failed
call :one "[23/29] Link 212 functions and test 16324 inputs" "LeanAsm-216" "Win7-Test.cmd" || goto failed
call :one "[24/29] Strict proof check and explicit propext dependency" "LeanAsm-Propext" "Win7-Test.cmd" || goto failed
call :one "[25/29] Reachable axioms and shortest paths" "LeanAsm-Axioms" "Win7-Test.cmd" || goto failed
call :one "[26/29] Direct references from compiled modules" "LeanAsm-Edges" "Win7-Test.cmd" || goto failed
call :one "[27/29] Rebuild the static Linux tools on Windows" "LeanAsm-ELF-Build" "Win7-Test.cmd" || goto failed
call :one "[28/29] Rebuild COFF and ELF indexed libraries" "LeanAsm-Fixed" "Win7-Test.cmd" || goto failed
call :one "[29/29] Recover both Bool.xor3 modules and run eight inputs" "." "Bool-Test.cmd" || goto failed
echo PASS - 29 portable checks on this computer.
echo PASS - 29 portable checks on this computer. >>"%log%"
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
