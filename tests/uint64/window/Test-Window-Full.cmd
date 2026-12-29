@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
set "kit=%~dp0..\Full-109\LeanAsm"
if exist "%~dp0..\Lean-Builder\LeanAsmBuild.exe" set "kit=%~dp0.."
if not "%~1"=="" if /i not "%~1"=="--batch" set "kit=%~f1"
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "rc=1"
set "build=%kit%\Lean-Builder\LeanAsmBuild.exe"
if not exist "%build%" goto missing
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
echo [1/3] Lean 4.39 to C to COFF to assembly
"%build%" --via-object WindowMain.lean "%work%\Via" || goto failed
echo [2/3] Start again at generated C
"%build%" --from-c-via-object "%work%\Via\Program.c" "%work%\FromC" || goto failed
for %%F in (Program.s Direct.obj Program.o Program.disasm.txt Program.exe) do (
    fc.exe /b "%work%\Via\%%F" "%work%\FromC\%%F" >nul || goto failed
)
for %%F in (Program.c Program.s Program.o Program.disasm.txt) do (
    fc.exe /b "%work%\Via\%%F" "Official\%%F" >nul || goto failed
)
echo [3/3] Compare native outputs
for %%D in (Via FromC) do (
    fc.exe /b "%work%\%%D\Direct.obj" "%work%\%%D\Program.o" >nul || goto failed
    for /f "usebackq skip=1 tokens=1-3" %%A in ("Cases.tsv") do (
        "%work%\%%D\Program.exe" "%%A" "%%B" "%%C" >> "%work%\%%D.txt" || goto failed
    )
    fc.exe /b "%work%\%%D.txt" Expected.txt >nul || goto failed
)
echo PASS - both C routes, 64 native interval checks, matching COFF and EXE.
set "rc=0"
goto done
:missing
echo Requires the complete LeanAsm kit for modern Windows x64.
echo Give its LeanAsm directory as the first argument or see README.txt.
set "rc=2"
goto done
:failed
echo FAIL - see the last comparison above. Original files have been kept.
:done
popd
if /i not "%~1"=="--batch" if /i not "%~2"=="--batch" pause
exit /b %rc%
