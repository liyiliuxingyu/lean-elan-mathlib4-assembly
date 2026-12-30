@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
set "batch="
if /i "%~2"=="--batch" set "batch=1"
if "%~1"=="" (
  echo Usage: Full.cmd "extracted folder containing Lean-4.39" [--batch]
  if not defined batch pause
  exit /b 2
)
set "full=%~f1"
pushd "%~dp0" || exit /b 1
set "base=%CD%"
set "bin=%base%\Windows"
set "sdk=%full%\Lean-4.39"
set "PATH=%SystemRoot%\System32"
set "LEAN_NUM_THREADS=1"
set "LEAN_SYSROOT=%sdk%"
set "LEAN_SRC_PATH="
if not exist "%sdk%\bin\lean.exe" goto failed
set "job=%CD%\Full-%RANDOM%-%RANDOM%"
mkdir "%job%" 2>nul || goto failed
set "HOME=%job%"
set "TEMP=%job%"
set "TMP=%job%"
set "TMPDIR=%job%"
set "ELAN_HOME=%job%\unused"
set "LEAN_PATH=%sdk%\lib\lean;%job%"
echo Output in "%job%"
"%sdk%\bin\lean.exe" --githash >"%job%\Version.txt" || goto failed
for %%F in ("%job%\Version.txt") do if %%~zF NEQ 41 goto failed
findstr.exe /b /l d633083e56e123dccdbeb6ca4e392fa47ad54e5a "%job%\Version.txt" >nul || goto failed
echo [1/2] Rebuilding 96 Lean modules using the pinned SDK
pushd "%job%" || goto failed
mkdir widget\js || goto bad
copy /b "%base%\Lean\widget\js\makeEditLink.js" widget\js\ >nul || goto bad
set "count=0"
for /f "usebackq tokens=1-3" %%A in ("%base%\Modules.txt") do (
  call :module %%A %%B %%C || goto bad
)
if not "%count%"=="96" goto bad
echo PASS - all 96 C modules match the original bytes.>>Report.txt
popd
echo [2/2] From the freshly generated C to the final executable
call Win7-Test.cmd --batch "%job%" || goto failed
echo PASS - fresh C to assembly to executable.>>"%job%\Report.txt"
type "%job%\Report.txt"
popd
if not defined batch pause
exit /b 0
:module
echo %~1  %~2
for %%P in ("%~2.lean") do if not exist "%%~dpP." mkdir "%%~dpP." || exit /b 1
copy /b "%base%\Lean\%~2.lean" "%~2.lean" >nul || exit /b 1
set "opt="
if not "%~3"=="-" set opt="--setup=%base%\Setup\%~1.json"
"%sdk%\bin\lean.exe" -j1 --root=. %opt% -o "%~2.olean" -i "%~2.ilean" -c "%~2.c" "%~2.lean" >"%~1.log" 2>&1 || exit /b 1
fc.exe /b "%~2.c" "%base%\C\%~2.c" >nul || exit /b 1
set /a count+=1 >nul
exit /b 0
:bad
popd
:failed
echo FAIL - keep the generated files and check the last module log.
if defined job echo Current files in "%job%"
popd
if not defined batch pause
exit /b 1
