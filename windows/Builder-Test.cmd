@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "LEAN_SYSROOT="
set "LEAN_PATH="
set "LEAN_SRC_PATH="
set "RUN=Builder-Test-%RANDOM%-%RANDOM%"
if exist "%RUN%" goto failed
mkdir "%RUN%" || goto failed
set "TEMP=%CD%\%RUN%"
set "TMP=%TEMP%"
LeanAsmBuild.exe --object-only examples\Identity.lean "%RUN%\Theory" || goto failed
lean-v5-check.exe "%RUN%\Theory\Program.olean" check_id || goto failed
lean-v5-check.exe "%RUN%\Theory\Program.olean" --all || goto failed
LeanAsmBuild.exe examples\Solver.lean "%RUN%\Solver" || goto failed
"%RUN%\Solver\Program.exe" >"%RUN%\Solver.txt" || goto failed
fc.exe /b "examples\Solver.expected" "%RUN%\Solver.txt" >nul || goto failed
echo PASS - native incremental SAT solver
LeanAsmBuild.exe examples\Probe.lean "%RUN%\Test" || goto failed
LeanAsmBuild.exe --compare "%RUN%\Test\Direct.obj" "%RUN%\Test\Program.o" || goto failed
LeanAsmBuild.exe --disassemble "%RUN%\Test\Program.o" "%RUN%\Inspect" || goto failed
fc.exe /b "%RUN%\Test\Program.disasm.txt" "%RUN%\Inspect\Program.disasm.txt" >nul || goto failed
LeanAsmBuild.exe --recover "%RUN%\Test\Program.o" "%RUN%\Recovered" || goto failed
LeanAsmBuild.exe --compare "%RUN%\Test\Program.o" "%RUN%\Recovered\Program.o" || goto failed
fc.exe /b "%RUN%\Test\Program.disasm.txt" "%RUN%\Recovered\Program.disasm.txt" >nul || goto failed
echo PASS - recovered symbolic assembly and reassembled the object
LeanAsmBuild.exe --via-object examples\Probe.lean "%RUN%\Via" || goto failed
LeanAsmBuild.exe --compare "%RUN%\Test\Program.o" "%RUN%\Via\Program.o" || goto failed
fc.exe /b "%RUN%\Test\Program.exe" "%RUN%\Via\Program.exe" >nul || goto failed
LeanAsmBuild.exe --roundtrip "%RUN%\Via\Direct.obj" "%RUN%\Only" || goto failed
fc.exe /b "%RUN%\Only\Program.s" "%RUN%\Via\Program.s" >nul || goto failed
fc.exe /b "%RUN%\Only\Program.o" "%RUN%\Via\Program.o" >nul || goto failed
echo PASS - COFF through handwritten assembly to the same EXE
LeanAsmBuild.exe --from-c-via-object-only "%RUN%\Via\Program.c" "%RUN%\FromC" || goto failed
fc.exe /b "%RUN%\FromC\Program.s" "%RUN%\Via\Program.s" >nul || goto failed
LeanAsmBuild.exe --assemble-native "%RUN%\FromC\Program.s" "%RUN%\FromAsm" || goto failed
fc.exe /b "%RUN%\FromAsm\Program.o" "%RUN%\Via\Program.o" >nul || goto failed
fc.exe /b "%RUN%\FromAsm\Program.exe" "%RUN%\Via\Program.exe" >nul || goto failed
echo PASS - generated C and restored assembly to the same EXE
start "" /wait "%CD%\LeanAsmStudio.exe" --smoke "%RUN%\Studio"
if errorlevel 1 goto failed
LeanAsmBuild.exe --compare "%RUN%\Studio\Program.o" "%RUN%\Theory\Program.o" || goto failed
if exist "%RUN%\Studio\Program.exe" goto failed
echo PASS - Windows studio built Identity and previewed C, assembly and disassembly
LeanAsmBuild.exe --object-only examples\Rejected.lean "%RUN%\Reject" >"%RUN%\Rejected.txt" 2>&1
if not "%errorlevel%"=="1" goto failed
findstr.exe /c:"Type mismatch" "%RUN%\Rejected.txt" >nul || goto failed
"%RUN%\Test\Program.exe" 0 48 65 97 255 18446744073709551615 >"%RUN%\Native.txt" || goto failed
"..\Lean-4.39\bin\lean.exe" -j2 --run examples\Probe.lean 0 48 65 97 255 18446744073709551615 >"%RUN%\Lean.txt" || goto failed
fc.exe /b "%RUN%\Native.txt" "%RUN%\Lean.txt" >nul || goto failed
type "%RUN%\Native.txt"
echo PASS - handwritten proof check, assembly, direct COFF, disassembly and native run. Files in %RUN%.
set "code=0"
goto finish
:failed
echo FAIL - check both extracted folders, free memory, disk space and path lengths.
set "code=1"
:finish
if /i not "%~1"=="--batch" pause
popd
exit /b %code%
