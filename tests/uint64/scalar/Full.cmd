@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
set "batch="
if /i "%~2"=="--batch" set "batch=1"
if "%~1"=="" (
  echo Usage: Full.cmd "path to extracted Full-119\LeanAsm" [--batch]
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
mkdir "%job%\Mathlib\Data" || goto failed
set "HOME=%job%"
set "TEMP=%job%"
set "TMP=%job%"
set "TMPDIR=%job%"
set "ELAN_HOME=%job%\unused"
set "key=Mathlib\Data\UInt"
copy /b "%key%.lean" "%job%\%key%.lean" >nul || goto failed
copy /b Oracle.lean "%job%\Oracle.lean" >nul || goto failed
copy /b Compile.json "%job%\Compile.json" >nul || goto failed
echo [1/5] Compiling Mathlib.Data.UInt with the local Lean 4.39 copy
call :official || goto failed
for %%E in (olean olean.server olean.private ilean ir ir.sig) do (
    fc.exe /b "%job%\%key%.%%E" "%LEAN_PATH%\%key%.%%E" >nul || goto failed
)
fc.exe /b "%job%\%key%.c" input.c >nul || goto failed
fc.exe /b "%job%\Answers.txt" Expected.txt >nul || goto failed
echo PASS - source, C, six Lean files and 256 rows from Oracle.lean.
echo [3/5] Rebuilding Windows x64 COFF
call :rebuild Windows x86_64-w64-windows-gnu || goto failed
echo [4/5] Rebuilding Linux x86-64 ELF
call :rebuild Linux x86_64-unknown-linux-gnu || goto failed
echo [5/5] Comparing six exports from freshly generated C
for %%N in (Upper Lower Alpha Digit Alphanum) do (
    call :scalar %%N lp_mathlib_UInt8_isASCII%%N || goto failed
)
call :scalar ToChar lp_mathlib_UInt8_toChar || goto failed
Windows\lean-assemble.exe "Sources\Link\entry.s" "%job%\entry.o" || goto failed
Windows\lean-link-scalar.exe --entry win_start "%job%\Byte-Table.exe" "%job%\entry.o" --group Upper "%job%\Upper.o" --end --group Lower "%job%\Lower.o" --end --group Alpha "%job%\Alpha.o" --end --group Digit "%job%\Digit.o" --end --group Alphanum "%job%\Alphanum.o" --end --group ToChar "%job%\ToChar.o" --end || goto failed
fc.exe /b "%job%\Byte-Table.exe" Windows\Byte-Table.exe >nul || goto failed
"%job%\Byte-Table.exe" >"%job%\Actual.txt" || goto failed
fc.exe /b "%job%\Actual.txt" "%job%\Answers.txt" >nul || goto failed
echo PASS - both module objects, six scalar functions and 1536 results.>"%job%\Report.txt"
type "%job%\Report.txt"
echo Output in "%job%"
popd
if not defined batch pause
exit /b 0

:scalar
Windows\lean-c-scalar.exe --asm %~2 "%job%\%key%.c" >"%job%\%~1.s" || exit /b 1
fc.exe /b "%job%\%~1.s" "Selected\Windows\%~1.s" >nul || exit /b 1
Windows\lean-c-scalar.exe --object %~2 "%job%\%key%.c" "%job%\%~1.o" || exit /b 1
exit /b 0

:official
pushd "%job%" || exit /b 1
"%sdk%\bin\lean.exe" --githash >Version.txt || goto badtarget
for %%F in (Version.txt) do if %%~zF NEQ 41 goto badtarget
findstr.exe /b /l d633083e56e123dccdbeb6ca4e392fa47ad54e5a Version.txt >nul || goto badtarget
"%sdk%\bin\lean.exe" -j1 --root=. --setup=Compile.json -o Mathlib/Data/UInt.olean -i Mathlib/Data/UInt.ilean -c Mathlib/Data/UInt.c Mathlib/Data/UInt.lean || goto badtarget
echo [2/5] Running the original high-level functions on all 256 bytes
"%sdk%\bin\lean.exe" -j1 --run Oracle.lean >Answers.txt || goto badtarget
popd
exit /b 0

:rebuild
set "target=%~2"
set "opts="
set "ref=%base%\Module\%~1"
mkdir "%job%\%~1" || exit /b 1
copy /b "%job%\%key%.c" "%job%\%~1\input.c" >nul || exit /b 1
if /i "%~1"=="Linux" (
  set "opts=-ffreestanding -fPIC -include target.h"
  copy /b "%ref%\target.h" "%job%\Linux\target.h" >nul || exit /b 1
)
pushd "%job%\%~1" || exit /b 1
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
echo PASS - %~1 Direct.o, FromCompiler.o and Rebuilt.o are identical.
popd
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
