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
echo [1/3] Regenerating Batteries.Data.Float.Basic and checking the theorem
call :official Batteries\Data\Float\Basic Basic || goto failed
rem Pin all six regenerated module files to the complete SDK.
for %%E in (olean olean.private olean.server ilean ir ir.sig) do (
  fc.exe /b "%job%\Batteries\Data\Float\Basic.%%E" "%sdk%\lib\lean\Batteries\Data\Float\Basic.%%E" >nul || goto failed
)
echo PASS - six regenerated files exactly match the module in the SDK.>>"%job%\Report.txt"
for %%P in (Oracle.lean even.lrat hot_zero.lrat progress.lrat odd.lrat shorten.lrat maskAdd.lrat) do (
  copy /b "Offline\%%P" "%job%\%%P" >nul || goto failed
)
pushd "%job%" || goto failed
"%sdk%\bin\lean.exe" -j1 --run "%job%\Oracle.lean" >Original.txt || goto badoracle
popd
fc.exe /b Expected.txt "%job%\Original.txt" >nul || goto failed
echo PASS - six offline proof certificates and 576 Lean results.>>"%job%\Report.txt"
echo [2/3] Rebuilding the complete Windows and Linux objects
set "key=Batteries\Data\Float\Basic"
call :rebuild Windows Basic x86_64-w64-windows-gnu || goto failed
call :rebuild Linux Basic x86_64-unknown-linux-gnu || goto failed
echo [3/3] Rebuilding both functions and testing 576 Lean results
call :compile 64 lp_batteries___private_Batteries_Data_Float_Basic_0__Float_toRatParts_x27_trailingZeros || goto failed
call :compile 32 lp_batteries___private_Batteries_Data_Float_Basic_0__Float32_toRatParts_x27_trailingZeros || goto failed
set "rows=0"
for /f "usebackq tokens=1,2,3,4" %%A in ("%job%\Original.txt") do (
  call :test %%A %%B %%C || goto failed
  set /a "rows+=1" >nul
)
if not "%rows%"=="576" goto failed
fc.exe /b Expected\Rows-CRLF.txt "%job%\Rows.txt" >nul || goto failed
echo PASS - complete module on two targets and 576 machine-code answers.>>"%job%\Report.txt"
type "%job%\Report.txt"
popd
if not defined batch pause
exit /b 0

:compile
set "t=%job%\Ctz%~1"
Windows\lean-c-ctz.exe --asm %~2 "%job%\%key%.c" >"%t%.s" || exit /b 1
fc.exe /b "%t%.s" Selected\Windows\Ctz%~1.s >nul || exit /b 1
Windows\lean-c-ctz.exe --object %~2 "%job%\%key%.c" "%t%.o" || exit /b 1
fc.exe /b "%t%.o" Selected\Windows\Ctz%~1.o >nul || exit /b 1
Windows\lean.exe --link-u64-o "%t%.o" "%t%.exe" || exit /b 1
fc.exe /b "%t%.exe" Windows\Ctz%~1.exe >nul || exit /b 1
exit /b 0

:test
"%job%\Ctz%~1.exe" %~2 %~3 >"%job%\Value.txt" || exit /b 1
set "actual="
set /p actual=<"%job%\Value.txt"
if not defined actual exit /b 1
>>"%job%\Rows.txt" echo %~1 %~2 %~3 %actual%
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
