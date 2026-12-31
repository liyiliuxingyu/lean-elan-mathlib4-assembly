@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
if "%~2"=="" goto usage
if not "%~4"=="" goto usage
set "resume="
if not "%~3"=="" (
    if /i not "%~3"=="--resume" goto usage
    set "resume=--resume"
)
if not defined LEANASM_PYTHON set "LEANASM_PYTHON=python"
"%LEANASM_PYTHON%" -E -s -B "%~dp0..\tools\table_restore.py" "%~f1" "%~f2" --jobs 2 %resume%
exit /b %errorlevel%
:usage
echo Usage: Restore-Tables.cmd PACKAGE OUTPUT [--resume]
echo Requires Python 3.10 or later. Use a new writable output folder.
exit /b 2
