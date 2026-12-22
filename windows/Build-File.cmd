@echo off
setlocal DisableDelayedExpansion
if "%~1"=="" goto usage
if not "%~2"=="" goto usage
set "SRC=%~f1"
pushd "%~dp0" || exit /b 2
set "RUN=Build-%RANDOM%-%RANDOM%"
echo 1  Lean to C, assembly, COFF object and disassembly
echo 2  All of the above plus a native program (requires main)
"%SystemRoot%\System32\choice.exe" /c 12 /n /m "Build [1/2]? "
if errorlevel 3 goto failed
if errorlevel 2 goto link
if not errorlevel 1 goto failed
LeanAsmBuild.exe --object-only "%SRC%" "%RUN%" || goto failed
goto done
:link
LeanAsmBuild.exe "%SRC%" "%RUN%" || goto failed
:done
echo Files are in the %RUN% folder next to Build-File.cmd.
pause
popd
exit /b 0
:failed
echo Build failed. See the messages above.
pause
popd
exit /b 1
:usage
echo Drop a single trusted .lean file on Build-File.cmd.
pause
exit /b 2
