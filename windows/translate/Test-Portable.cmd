@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0Translate\LeanAsm-Translate" || exit /b 2
set "errorlevel="
if /i "%~1"=="--batch" goto test
call Win7-Test.cmd
goto done
:test
call Win7-Test.cmd --batch
:done
set "rc=%errorlevel%"
popd
exit /b %rc%
