@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
set "PATH=%SystemRoot%\System32"
set "target=%~f1"
if not defined target set "target=%~dp0"
set "rc=1"
pushd "%~dp0" || exit /b 2
set "base=LeanAsm-Windows-Complete-x64"
set "out=%target%\Joined-%RANDOM%-%RANDOM%"
if not exist "%target%\." goto failed
if not exist VerifyAssembly.exe goto failed
for %%N in (1 2 3) do (
    if not exist "%base%.part%%N" goto failed
)
mkdir "%out%" 2>nul || goto failed
echo Joining the three parts in "%out%".
copy /b "%base%.part1"+"%base%.part2"+"%base%.part3" "%out%\%base%.zip" >nul || goto failed
for %%F in ("%out%\%base%.zip") do if not "%%~zF"=="4898552996" goto failed
VerifyAssembly.exe --batch "%out%\%base%.zip" >"%out%\Verify.txt"
set "status=%errorlevel%"
type "%out%\Verify.txt"
if not "%status%"=="0" goto failed
findstr.exe /l /x /c:"SHA-256 1bf3449f51ef83a83e1b3cc3a8adfe8c20defb6f0863853c39b52dd0b18b6a1a" "%out%\Verify.txt" >nul || goto failed
echo PASS - use "%out%\%base%.zip"
set "rc=0"
goto done
:failed
echo FAIL - check all three parts, the verifier and a writable destination that supports a 5 GB file.
echo Usage: Join.cmd "existing destination folder" [--batch]
echo Do not use an incomplete ZIP.
:done
popd
if /i not "%~2"=="--batch" pause
exit /b %rc%
