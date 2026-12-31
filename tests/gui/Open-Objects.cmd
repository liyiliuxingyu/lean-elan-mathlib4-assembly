@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0LeanAsm-GUI-Rebuild\Ready" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "errorlevel="
if /i "%~1"=="--smoke" goto test
start "" "%CD%\LeanFieldDesk.exe"
set "rc=%errorlevel%"
goto done
:test
start "" /wait "%CD%\LeanFieldDesk.exe" --smoke "Preview-%RANDOM%-%RANDOM%"
set "rc=%errorlevel%"
:done
popd
exit /b %rc%
