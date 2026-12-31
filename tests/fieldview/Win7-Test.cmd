@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "errorlevel="
set "rc=1"
call :reserve Inspect || goto done
set "TEMP=%CD%\%run%"
set "TMP=%TEMP%"
ver >"%run%\Report.txt"
echo Test folder "%CD%\%run%"
echo [1/4] Assemble 5 objects using the .field64 seed
call :check "Windows\lean-fields.exe" e7d965226973c2114a87bf8256f04849fc304da4df0f36156915520573afb63c || goto done
call :check "Windows\lean-link.exe" 9f87b11c083f844dc89e8a5644c80dff1060505c0a0a1c629749165f2d134110 || goto done
for %%k in (fieldview inflate sha256 link LeanFieldInspect) do (
    "Windows\lean-fields.exe" build "Windows\%%k.s" "%run%\%%k.o" || goto done
)
echo PASS - built five objects from text.>>"%run%\Report.txt"
echo [2/4] Rebuild the viewer, linker and file inspector
"Windows\lean-link.exe" --expect cf046068003b69f9df99e9c70d4d7d53fd86bd170b3de936796195de7a739fa6 win_start "%run%\lean-field-link.exe" "%run%\link.o" "%run%\sha256.o" || goto done
"%run%\lean-field-link.exe" --expect cf046068003b69f9df99e9c70d4d7d53fd86bd170b3de936796195de7a739fa6 win_start "%run%\Again.exe" "%run%\link.o" "%run%\sha256.o" || goto done
fc.exe /b "%run%\lean-field-link.exe" "%run%\Again.exe" >nul || goto done
"%run%\lean-field-link.exe" --expect 68071624860eb38362e727f3afcd3db54f89fe0bde1d7bfab9d6b63f3cfd22df win_start "%run%\lean-fieldview.exe" "%run%\fieldview.o" "%run%\inflate.o" "%run%\sha256.o" || goto done
"%run%\lean-field-link.exe" --expect 2037b0d118171e7c850b1be6c1eadc7d67dc4895ea3997f9012b06d2b31591c9 win_start "%run%\LeanFieldInspect.exe" "%run%\LeanFieldInspect.o" || goto done
for %%k in (lean-fieldview LeanFieldInspect) do (
    fc.exe /b "%run%\%%k.exe" "Ready\%%k.exe" >nul || goto done
)
echo PASS - self-linked PE tools and identical ready copies.>>"%run%\Report.txt"
echo [3/4] Compare six COFF and ELF objects and their instruction listings
set "count=0"
for /f "usebackq tokens=1-4" %%i in ("Samples.txt") do (
    call :sample %%i %%j %%k %%l || goto done
)
if not "%count%"=="6" goto done
echo PASS - six objects, assembly texts and annotated listings.>>"%run%\Report.txt"
echo [4/4] Check refusals and the one-byte difference
"%run%\lean-fieldview.exe" build "Windows\Timestamp.s" "%run%\Stamp.o" || goto done
call :check "%run%\Stamp.o" 5ad7449e406d9b74e5e76580d1159031d73c690b64239fd605a6f83148b392bc || goto done
"%run%\LeanFieldInspect.exe" --compare "%run%\Windows-Basic.o" "%run%\Stamp.o" >nul 2>&1
if not "%errorlevel%"=="1" goto done
for %%p in (Windows Linux) do (
    "%run%\LeanFieldInspect.exe" --compare "%run%\%%p-Basic.o" "%run%\%%p-Modified.o" >nul 2>&1
    if not errorlevel 1 goto done
    if errorlevel 2 goto done
)
"%run%\LeanFieldInspect.exe" "%run%\Windows-Basic.o" "%run%\Windows-Basic" >nul 2>&1
if not "%errorlevel%"=="1" goto done
"%run%\LeanFieldInspect.exe" "Samples.txt" "%run%\Invalid" >nul 2>&1
if not "%errorlevel%"=="1" goto done
if exist "%run%\Invalid\Program.o" goto done
fc.exe /b "%run%\Windows-Basic.o" "%run%\Windows-Basic\Program.o" >nul || goto done
echo PASS - mismatches, existing output and invalid object refused.>>"%run%\Report.txt"
type "%run%\Report.txt"
echo See "%run%\Windows-Basic\Program.disasm.txt" and the matching Program.s
set "rc=0"
:done
if not "%rc%"=="0" echo FAIL - see "%run%" and the preceding diagnostics.
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:sample
set "name=%run%\%1-%2"
"%run%\lean-fieldview.exe" build "%1\%2.s" "%name%.o" || exit /b 1
call :check "%name%.o" %3 || exit /b 1
"%run%\LeanFieldInspect.exe" "%name%.o" "%name%" || exit /b 1
fc.exe /b "%name%.o" "%name%\Direct.obj" >nul || exit /b 1
fc.exe /b "%name%.o" "%name%\Program.o" >nul || exit /b 1
fc.exe /b "%1\%2.s" "%name%\Program.s" >nul || exit /b 1
call :check "%name%\Program.disasm.txt" %4 || exit /b 1
set /a count+=1 >nul
exit /b 0

:check
"Windows\VerifyAssembly.exe" --batch --sum "%~1" >"%run%\Digest.txt" || exit /b 1
findstr.exe /l /x /c:"SHA-256 %~2" "%run%\Digest.txt" >nul || exit /b 1
exit /b 0

:reserve
set "RANDOM="
set "attempt=0"
:again
set /a attempt+=1 >nul
if %attempt% gtr 48 exit /b 1
set "run=%1-%RANDOM%-%RANDOM%"
mkdir "%run%" 2>nul && exit /b 0
if exist "%run%" goto again
exit /b 1
