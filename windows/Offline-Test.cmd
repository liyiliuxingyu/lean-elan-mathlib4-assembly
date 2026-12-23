@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%CD%\bin;%SystemRoot%\System32"
set "LEAN_SYSROOT="
set "LEAN_PATH="
set "LEAN_SRC_PATH="
set "LEAN_NUM_THREADS=2"
set "report=Test-%RANDOM%-%RANDOM%"
if exist "%report%" goto failed
mkdir "%report%" || goto failed
bin\lean.exe --version || goto failed
bin\lake.exe --version || goto failed
bin\lean.exe -j1 --run examples\Solver.lean >"%report%\Solver.txt" || goto failed
fc.exe /b "examples\Solver.expected" "%report%\Solver.txt" >nul || goto failed
echo PASS - incremental SAT solver
bin\lean.exe -j2 -c "%report%\Identity.c" -o "%report%\Identity.olean" examples\Identity.lean || goto failed
bin\lean.exe -j2 examples\Rejected.lean >"%report%\Rejected.txt" 2>&1
if "%errorlevel%" NEQ "1" goto failed
findstr.exe /c:"Type mismatch" "%report%\Rejected.txt" >nul || goto failed
echo PASS - rejected an invalid proof
bin\leanexport.exe Init -- Nat.add_comm >"%report%\Nat.jsonl" || goto failed
bin\leanchecker.exe --from-export "%report%\Nat.jsonl" || goto failed
bin\Everything.exe 0 48 65 97 255 18446744073709551615 >"%report%\Native.txt" || goto failed
bin\lean.exe -j2 --run examples\Probe.lean 0 48 65 97 255 18446744073709551615 >"%report%\Lean.txt" || goto failed
fc.exe /b "%report%\Native.txt" "%report%\Lean.txt" >nul || goto failed
type "%report%\Lean.txt"
echo PASS - Lean, Mathlib, Lake and proof replay. Results in %report%.
set "code=0"
goto finish
:failed
echo FAIL - use a short writable directory on modern Windows x64 and extract all files.
set "code=1"
:finish
if /i not "%~1"=="--batch" pause
popd
exit /b %code%
