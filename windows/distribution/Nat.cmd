@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "batch="
if /i "%~1"=="--batch" set "batch=1"
pushd "%~dp0" || exit /b 1
for %%D in ("..") do set "full=%%~fD"
for %%D in ("..\LeanAsm-Windows-x64\bin") do set "bin=%%~fD"
set "bld=%full%\Lean-Builder"
set "sdk=%full%\Lean-4.39"
set "elf=%full%\LeanELF-Windows-x64\lean-elf.exe"
set "cc=%bld%\llvm\bin\clang.exe"
set "PATH=%bld%\llvm\bin;%SystemRoot%\System32"
set "LEAN_NUM_THREADS=1"
set "LEAN_SYSROOT=%sdk%"
set "LEAN_PATH=%sdk%\lib\lean"
set "base=%CD%"
if not exist "%cc%" goto failed
if not exist "%bin%\lean-object.exe" goto failed
if not exist "%elf%" goto failed
if not exist "%sdk%\bin\lean.exe" goto failed
set "job=%CD%\Results-%RANDOM%-%RANDOM%"
mkdir "%job%" || goto failed
mkdir "%job%\Init\Data\Nat" || goto failed
set "HOME=%job%"
set "TEMP=%job%"
set "TMP=%job%"
set "TMPDIR=%job%"
set "ELAN_HOME=%job%\unused"
echo [1/4] Generate C and proof data from the same Lean 4.39 source
set "key=Init\Data\Nat\Basic"
"%sdk%\bin\lean.exe" -j1 --root=. -o "%job%\%key%.olean" -i "%job%\%key%.ilean" -c "%job%\input.c" Init/Data/Nat/Basic.lean || goto failed
for %%E in (olean olean.server olean.private ilean ir) do (
  fc.exe /b "%job%\%key%.%%E" "%LEAN_PATH%\%key%.%%E" >nul || goto failed
)
fc.exe /b "%job%\input.c" "input.c" >nul || goto failed
echo [2/4] Check Nat.add_comm from the newly generated proof shards
"%bin%\lean-v5-check.exe" --explain "%job%\%key%.olean" Nat.add_comm --lean-path || goto failed
echo [3/4] Rebuild Windows x64 COFF
call :rebuild Windows x86_64-w64-windows-gnu || goto failed
echo [4/4] Rebuild Linux x86-64 ELF
call :rebuild Linux x86_64-unknown-linux-gnu || goto failed
echo PASS - C, five Lean files and both native targets match.
echo PASS - Nat.add_comm checked. See l_Nat_blt for a compiled function.
echo Output in "%job%"
if not defined batch start "" "%SystemRoot%\explorer.exe" "%job%"
popd
if not defined batch pause
exit /b 0
:rebuild
set "target=%~2"
set "opts="
set "ref=%base%\%~1"
mkdir "%job%\%~1" || exit /b 1
copy /b "%job%\input.c" "%job%\%~1\input.c" >nul || exit /b 1
if /i "%~1"=="Linux" (
  set "opts=-ffreestanding -fPIC -include target.h"
  copy /b "%ref%\target.h" "%job%\Linux\target.h" >nul || exit /b 1
)
pushd "%job%\%~1" || exit /b 1
"%cc%" --target=%target% -O2 -fno-ident -ffunction-sections -fdata-sections %opts% -I "%bld%\include" "-ffile-prefix-map=%bld%=LeanSDK" -c input.c -o Direct.o || goto badtarget
"%cc%" --target=%target% -O2 -fno-ident -ffunction-sections -fdata-sections %opts% -I "%bld%\include" "-ffile-prefix-map=%bld%=LeanSDK" -S -masm=intel input.c -o compiler.s || goto badtarget
"%cc%" -cc1as -triple %target% -filetype obj -target-cpu x86-64 -target-feature +fast-15bytenop compiler.s -o FromCompiler.o || goto badtarget
fc.exe /b Direct.o FromCompiler.o >nul || goto badtarget
if /i "%~1"=="Windows" (
  "%bin%\lean-object.exe" Direct.o Recovered.s || goto badtarget
  "%bin%\lean-object.exe" --listing Direct.o Listing.txt || goto badtarget
  "%bin%\lean-assemble.exe" Recovered.s Rebuilt.o || goto badtarget
) else (
  "%elf%" --recover Direct.o Recovered.s || goto badtarget
  "%elf%" --listing Direct.o Listing.txt || goto badtarget
  "%elf%" Recovered.s Rebuilt.o || goto badtarget
)
fc.exe /b Direct.o Rebuilt.o >nul || goto badtarget
for %%E in (Direct.o compiler.s Recovered.s Listing.txt) do fc.exe /b "%%E" "%ref%\%%E" >nul || goto badtarget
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
