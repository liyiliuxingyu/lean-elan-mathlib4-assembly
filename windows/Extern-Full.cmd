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
set "LEAN_PATH=%sdk%\lib\lean;%job%"
echo [1/3] Rebuilding five modules including Cache.Lean and Cache.IO
call :official Cache\Lean CacheLean || goto failed
call :official Cache\IO CacheIO || goto failed
call :official Mathlib\CategoryTheory\PEmpty PEmpty || goto failed
for %%E in (olean olean.private olean.server ilean ir ir.sig) do (
  fc.exe /b "%job%\Mathlib\CategoryTheory\PEmpty.%%E" "%sdk%\lib\lean\Mathlib\CategoryTheory\PEmpty.%%E" >nul || goto failed
)
call :official Mathlib\Algebra\Group\Semigroup Semigroup || goto failed
for %%E in (olean olean.private olean.server ilean ir ir.sig) do (
  fc.exe /b "%job%\Mathlib\Algebra\Group\Semigroup.%%E" "%sdk%\lib\lean\Mathlib\Algebra\Group\Semigroup.%%E" >nul || goto failed
)
call :official Batteries\Data\Fin\Coding Coding || goto failed
for %%E in (olean olean.private olean.server ilean ir ir.sig) do (
  fc.exe /b "%job%\Batteries\Data\Fin\Coding.%%E" "%sdk%\lib\lean\Batteries\Data\Fin\Coding.%%E" >nul || goto failed
)
echo PASS - 5 generated C modules and 18 matching SDK files.>>"%job%\Report.txt"
copy /b Domains.lean "%job%\Domains.lean" >nul || goto failed
copy /b Oracle.lean "%job%\Oracle.lean" >nul || goto failed
pushd "%job%" || goto failed
"%sdk%\bin\lean.exe" -j1 Domains.lean || goto badoracle
mkdir Absent Directory File Other || goto badoracle
mkdir Directory\Mathlib Other\Mathlib2 || goto badoracle
>File\Mathlib echo file
call :probe Absent 0 || goto badoracle
call :probe Directory 1 || goto badoracle
call :probe File 1 || goto badoracle
call :probe Other 0 || goto badoracle
echo PASS - three empty domains and original Lean path results.>>Report.txt
popd
echo [2/3] Rebuilding five Windows and five Linux objects
set "key=Cache\Lean"
call :rebuild Windows CacheLean x86_64-w64-windows-gnu || goto failed
call :rebuild Linux CacheLean x86_64-unknown-linux-gnu || goto failed
set "key=Cache\IO"
call :rebuild Windows CacheIO x86_64-w64-windows-gnu || goto failed
call :rebuild Linux CacheIO x86_64-unknown-linux-gnu || goto failed
set "key=Mathlib\CategoryTheory\PEmpty"
call :rebuild Windows PEmpty x86_64-w64-windows-gnu || goto failed
call :rebuild Linux PEmpty x86_64-unknown-linux-gnu || goto failed
set "key=Mathlib\Algebra\Group\Semigroup"
call :rebuild Windows Semigroup x86_64-w64-windows-gnu || goto failed
call :rebuild Linux Semigroup x86_64-unknown-linux-gnu || goto failed
set "key=Batteries\Data\Fin\Coding"
call :rebuild Windows Coding x86_64-w64-windows-gnu || goto failed
call :rebuild Linux Coding x86_64-unknown-linux-gnu || goto failed
echo [3/3] Comparing emitted external-call objects with the portable set
call :compile Root Cache\IO lp_mathlib_Cache_IO_isMathlibRoot || goto failed
call :compile Empty Mathlib\CategoryTheory\PEmpty lp_mathlib_CategoryTheory_functorOfIsEmpty___at___00CategoryTheory_equivalenceOfIsEmpty___at___00CategoryTheory_emptyEquivalence_spec__0_spec__0___redArg___lam__0 || goto failed
call :compile Semigroup Mathlib\Algebra\Group\Semigroup lp_mathlib_instSemigroupPEmpty___lam__0 || goto failed
call :compile Fin Batteries\Data\Fin\Coding lp_batteries_Fin_decodeEmpty___redArg || goto failed
echo PASS - all eight specialized outputs.>>"%job%\Report.txt"
type "%job%\Report.txt"
popd
if not defined batch pause
exit /b 0

:probe
pushd "%~1" || exit /b 1
"%sdk%\bin\lean.exe" -j1 --run "%job%\Oracle.lean" >Value.txt || goto probebad
fc.exe /b Value.txt "%base%\Expected\%~2.txt" >nul || goto probebad
"%bin%\RootProbe.exe" >Native.txt || goto probebad
fc.exe /b Value.txt Native.txt >nul || goto probebad
popd
exit /b 0
:probebad
popd
exit /b 1

:compile
"%bin%\lean-c-extern.exe" --coff %3 "%job%\%2.c" "%job%\%1.coff.o" || exit /b 1
fc.exe /b "%job%\%1.coff.o" "Selected\Windows\%1.o" >nul || exit /b 1
"%bin%\lean-c-extern.exe" --elf %3 "%job%\%2.c" "%job%\%1.elf.o" || exit /b 1
fc.exe /b "%job%\%1.elf.o" "Selected\Linux\%1.o" >nul || exit /b 1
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
