@echo off
setlocal DisableDelayedExpansion
set "result=2"
if "%~1"=="" goto usage
if not "%~2"=="" if /i not "%~2"=="--batch" goto usage
if not "%~3"=="" goto usage
set "SRC=%~f1"
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "RUN=Inspect-%RANDOM%-%RANDOM%"
"%CD%\LeanInspect.exe" --inspect "%SRC%" "%RUN%" || goto failed
echo.
echo "%CD%\%RUN%"
echo Read Program.disasm.txt for offsets, bytes, instructions and relocations.
echo Edit a copy of Program.s to reassemble. The input was not executed.
set "result=0"
goto done
:failed
echo Inspection failed. Use a trusted Lean-Builder AMD64 COFF module.
set "result=1"
:done
popd
goto finish
:usage
echo Drop one trusted Lean-Builder .o or .obj file on Inspect-Object.cmd.
:finish
if /i not "%~2"=="--batch" pause
exit /b %result%
