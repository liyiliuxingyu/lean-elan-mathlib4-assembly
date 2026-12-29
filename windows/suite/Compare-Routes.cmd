@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "LEAN_PATH="
set "LEAN_SYSROOT="
set "LEAN_SRC_PATH="
set "LEAN_NUM_THREADS=2"
set "rc=1"
rem Separate cmd processes can produce the same pair of random numbers.
set "folder=Routes-%RANDOM%-%RANDOM%"
set "d=%folder%"
set /a tries=0 >nul
:reserve
mkdir "%d%" 2>nul && goto reserved
if not exist "%d%" goto failed
if %tries% GEQ 32 goto failed
set /a tries+=1 >nul
set "d=%folder%-%tries%"
goto reserve
:reserved
set "TEMP=%CD%\%d%"
set "TMP=%TEMP%"
set "b=Lean-Builder\LeanAsmBuild.exe"
echo [1/4] Direct route
call ".\Test-UInt64.cmd" --batch || goto failed
echo [2/4] Lean to C, COFF, assembly, COFF and EXE
"%b%" --via-object "Compare\WithMain.lean" "%d%\Via" || goto failed
fc.exe /b "%d%\Via\Direct.obj" "%d%\Via\Program.o" >nul || goto failed
"%d%\Via\Program.exe" 7 2 >"%d%\Original.txt" || goto failed
fc.exe /b "Compare\22.txt" "%d%\Original.txt" >nul || goto failed
echo Original: 7 2 = 22
echo [3/4] Start again from the C file
"%b%" --from-c-via-object "%d%\Via\Program.c" "%d%\FromC" || goto failed
fc.exe /b "%d%\Via\Direct.obj" "%d%\FromC\Program.o" >nul || goto failed
fc.exe /b "%d%\Via\Program.exe" "%d%\FromC\Program.exe" >nul || goto failed
echo [4/4] Edit assembly and compare with a fresh build of the changed Lean source
"%b%" --assemble-native "Compare\Edited-C.s" "%d%\Edit" || goto failed
"%b%" --via-object "Compare\WithMain5.lean" "%d%\Source5" || goto failed
fc.exe /b "%d%\Edit\Program.o" "%d%\Source5\Direct.obj" >nul || goto failed
fc.exe /b "%d%\Edit\Program.exe" "%d%\Source5\Program.exe" >nul || goto failed
"%d%\Edit\Program.exe" 7 2 >"%d%\Edited.txt" || goto failed
fc.exe /b "Compare\32.txt" "%d%\Edited.txt" >nul || goto failed
echo Edited: 7 2 = 32
echo PASS - both routes, exact COFF and executable comparison within each route.
echo Output in "%CD%\%d%"
set "rc=0"
goto done
:failed
echo FAIL - check the installation, output folder and test above.
:done
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%
