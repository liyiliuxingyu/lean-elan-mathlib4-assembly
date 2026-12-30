@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
set "batch="
if /i "%~2"=="--batch" set "batch=1"
if "%~1"=="" (
  echo Usage: Full.cmd "path to extracted Full-128\LeanAsm" [--batch]
  if not defined batch pause
  exit /b 2
)
set "full=%~f1"
pushd "%~dp0" || exit /b 1
set "base=%CD%"
set "bin=%base%\Windows"
set "bld=%full%\Lean-Builder"
set "sdk=%full%\Lean-4.39"
set "elf=%full%\LeanELF-Windows-x64\lean-elf.exe"
set "cc=%bld%\llvm\bin\clang.exe"
set "PATH=%bld%\llvm\bin;%SystemRoot%\System32"
set "LEAN_NUM_THREADS=1"
set "LEAN_SYSROOT=%sdk%"
set "LEAN_PATH=%sdk%\lib\lean"
set "LEAN_SRC_PATH="
if not exist "%cc%" goto failed
if not exist "%bin%\lean-object.exe" goto failed
if not exist "%elf%" goto failed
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
echo [1/3] Regenerating Mathlib.Tactic.DepRewrite and checking the theorem
call :official Mathlib\Tactic\DepRewrite DepRewrite || goto failed
rem Lean resolves the whole Mathlib namespace from one library tree.
rem Pin all six regenerated module files to the complete SDK before importing.
for %%E in (olean olean.private olean.server ilean ir ir.sig) do (
  fc.exe /b "%job%\Mathlib\Tactic\DepRewrite.%%E" "%sdk%\lib\lean\Mathlib\Tactic\DepRewrite.%%E" >nul || goto failed
)
echo PASS - six regenerated files exactly match the module imported from the SDK.>>"%job%\Report.txt"
copy /b Oracle.lean "%job%\Oracle.lean" >nul || goto failed
pushd "%job%" || goto failed
"%sdk%\bin\lean.exe" -j1 --run Oracle.lean >Original.txt || goto badoracle
popd
fc.exe /b Expected.txt "%job%\Original.txt" >nul || goto failed
echo PASS - Lean proof and original truth table.>>"%job%\Report.txt"
echo [2/3] Rebuilding the complete Windows and Linux objects
set "key=Mathlib\Tactic\DepRewrite"
call :rebuild Windows DepRewrite x86_64-w64-windows-gnu || goto failed
call :rebuild Linux DepRewrite x86_64-unknown-linux-gnu || goto failed
echo [3/3] Checking CastMode against Lean
set "f=lp_mathlib_Mathlib_Tactic_DepRewrite_instDecidableLECastMode"
Windows\lean-c-tags.exe --asm %f% "%job%\%key%.c" >"%job%\CastMode.s" || goto failed
fc.exe /b "%job%\CastMode.s" Selected\Windows\CastMode.s >nul || goto failed
Windows\lean-c-tags.exe --object %f% "%job%\%key%.c" "%job%\CastMode.o" || goto failed
fc.exe /b "%job%\CastMode.o" Selected\Windows\CastMode.o >nul || goto failed
Windows\lean.exe --link-u64-o "%job%\CastMode.o" "%job%\CastMode.exe" || goto failed
fc.exe /b "%job%\CastMode.exe" Windows\CastMode.exe >nul || goto failed
for /f "usebackq tokens=1,2,3" %%A in ("%job%\Original.txt") do (
  "%job%\CastMode.exe" %%A %%B >"%job%\Value-%%A-%%B.txt" || goto failed
  fc.exe /b "%job%\Value-%%A-%%B.txt" "Expected\%%C.txt" >nul || goto failed
)
echo PASS - complete module on two targets and four CastMode answers.>>"%job%\Report.txt"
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

:rebuild
set "target=%~3"
set "opts="
set "ref=%base%\Modules\%~1\%~2"
mkdir "%job%\%~1\%~2" || exit /b 1
copy /b "%job%\%key%.c" "%job%\%~1\%~2\input.c" >nul || exit /b 1
if /i "%~1"=="Linux" (
  set "opts=-ffreestanding -fPIC -include target.h"
  copy /b "%base%\target.h" "%job%\Linux\%~2\target.h" >nul || exit /b 1
)
pushd "%job%\%~1\%~2" || exit /b 1
"%cc%" --target=%target% -O2 -fno-ident -ffunction-sections -fdata-sections %opts% -I "%bld%\include" "-ffile-prefix-map=%bld%=LeanSDK" -c input.c -o Direct.o || goto badtarget
"%cc%" --target=%target% -O2 -fno-ident -ffunction-sections -fdata-sections %opts% -I "%bld%\include" "-ffile-prefix-map=%bld%=LeanSDK" -S -masm=intel input.c -o Clang.s || goto badtarget
"%cc%" -cc1as -triple %target% -filetype obj -target-cpu x86-64 -target-feature +fast-15bytenop Clang.s -o FromCompiler.o || goto badtarget
fc.exe /b Direct.o FromCompiler.o >nul || goto badtarget
if /i "%~1"=="Windows" (
  "%bin%\lean-object.exe" Direct.o Code.s || goto badtarget
  "%bin%\lean-object.exe" --listing Direct.o Listing.txt || goto badtarget
  "%bin%\lean-assemble.exe" Code.s Rebuilt.o || goto badtarget
) else (
  "%elf%" --recover Direct.o Code.s || goto badtarget
  "%elf%" --listing Direct.o Listing.txt || goto badtarget
  "%elf%" Code.s Rebuilt.o || goto badtarget
)
fc.exe /b Direct.o Rebuilt.o >nul || goto badtarget
for %%E in (Direct.o Clang.s Code.s Listing.txt) do fc.exe /b "%%E" "%ref%\%%E" >nul || goto badtarget
echo PASS - %~1 %~2 Direct.o, FromCompiler.o and Rebuilt.o match.>>"%job%\Report.txt"
popd
exit /b 0
:badoracle
type Original.txt
popd
goto failed
:badtarget
popd
exit /b 1
:failed
echo FAIL - check this installation, reference files, and available disk space.
if defined job echo Current files in "%job%"
popd
if not defined batch pause
exit /b 1
