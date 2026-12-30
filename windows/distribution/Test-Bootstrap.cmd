@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "PATH=%SystemRoot%\System32"
set "log=Boot-Test-%RANDOM%-%RANDOM%"
set "rc=1"
mkdir "%log%" || goto done
set "TEMP=%CD%\%log%"
set "TMP=%TEMP%"
set "kit=%CD%\LeanAsm-Bootstrap"
echo Building tools twice, then Lean, Lake and Elan. This can take several minutes.
echo Log in "%TEMP%\Rebuild.txt"
"%SystemRoot%\System32\cmd.exe" /d /c LeanAsm-Bootstrap\Build.cmd --batch >"%log%\Rebuild.txt" 2>&1
set "result=%errorlevel%"
type "%log%\Rebuild.txt"
if not "%result%"=="0" goto done
set "new="
for /f "usebackq tokens=1,2,3" %%A in ("%log%\Rebuild.txt") do if "%%A %%B"=="Results in" (
    if defined new goto done
    set "new=%%C"
)
if not defined new goto done
if not "%new:~0,5%"=="Boot-" goto done
if not exist "%kit%\%new%\MATCH.txt" goto done
echo Comparing two proofs and one changed computation on both targets.
call Proof-Code\Compare.cmd "%CD%" "%kit%\%new%" --batch >"%log%\Compare.txt" 2>&1
set "result=%errorlevel%"
type "%log%\Compare.txt"
if not "%result%"=="0" goto done
echo PASS - bootstrap plus six native comparisons on two targets.
set "rc=0"
:done
if not "%rc%"=="0" echo FAIL - see the output, free disk space and path length.
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%
