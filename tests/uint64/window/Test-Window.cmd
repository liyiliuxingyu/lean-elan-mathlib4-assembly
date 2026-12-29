@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "rc=1"
if not defined TEMP goto failed
set "base=%TEMP%\LeanAsm-Window-%RANDOM%-%RANDOM%"
set "work=%base%"
set /a tries=0 >nul
:reserve
mkdir "%work%" 2>nul && goto reserved
if not exist "%work%" goto failed
if %tries% GEQ 32 goto failed
set /a tries+=1 >nul
set "work=%base%-%tries%"
goto reserve
:reserved
echo Output in "%work%"
echo [1/3] Compile Lean directly to AMD64 COFF
"Windows\lean.exe" --compile-u64-o Window.lean "%work%\First.o" || goto failed
"Windows\lean.exe" --compile-u64 Window.lean > "%work%\Direct.s" || goto failed
fc.exe /b "%work%\First.o" Windows\Window.o >nul || goto failed
echo [2/3] Recover assembly, reassemble and link
"Windows\lean.exe" --disassemble-u64-o "%work%\First.o" > "%work%\Window.s" || goto failed
fc.exe /b "%work%\Window.s" "%work%\Direct.s" >nul || goto failed
fc.exe /b "%work%\Window.s" Windows\Window.s >nul || goto failed
"Windows\lean.exe" --assemble-u64 "%work%\Window.s" "%work%\Second.o" || goto failed
fc.exe /b "%work%\First.o" "%work%\Second.o" >nul || goto failed
"Windows\lean.exe" --link-u64-o "%work%\Second.o" "%work%\Window.exe" || goto failed
"Windows\lean.exe" --compile-u64-exe Window.lean "%work%\Direct.exe" || goto failed
fc.exe /b "%work%\Window.exe" "%work%\Direct.exe" >nul || goto failed
fc.exe /b "%work%\Window.exe" Windows\Window.exe >nul || goto failed
echo [3/3] Run the freshly linked program on 32 inputs
for /f "usebackq skip=1 tokens=1-3" %%A in ("Cases.tsv") do (
    "%work%\Window.exe" "%%A" "%%B" "%%C" >> "%work%\Actual.txt" || goto failed
)
fc.exe /b "%work%\Actual.txt" Expected.txt >nul || goto failed
echo PASS - COFF and EXE byte matches, 32 native interval checks.
set "rc=0"
goto done
:failed
echo FAIL - see the last comparison above. Original files have been kept.
:done
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%
