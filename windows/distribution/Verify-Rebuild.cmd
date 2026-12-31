@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
set "rc=1"
if "%~1"=="" (
  echo Usage: Rebuild.cmd "path to extracted LeanAsm folder" [--batch]
  if /i not "%~2"=="--batch" pause
  exit /b 2
)
set "kit=%~f1"
pushd "%~dp0" || exit /b 1
set "work=Check-%RANDOM%-%RANDOM%"
mkdir "%work%" 2>nul || goto done
set "PATH=%SystemRoot%\System32"
set "tools=%kit%\LeanAsm-Assembly-Build\bin"
set "TEMP=%CD%\%work%"
set "TMP=%TEMP%"
VerifyAssembly.exe --batch --programs "%kit%" >"%work%\Programs.txt" || goto done
type "%work%\Programs.txt"
VerifyAssembly.exe --batch --objects "%kit%" >"%work%\Objects-Input.txt" || goto done
type "%work%\Objects-Input.txt"
for %%M in (lean c sources modules libraries) do (
  VerifyAssembly.exe --batch --%%M "%kit%" >"%work%\%%M-Input.txt" || goto done
  type "%work%\%%M-Input.txt"
)
for %%T in (lean-object lean-assemble lean-link) do if not exist "%tools%\%%T.exe" goto done
for /f "usebackq tokens=1,2" %%A in ("OBJECTS.txt") do (
  "%tools%\lean-assemble.exe" --expect %%B "%%A.s" "%work%\%%A.o" || goto done
  "%tools%\lean-object.exe" --image "%work%\%%A.o" "%work%\%%A.s" || goto done
  fc.exe /b "%%A.s" "%work%\%%A.s" >nul || goto done
)
set "pin="
set /p pin=<IMAGE.txt
if not defined pin goto done
"%tools%\lean-link.exe" --expect "%pin%" win_start "%work%\VerifyAssembly.exe" "%work%\verify.o" "%work%\hash.o" || goto done
fc.exe /b "%work%\VerifyAssembly.exe" VerifyAssembly.exe >nul || goto done
"%work%\VerifyAssembly.exe" --batch --programs "%kit%" >"%work%\Again.txt" || goto done
"%work%\VerifyAssembly.exe" --batch --objects "%kit%" >"%work%\Objects-Output.txt" || goto done
for %%M in (lean c sources modules libraries) do (
  "%work%\VerifyAssembly.exe" --batch --%%M "%kit%" >"%work%\%%M-Output.txt" || goto done
  fc.exe /b "%work%\%%M-Input.txt" "%work%\%%M-Output.txt" >nul || goto done
)
fc.exe /b "%work%\Objects-Input.txt" "%work%\Objects-Output.txt" >nul || goto done
fc.exe /b "%work%\Programs.txt" "%work%\Again.txt" >nul || goto done
echo PASS - two COFF objects, identical verifier and matching program, object, assembly, Lean, C, module and library reports.>"%work%\Report.txt"
type "%work%\Report.txt"
set "rc=0"
:done
if not "%rc%"=="0" echo FAIL - check the supplied directory and keep the report.
echo Results in "%CD%\%work%"
popd
if /i not "%~2"=="--batch" pause
exit /b %rc%
