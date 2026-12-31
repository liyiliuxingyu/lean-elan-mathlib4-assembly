@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
call Win7-Test.cmd --full %*
set "rc=%errorlevel%"
popd
exit /b %rc%
