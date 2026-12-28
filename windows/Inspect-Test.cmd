@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "RUN=SelfTest-%RANDOM%-%RANDOM%"
set "rc=1"
ver
echo LeanInspect  /  Windows x64  /  offline test
"%CD%\LeanInspect.exe" --inspect "%CD%\Example.obj" "%RUN%" || goto failed
"%CD%\lean-assemble.exe" --check "%RUN%\Program.s" "Example.obj" || goto failed
"%SystemRoot%\System32\fc.exe" /b "Example.obj" "%RUN%\Direct.obj" >nul || goto failed
"%SystemRoot%\System32\fc.exe" /b "Example.obj" "%RUN%\Program.o" >nul || goto failed
"%SystemRoot%\System32\fc.exe" /b "Example.s" "%RUN%\Program.s" >nul || goto failed
"%SystemRoot%\System32\findstr.exe" /b /l /c:"00000000  000000dc  48 85 c9 " "%RUN%\Program.disasm.txt" >nul || goto failed
"%SystemRoot%\System32\findstr.exe" /b /l /c:"00000008  000000e4  IMAGE_REL_AMD64_REL32" "%RUN%\Program.disasm.txt" >nul || goto failed
"%SystemRoot%\System32\findstr.exe" /b /l /c:"00000012  000000ee  IMAGE_REL_AMD64_REL32" "%RUN%\Program.disasm.txt" >nul || goto failed
"%CD%\LeanInspect.exe" --inspect "Example.obj" "%RUN%" >nul 2>&1
if not errorlevel 1 goto failed
"%CD%\lean-object.exe" --listing "Example.s" "%RUN%\invalid.txt" >nul 2>&1
if not errorlevel 1 goto failed
if exist "%RUN%\invalid.txt" goto failed
echo PASS - instructions, relocations, exact COFF and source, rejected bad input and reuse.
echo Open "%RUN%\Program.disasm.txt" for the listing.
set "rc=0"
goto done
:failed
echo FAIL - inspect the preceding output. No input code was run.
:done
echo LeanInspect test exit code %rc%
if /i not "%~1"=="--batch" pause
popd
exit /b %rc%
