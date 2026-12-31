@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
if /i "%~1"=="--smoke" goto test
if not exist "examples\ConditionDemo.lean" goto bad
if not exist "LeanFieldStudio.exe" goto bad
start "" "%CD%\LeanFieldStudio.exe" "%CD%\examples\ConditionDemo.lean"
set "rc=%errorlevel%"
goto done
:test
start "" /wait "%CD%\LeanFieldStudio.exe" --smoke "Preview-%RANDOM%-%RANDOM%"
set "rc=%errorlevel%"
goto done
:bad
echo Missing studio or example. Check the extracted directory.
set "rc=1"
:done
popd
exit /b %rc%
