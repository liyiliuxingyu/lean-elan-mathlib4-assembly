@echo off
setlocal DisableDelayedExpansion
set "code=2"
if "%~1"=="" goto usage
if not "%~2"=="" if /i not "%~2"=="--batch" goto usage
if not "%~3"=="" goto usage
set "SRC=%~f1"
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
rem Two cmd instances started in the same tick can share a random seed.
set "RANDOM="
set "TRIES=0"
:choose
set /a TRIES+=1 >nul
if %TRIES% GTR 32 goto failed
set "RUN=Image-%RANDOM%-%RANDOM%.s"
if exist "%RUN%" goto choose
"%CD%\bin\lean-object.exe" --image "%SRC%" "%RUN%" >nul || goto failed
"%CD%\bin\lean-assemble.exe" --check "%RUN%" "%SRC%" || goto mismatch
echo Open %RUN% in this folder.
set "code=0"
goto done
:mismatch
echo Reassembly did not match. Do not use %RUN% for a build.
:failed
echo Use a supported x64 COFF or ELF object from this project.
set "code=1"
:done
popd
goto finish
:usage
echo Drop one trusted x64 .o or .obj file on Object-Image.cmd.
echo Try examples\Demo.o to see the fixed-layout source.
:finish
if /i not "%~2"=="--batch" pause
exit /b %code%
