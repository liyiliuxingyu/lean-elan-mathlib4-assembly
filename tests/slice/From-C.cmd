@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "rc=1"
set "out=From-C-%RANDOM%-%RANDOM%"
mkdir "%out%" 2>nul || goto done
set "TEMP=%CD%\%out%"
set "TMP=%TEMP%"
echo Results in "%CD%\%out%"
gcc.exe --version >"%out%\Report.txt" 2>&1 || goto done
as.exe --version >>"%out%\Report.txt" 2>&1 || goto done
for %%A in (Basic Rebuilt) do (
    for %%B in (0 1 2 s) do (
        call :build %%A %%B >>"%out%\Report.txt" 2>&1 || goto done
    )
)
echo PASS - eight pairs of GCC objects and eight exact assembly listings.>>"%out%\Report.txt"
set "rc=0"
:done
if "%rc%"=="0" type "%out%\Report.txt"
if not "%rc%"=="0" echo FAIL - requires the reference MinGW-w64 GCC and GNU as. Check "%out%\Report.txt".
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:build
set "key=%~1%~2"
set "dir=%out%\%key%"
set "ref=Objects\Windows\%key%"
echo Building %key%
mkdir "%dir%" || exit /b 1
gcc.exe -Iinclude -O%~2 -c "%~1.c" -o "%dir%\Direct.o" || exit /b 1
gcc.exe -Iinclude -O%~2 -S "%~1.c" -o "%dir%\Compiler.s" || exit /b 1
as.exe --64 "%dir%\Compiler.s" -o "%dir%\ViaText.o" || exit /b 1
"%SystemRoot%\System32\fc.exe" /b "%dir%\Direct.o" "%dir%\ViaText.o" >nul || exit /b 1
"%SystemRoot%\System32\fc.exe" /b "%dir%\Direct.o" "%ref%\Direct.o" >nul || exit /b 1
"%SystemRoot%\System32\fc.exe" /b "%dir%\Compiler.s" "%ref%\Compiler.s" >nul || exit /b 1
exit /b 0
