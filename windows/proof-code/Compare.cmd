@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
set "batch="
if /i "%~3"=="--batch" set "batch=1"
if "%~1"=="" goto usage
if "%~2"=="" goto usage
if not "%~4"=="" goto usage
set "full=%~f1"
set "built=%~f2"
pushd "%~dp0" || exit /b 1
set "base=%CD%"
set "bin=%built%\Second\bin"
set "bld=%full%\Lean-Builder"
set "cc=%bld%\llvm\bin\clang.exe"
set "elf=%full%\LeanELF-Windows-x64\lean-elf.exe"
set "compiler="
set "PATH=%bld%\llvm\bin;%SystemRoot%\System32"
set "LEAN_NUM_THREADS=1"
set "LEAN_PATH=%built%\..\Example"
set "LEAN_SRC_PATH="
set "LEAN_SYSROOT=%built%\Store"
if not exist "%built%\MATCH.txt" goto failed
if not exist "%cc%" goto failed
if not exist "%elf%" goto failed
if not exist "%LEAN_PATH%\Init\Prelude.olean" goto failed
for /d %%D in ("%built%\Lean\Run-*") do (
    if defined compiler goto failed
    set "compiler=%%~fD\lean.exe"
)
if not defined compiler goto failed
for %%F in (lean-v5-check lean-assemble lean-object) do if not exist "%bin%\%%F.exe" goto failed
if not exist "%compiler%" goto failed
set "job=%CD%\Compare-%RANDOM%-%RANDOM%"
mkdir "%job%" || goto failed
set "HOME=%job%"
set "USERPROFILE=%job%"
set "TEMP=%job%"
set "TMP=%job%"
set "TMPDIR=%job%"
set "ELAN_HOME=%job%\unused"
echo Comparing proof terms and native code in "%job%"
call :source Proof "%built%\Proof\Rebuilt.lean" || goto failed
call :source Alternate "%built%\Alternate\Rebuilt.lean" || goto failed
call :source Changed "%base%\RebuiltChanged.lean" || goto failed
for %%S in (Proof Alternate) do (
    for %%F in (Proofs.tsv Rebuilt.c Rebuilt.ir Rebuilt.olean Rebuilt.olean.server Rebuilt.olean.private) do (
        fc.exe /b "%built%\%%S\%%F" "%job%\%%S\%%F" >nul || goto failed
    )
)
for %%F in (Proofs.tsv Rebuilt.c Rebuilt.ir Rebuilt.olean) do (
    fc.exe /b "%job%\Proof\%%F" "%job%\Alternate\%%F" >nul || goto failed
)
for %%F in (Rebuilt.lean Rebuilt.olean.private Rebuilt.olean.server) do (
    call :different Alternate "%%F" || goto failed
)
call :different Changed Rebuilt.c || goto failed
for %%P in (Windows Linux) do (
    for %%F in (Direct.o compiler.s FromCompiler.o Recovered.s Rebuilt.o Listing.txt) do (
        fc.exe /b "%job%\Proof\%%P\%%F" "%job%\Alternate\%%P\%%F" >nul || goto failed
        call :different Changed "%%P\%%F" || goto failed
    )
)
echo PASS - six builds. Each direct object matches both reassembled objects.>"%job%\MATCH.txt"
echo PASS - changing the proof changed the private and server shards. C and both targets matched.>>"%job%\MATCH.txt"
echo PASS - changing the computation changed C and both targets. All six theorems checked.>>"%job%\MATCH.txt"
type "%job%\MATCH.txt"
echo Output in "%job%"
popd
if not defined batch pause
exit /b 0

:different
fc.exe /b "%job%\Proof\%~2" "%job%\%~1\%~2" >nul
if "%errorlevel%"=="1" exit /b 0
exit /b 1

:source
set "work=%job%\%~1"
mkdir "%work%" || exit /b 1
copy /b "%~2" "%work%\Rebuilt.lean" >nul || exit /b 1
echo Compiling %~1 using the rebuilt Lean and checking both proofs
pushd "%work%" || exit /b 1
call :lean
set "ret=%errorlevel%"
popd
if not "%ret%"=="0" exit /b 1
call :rebuild Windows x86_64-w64-windows-gnu || exit /b 1
call :rebuild Linux x86_64-unknown-linux-gnu || exit /b 1
exit /b 0

:lean
"%compiler%" -j1 -o Rebuilt.olean -c Rebuilt.c Rebuilt.lean || exit /b 1
"%bin%\lean-v5-check.exe" --explain Rebuilt.olean --all --lean-path >Proofs.tsv || exit /b 1
fc.exe /b "%built%\..\Expected\Proofs.tsv" Proofs.tsv >nul || exit /b 1
exit /b 0

:rebuild
set "target=%~2"
set "opts="
mkdir "%work%\%~1" || exit /b 1
copy /b "%work%\Rebuilt.c" "%work%\%~1\input.c" >nul || exit /b 1
if /i "%~1"=="Linux" (
    set "opts=-ffreestanding -fPIC -include target.h"
    copy /b "%base%\target.h" "%work%\Linux\target.h" >nul || exit /b 1
)
pushd "%work%\%~1" || exit /b 1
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
echo PASS - %~1 direct, compiler assembly and recovered assembly
popd
exit /b 0
:badtarget
popd
exit /b 1
:failed
echo FAIL - check both paths, the build results and available disk space.
if defined job echo Current files in "%job%"
popd
if not defined batch pause
exit /b 1
:usage
echo Compare.cmd FULL_LEANASM_FOLDER SUCCESSFUL_BOOT_FOLDER [--batch]
exit /b 1
