@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
set "batch="
if /i "%~2"=="--batch" set "batch=1"
if "%~1"=="" (
  echo Usage: Full.cmd "path to extracted Full-123\LeanAsm" [--batch]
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
set "LEAN_PATH=%sdk%\lib\lean"
set "LEAN_SRC_PATH="
if not exist "%bin%\lean-object.exe" goto failed
if not exist "%sdk%\bin\lean.exe" goto failed
set "job=%CD%\Full-%RANDOM%-%RANDOM%"
mkdir "%job%" 2>nul || goto failed
set "HOME=%job%"
set "TEMP=%job%"
set "TMP=%job%"
set "TMPDIR=%job%"
set "ELAN_HOME=%job%\unused"
echo Output in "%job%"
"%sdk%\bin\lean.exe" --githash >"%job%\Version.txt" || goto failed
for %%F in ("%job%\Version.txt") do if %%~zF NEQ 41 goto failed
findstr.exe /b /l d633083e56e123dccdbeb6ca4e392fa47ad54e5a "%job%\Version.txt" >nul || goto failed
echo [1/3] Rebuilding SignType and List.signVariations in a separate directory
call :official Mathlib\Basic\Sign\Defs Defs || goto failed
call :official Mathlib\Data\List\SignVariations SignVariations || goto failed
echo [2/3] Checking the proof and running the Mathlib reference
copy /b Oracle.lean "%job%\Oracle.lean" >nul || goto failed
pushd "%job%" || goto failed
"%sdk%\bin\lean.exe" -j1 --run Oracle.lean >Original.txt || goto badtarget
popd
fc.exe /b "%job%\Original.txt" Expected.txt >nul || goto failed
echo [3/3] Compiling, linking and checking the fresh exports
call :scalar Different lp_mathlib_List_signVariations___redArg___lam__0 Mathlib\Data\List\SignVariations.c Mathlib\Basic\Sign\Defs.c || goto failed
call :scalar Nonzero lp_mathlib_List_signVariations___redArg___lam__1 Mathlib\Data\List\SignVariations.c Mathlib\Basic\Sign\Defs.c || goto failed
Windows\lean-assemble.exe "Sources\Link\entry.s" "%job%\entry.o" || goto failed
Windows\lean-link-scalar.exe --entry win_start "%job%\SignChanges.exe" "%job%\entry.o" --group Different "%job%\Different.o" --end --group Nonzero "%job%\Nonzero.o" --end || goto failed
fc.exe /b "%job%\SignChanges.exe" Windows\SignChanges.exe >nul || goto failed
"%job%\SignChanges.exe" --all >"%job%\Actual.txt" || goto failed
fc.exe /b "%job%\Actual.txt" "%job%\Original.txt" >nul || goto failed
echo PASS - proof, two regenerated C files, three assembly objects and 6561 answers.>>"%job%\Report.txt"
type "%job%\Report.txt"
popd
if not defined batch pause
exit /b 0

:official
set "key=%~1"
set "leanName=%key:\=/%"
set "flags="
if not "%~2"=="" (
  copy /b "%~2.json" "%job%\%~2.json" >nul || exit /b 1
  set "flags=--setup=%~2.json"
)
for %%F in ("%job%\%key%.lean") do if not exist "%%~dpF" mkdir "%%~dpF" || exit /b 1
copy /b "%key%.lean" "%job%\%key%.lean" >nul || exit /b 1
pushd "%job%" || exit /b 1
"%sdk%\bin\lean.exe" -j1 --root=. %flags% -o %leanName%.olean -i %leanName%.ilean -c %leanName%.c %leanName%.lean || goto badtarget
fc.exe /b "%key%.c" "%base%\%key%.c" >nul || goto badtarget
echo PASS - %key%.lean and generated C.>>Report.txt
popd
exit /b 0

:scalar
Windows\lean-c-pair.exe --asm %~2 "%job%\%~3" "%job%\%~4" >"%job%\%~1.s" || exit /b 1
fc.exe /b "%job%\%~1.s" "Selected\Windows\%~1.s" >nul || exit /b 1
Windows\lean-c-pair.exe --object %~2 "%job%\%~3" "%job%\%~4" "%job%\%~1.o" || exit /b 1
fc.exe /b "%job%\%~1.o" "Selected\Windows\%~1.o" >nul || exit /b 1
exit /b 0

:badtarget
popd
exit /b 1
:failed
echo FAIL - check this installation, reference files, and available disk space.
if defined job echo Current files in "%job%"
popd
if not defined batch pause
exit /b 1
