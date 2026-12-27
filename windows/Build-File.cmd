@echo off
setlocal DisableDelayedExpansion
if "%~1"=="" goto usage
if not "%~2"=="" goto usage
set "SRC=%~f1"
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "RUN=Build-%RANDOM%-%RANDOM%"
echo 1  Lean to C, assembly, COFF object and disassembly
echo 2  All of the above plus a native program (requires main)
echo 3  Lean to C, direct COFF, restored assembly and checked new COFF
echo 4  Option 3 plus a native program from the new COFF (requires main)
"%SystemRoot%\System32\choice.exe" /c 1234 /n /m "Build [1/2/3/4]? "
if errorlevel 5 goto failed
if errorlevel 4 goto via_link
if errorlevel 3 goto via_only
if errorlevel 2 goto link
if not errorlevel 1 goto failed
"%CD%\LeanAsmBuild.exe" --object-only "%SRC%" "%RUN%" || goto failed
goto done
:via_only
"%CD%\LeanAsmBuild.exe" --via-object-only "%SRC%" "%RUN%" || goto failed
goto done
:via_link
"%CD%\LeanAsmBuild.exe" --via-object "%SRC%" "%RUN%" || goto failed
goto done
:link
"%CD%\LeanAsmBuild.exe" "%SRC%" "%RUN%" || goto failed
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
