@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0Global\LeanAsm-Global" || exit /b 2
if /i "%~1"=="--batch" goto test
start "" "%CD%\Index.html"
set "rc=%errorlevel%"
goto done
:test
call Win7-Full.cmd --batch
set "rc=%errorlevel%"
:done
popd
exit /b %rc%
