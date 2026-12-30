@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "rc=1"
set "out=Full-Windows-%RANDOM%-%RANDOM%"
mkdir "%out%" 2>nul || goto done
set "TEMP=%CD%\%out%"
set "TMP=%TEMP%"
echo Rebuilding the complete Linux archive and runtime in "%CD%\%out%"
Windows\lean-fixed.exe Modules "%out%\Native" || goto done
Windows\lean-fixed.exe --images Runtime "%out%\Support" || goto done
Windows\lean-fixed.exe --export "%out%\Native" "%out%\Images" || goto done
for %%F in (ASSEMBLY.json NATIVE.json MODULES.tsv) do (
    fc.exe /b "Modules\%%F" "%out%\Images\%%F" >nul || goto done
)
echo PASS - complete module archive, runtime and re-exported Linux sources.>"%out%\Report.txt"
type "%out%\Report.txt"
set "rc=0"
:done
if not "%rc%"=="0" echo FAIL - check the archive, memory and space. Leave partial results for diagnosis.
popd
if not "%~1"=="--batch" pause
exit /b %rc%
