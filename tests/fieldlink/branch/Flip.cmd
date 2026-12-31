@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "rc=1"
set "errorlevel="
set "out=Condition-%RANDOM%-%RANDOM%"
mkdir "%out%" || goto done
set "TEMP=%CD%\%out%"
set "TMP=%TEMP%"
echo Results in "%CD%\%out%"
ver >"%out%\Report.txt"
if not exist SHA256SUMS.txt goto done
for /f "usebackq tokens=1,2" %%A in ("SHA256SUMS.txt") do (
    call :check "%%B" %%A || goto done
)
Windows\lean-fields.exe build Windows\Main.s "%out%\Main.o" || goto done
call :check "%out%\Main.o" b6d6a6f682e34fcba16b7960061f0a5dae567f4cbe37df87bbf38138cb97e03d || goto done
call :build Basic d340a77157a120e62540116615d275c8a62b924072b7873532d4ea5703597b4c 571435df1a6345ae4a20c33ecc8d524354d3e8f3a98ac9b911f48873f3fac42f 29c00b8f9cc7576729247056030c8fc95bc587969b79b0fe7b6fbd8d925531fa || goto done
call :build Modified 33ea478fd3af45282b9db3c288feeee747593b3dac5bcfd6ba842b55198fa3aa 16257e0291bd3184c5e4cea146f8db57f54a5fbf49407fb467b359ad9ddb2ac9 add17d190b6d20061e29cd5be44498a7eb12bf28151e1913b1e534925203df02 || goto done
"%out%\Basic.exe"
if not "%errorlevel%"=="150" goto done
echo PASS - CMOVE returned 150 for all eight inputs.>>"%out%\Report.txt"
"%out%\Modified.exe"
if not "%errorlevel%"=="40" goto done
echo PASS - CMOVNE returned 40 for all eight inputs.>>"%out%\Report.txt"
echo PASS - complete modules, extracted units, caller and programs matched.>>"%out%\Report.txt"
type "%out%\Report.txt"
set "rc=0"
:done
if not "%rc%"=="0" echo FAIL - preserve the output folder for inspection.
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:build
Windows\lean-fields.exe build "Windows\%1.s" "%out%\%1.o" || exit /b 1
call :check "%out%\%1.o" %2 || exit /b 1
Windows\lean-fields.exe check "%out%\%1.o" "Windows\%1.s" || exit /b 1
Windows\lean-slice.exe "%out%\%1.o" lp_mathlib_Bool_xor3 "%out%\%1.inc" 0000008c || exit /b 1
copy /b Windows\Prefix.inc+"%out%\%1.inc"+Windows\Suffix.inc "%out%\%1Unit.s" >nul || exit /b 1
Windows\lean-fields.exe build "%out%\%1Unit.s" "%out%\%1Unit.o" || exit /b 1
call :check "%out%\%1Unit.o" %3 || exit /b 1
Windows\lean-link.exe --expect %4 win_start "%out%\%1.exe" "%out%\Main.o" "%out%\%1Unit.o" || exit /b 1
call :check "%out%\%1.exe" %4 || exit /b 1
exit /b 0

:check
Windows\VerifyAssembly.exe --batch --sum "%~1" >"%out%\Digest.txt" || exit /b 1
findstr.exe /l /x /c:"SHA-256 %~2" "%out%\Digest.txt" >nul || exit /b 1
exit /b 0
