@echo off
setlocal DisableDelayedExpansion
set "code=2"
if "%~1"=="" goto usage
if not "%~2"=="" if /i not "%~2"=="--batch" goto usage
if not "%~3"=="" goto usage
set "SRC=%~f1"
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "RANDOM="
set "TRIES=0"
:choose
set /a TRIES+=1 >nul
if %TRIES% GTR 32 goto failed
set "RUN=Library-%RANDOM%-%RANDOM%"
if exist "%RUN%" goto choose
if exist "%SRC%\ELAN.tsv" goto elan
if exist "%SRC%\TARGET.txt" goto images
if exist "%SRC%\MEMBERS.tsv" goto archive
"%CD%\bin\lean-pack.exe" "%SRC%" "%RUN%" || goto failed
echo New library in %RUN%\libLeanAsm.a
goto ok
:elan
"%CD%\bin\lean-pack.exe" --elan "%SRC%" "%RUN%" || goto failed
echo Verified Elan link inputs in %RUN%
echo Keep the accompanying licenses. The example is for library tests only.
goto ok
:images
"%CD%\bin\lean-pack.exe" --images "%SRC%" "%RUN%" || goto failed
echo Runtime libraries and entry objects in %RUN%
goto ok
:archive
"%CD%\bin\lean-pack.exe" --archive "%SRC%" "%RUN%" || goto failed
echo New library in %RUN%\libImages.a
:ok
set "code=0"
goto done
:failed
echo Use a trusted PortableRecovery, Runtime-Images, Elan or image members folder.
set "code=1"
:done
popd
goto finish
:usage
echo Drop an extracted PortableRecovery, Runtime-Images, Elan or image members folder here.
echo Try the examples\Library folder for a small offline build.
:finish
if /i not "%~2"=="--batch" pause
exit /b %code%
