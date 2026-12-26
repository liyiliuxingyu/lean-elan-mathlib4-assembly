@echo off
setlocal DisableDelayedExpansion
set "code=2"
if "%~1"=="" goto usage
if not "%~2"=="" if /i not "%~2"=="--batch" goto usage
if not "%~3"=="" goto usage
set "SRC=%~f1"
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "RUN=Library-%RANDOM%-%RANDOM%"
"%CD%\bin\lean-pack.exe" "%SRC%" "%RUN%" || goto failed
echo New library in %RUN%\libLeanAsm.a
set "code=0"
goto done
:failed
echo Use a trusted extracted Windows PortableRecovery folder.
set "code=1"
:done
popd
goto finish
:usage
echo Drop the folder containing ASSEMBLY.json, NATIVE.json, MODULES.tsv and src here.
echo Try the examples\Library folder for a small offline build.
:finish
if /i not "%~2"=="--batch" pause
exit /b %code%
