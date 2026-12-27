@echo off
setlocal DisableDelayedExpansion
set "rc=1"
pushd "%~dp0" || exit /b 1
if not exist "ElanRebuild.exe" goto missing
if not "%~2"=="" goto usage
if "%~1"=="" goto build
if /i "%~1"=="--batch" goto build
if /i "%~1"=="--all" goto build
if /i "%~1"=="--check" goto check
:usage
echo Build-Elan.cmd [--check or --all or --batch]
goto done
:missing
echo Extract the entire Elan-Rebuild directory before running this command.
goto done
:check
".\ElanRebuild.exe" --check
set "rc=%errorlevel%"
goto done
:build
".\ElanRebuild.exe" --all
set "rc=%errorlevel%"
:done
if not "%rc%"=="0" echo Incomplete. Check files, space, memory and permissions.
popd
if "%~1"=="" pause
exit /b %rc%
