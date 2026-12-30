@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
set "rc=1"
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "LEAN_PATH=examples"
if not defined TEMP goto failed
rem Separate cmd processes can produce the same pair of random numbers.
set "folder=%TEMP%\LeanAsm-Examples-%RANDOM%-%RANDOM%"
set "out=%folder%"
set /a tries=0 >nul
:reserve
mkdir "%out%" 2>nul && goto reserved
if not exist "%out%" goto failed
if %tries% GEQ 32 goto failed
set /a tries+=1 >nul
set "out=%folder%-%tries%"
goto reserve
:reserved
echo Reports in "%out%"
call :check SmallNat t 12 1 || goto failed
call :check Heterogeneous add 13 3 || goto failed
call :check DataFields cast 14 3 || goto failed
call :check Bounded value 22 6 || goto failed
call :check Indexed enter 11 5 || goto failed
call :check Rigid long 9 2 || goto failed
call :check Shared depth10 13 0 || goto failed
call :check Scoped four 10 1 || goto failed
echo PASS - 8 named proofs and 125 verdicts, 104 checked, 21 unsupported, 0 rejected
set "rc=0"
goto done
:failed
echo FAIL - see the last example above. Expected and actual reports must be identical.
:done
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:check
echo Checking %~1.%~2
"bin\lean-v5-check.exe" --explain "examples\%~1.olean" "%~1.%~2" --lean-path
if not "%errorlevel%"=="0" exit /b 1
set "expected=1"
if "%~4"=="0" set "expected=0"
"bin\lean-v5-check.exe" --explain "examples\%~1.olean" --all --lean-path > "%out%\%~1.tsv"
if not "%errorlevel%"=="%expected%" exit /b 1
fc.exe /b "reports\%~1.tsv" "%out%\%~1.tsv" >nul
if not "%errorlevel%"=="0" exit /b 1
echo PASS - %~1  %~3 checked  %~4 unsupported
exit /b 0
