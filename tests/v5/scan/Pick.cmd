@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "errorlevel="
set "id=386682"
echo LeanAsm 170 / report review / zero-based ids 0 through 585803
echo 0 strict   1 propext   10 choice   386682 corrected
if /i not "%~1"=="--batch" set /p "id=Declaration number [386682]: "
setlocal EnableDelayedExpansion
Windows\lean-proof-scan.exe "!id!" <Review.bin
set "rc=!errorlevel!"
if /i not "%~1"=="--batch" pause
popd
exit /b !rc!
