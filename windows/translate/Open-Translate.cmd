@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0Lean-Builder" || exit /b 2
set "PATH=%SystemRoot%\System32"
if not exist "LeanFieldStudio.exe" goto bad
if not exist "examples\TranslatedSquare.lean" goto bad
if /i "%~1"=="--batch" goto check
start "" "%CD%\LeanFieldStudio.exe" "%CD%\examples\BinomialRows.lean"
set "rc=%errorlevel%"
goto done
:check
call "%~dp0Test-Translate.cmd" --batch
set "rc=%errorlevel%"
goto done
:bad
set "rc=1"
:done
popd
exit /b %rc%
