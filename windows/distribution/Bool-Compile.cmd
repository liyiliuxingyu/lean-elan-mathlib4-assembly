@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "rc=1"
set "dest=CompileBool-%RANDOM%-%RANDOM%"
set "ref=%CD%\LeanAsm-Xor3"
set "sdk=%CD%\Lean-Builder"
set "cc=%sdk%\llvm\bin\clang.exe"
set "LEAN_SYSROOT=%CD%\Lean-4.39"
set "LEAN_PATH=%LEAN_SYSROOT%\lib\lean"
set "LEAN_SRC_PATH="
set "LEAN_NUM_THREADS=1"
set "key=Mathlib\Data\Bool\Basic"
set "file=Mathlib/Data/Bool/Basic"
mkdir "%dest%" || goto done
echo Results in "%CD%\%dest%"
set "TEMP=%CD%\%dest%"
set "TMP=%TEMP%"
set "HOME=%TEMP%"
set "USERPROFILE=%TEMP%"
pushd "%dest%" || goto done
mkdir Mathlib\Data\Bool || goto failed
copy /b "%ref%\Basic.json" Basic.json >nul || goto failed
copy /b "%ref%\%key%.lean" "%key%.lean" >nul || goto failed
"%LEAN_SYSROOT%\bin\lean.exe" -j1 --root=. --setup=Basic.json -o %file%.olean -i %file%.ilean -c %file%.c %file%.lean || goto failed
for %%F in (c olean olean.server olean.private ir ir.sig ilean) do (
    echo Comparing Basic.%%F
    fc.exe /b "%key%.%%F" "%ref%\%key%.%%F" >nul || goto failed
)
call :compile Windows x86_64-w64-windows-gnu || goto failed
call :compile Linux x86_64-unknown-linux-gnu "-ffreestanding -fPIC" || goto failed
popd
call Bool-Test.cmd --batch "%dest%" || goto done
echo PASS - Lean, C and complete COFF and ELF objects from both compiler routes.
set "rc=0"
goto done
:failed
popd
:done
if not "%rc%"=="0" echo FAIL - see the first mismatch and keep the output folder.
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:compile
mkdir "%~1" || exit /b 1
copy /b "%key%.c" "%~1\input.c" >nul || exit /b 1
pushd "%~1" || exit /b 1
set "opts=--target=%~2 -O2 -fno-ident -ffunction-sections -fdata-sections %~3"
"%cc%" %opts% -I "%sdk%\include" "-ffile-prefix-map=%sdk%=LeanSDK" -c input.c -o Direct.o || goto bad
"%cc%" %opts% -I "%sdk%\include" "-ffile-prefix-map=%sdk%=LeanSDK" -S -masm=intel input.c -o Compiler.s || goto bad
"%cc%" -cc1as -triple %~2 -filetype obj -target-cpu x86-64 -target-feature +fast-15bytenop Compiler.s -o ViaText.o || goto bad
for %%F in (input.c Direct.o Compiler.s ViaText.o) do (
    echo Comparing %~1 %%F
    fc.exe /b "%%F" "%ref%\%~1\%%F" >nul || goto bad
)
fc.exe /b Direct.o ViaText.o >nul || goto bad
copy /b Direct.o Module.o >nul || goto bad
popd
exit /b 0
:bad
popd
exit /b 1
