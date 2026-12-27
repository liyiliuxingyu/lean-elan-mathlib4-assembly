@echo off
setlocal DisableDelayedExpansion
set "rc=1"
pushd "%~dp0" || exit /b 1
if not exist "LeanRebuild.exe" goto missing
if not "%~2"=="" goto usage
if "%~1"=="" goto all
if /i "%~1"=="--batch" goto all
if /i "%~1"=="--all" goto all
if /i "%~1"=="--check" goto check
if /i "%~1"=="--lean" goto lean
:usage
echo Build-Lean.cmd [--check or --lean or --all or --batch]
goto done
:missing
echo Extract the entire Lean-Rebuild directory before running this command.
goto done
:check
".\LeanRebuild.exe" --check
set "rc=%errorlevel%"
goto done
:lean
".\LeanRebuild.exe" --lean
set "rc=%errorlevel%"
goto done
:all
".\LeanRebuild.exe" --all
set "rc=%errorlevel%"
:done
if not "%rc%"=="0" echo Incomplete. Check the input files, free space and directory permissions.
popd
if "%~1"=="" pause
exit /b %rc%
