@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
call Win7-Test.cmd --batch --modern
set "rc=%errorlevel%"
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%
