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
echo [1/3] Regenerating four C files with Lean 4.39
call :official Lean\Message || goto failed
call :official Mathlib\Tactic\DefEqAbuse DefEqAbuse || goto failed
call :official Mathlib\Basic\Sign\Defs Defs || goto failed
call :official Mathlib\Data\List\SignVariations SignVariations || goto failed
echo [2/3] Comparing both target formats from each complete module
set "key=Lean\Message"
call :rebuild Windows Message x86_64-w64-windows-gnu || goto failed
call :rebuild Linux Message x86_64-unknown-linux-gnu || goto failed
set "key=Mathlib\Tactic\DefEqAbuse"
call :rebuild Windows DefEqAbuse x86_64-w64-windows-gnu || goto failed
call :rebuild Linux DefEqAbuse x86_64-unknown-linux-gnu || goto failed
set "key=Mathlib\Basic\Sign\Defs"
call :rebuild Windows Defs x86_64-w64-windows-gnu || goto failed
call :rebuild Linux Defs x86_64-unknown-linux-gnu || goto failed
set "key=Mathlib\Data\List\SignVariations"
call :rebuild Windows SignVariations x86_64-w64-windows-gnu || goto failed
call :rebuild Linux SignVariations x86_64-unknown-linux-gnu || goto failed
echo [3/3] Checking the four assembly translations directly from the new C files
call :scalar TraceFailure lp_mathlib___private_Init_Data_Array_Basic_0__Array_forIn_x27Unsafe_loop___at___00__private_Mathlib_Tactic_DefEqAbuse_0__Mathlib_Tactic_DefEqAbuse_analyzeTraces_spec__0___lam__0 Mathlib\Tactic\DefEqAbuse.c Lean\Message.c || goto failed
call :scalar TraceSuccess lp_mathlib___private_Init_Data_Array_Basic_0__Array_forIn_x27Unsafe_loop___at___00__private_Mathlib_Tactic_DefEqAbuse_0__Mathlib_Tactic_DefEqAbuse_analyzeTraces_spec__0___lam__1 Mathlib\Tactic\DefEqAbuse.c Lean\Message.c || goto failed
call :scalar Different lp_mathlib_List_signVariations___redArg___lam__0 Mathlib\Data\List\SignVariations.c Mathlib\Basic\Sign\Defs.c || goto failed
call :scalar Nonzero lp_mathlib_List_signVariations___redArg___lam__1 Mathlib\Data\List\SignVariations.c Mathlib\Basic\Sign\Defs.c || goto failed
echo PASS - 4 Lean inputs, 8 full module objects and 4 selected exports.>>"%job%\Report.txt"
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
:badtarget
popd
exit /b 1
:failed
echo FAIL - check this installation, reference files, and available disk space.
if defined job echo Current files in "%job%"
popd
if not defined batch pause
exit /b 1
