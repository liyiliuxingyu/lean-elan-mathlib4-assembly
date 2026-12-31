@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "rc=1"
pushd "%~dp0" || exit /b 1
set "PATH=%SystemRoot%\System32"
call :reserve || goto done
echo Results in %out%
pushd "%out%" || goto done
goto work

:reserve
set "RANDOM="
set "attempt=0"
:again
set /a attempt+=1 >nul
if %attempt% gtr 48 exit /b 1
set "out=Elan-%RANDOM%-%RANDOM%"
mkdir "%out%" 2>nul && exit /b 0
if exist "%out%" goto again
exit /b 1

:check
"..\Windows\VerifyAssembly.exe" --batch --sum "%~1" >Digest.txt || exit /b 1
findstr.exe /l /x /c:"SHA-256 %~2" Digest.txt >nul || exit /b 1
exit /b 0

:one
"Bin\lean-elan-view.exe" build "..\Assembly\%1.s" "Objects\%1.o" >>Trace.txt || exit /b 1
"Bin\lean-elan-view.exe" dump "Objects\%1.o" "Export\%1.s" >>Trace.txt || exit /b 1
fc.exe /b "..\Assembly\%1.s" "Export\%1.s" >nul || exit /b 1
"Bin\lean-elan-view.exe" list "Objects\%1.o" "Listing\%1.txt" >>Trace.txt || exit /b 1
fc.exe /b "..\Listings\%1.txt" "Listing\%1.txt" >nul || exit /b 1
"..\Windows\VerifyAssembly.exe" --batch --sum "Objects\%1.o" >>ObjectSums.txt || exit /b 1
exit /b 0

:work
ver >System.txt
echo [1/5] Verify tools and rebuild both sets of assembly programs
mkdir Bin COFF ELF Objects Export Listing Inputs || goto finish
@BOOT@
echo PASS - rebuilt three Windows and three Linux tools.>Report.txt
echo [2/5] Reassemble @COUNT@ objects, export each one again and compare instruction listings
@OBJECTS@
fc.exe /b ObjectSums.txt ..\ObjectSums.txt >nul || goto finish
echo PASS - @COUNT@ objects, sources, listings and hashes.>>Report.txt
echo [3/5] Assemble and check @LIBS@ GNU archives
@LIBRARIES@
echo PASS - @LIBS@ GNU archives.>>Report.txt
echo [4/5] Check wrong order and output collisions
"Bin\lean-elfar.exe" ..\Headers\A054.s Unwanted.a Objects\0047.o Objects\0046.o >WrongOrder.txt 2>&1
if not "%errorlevel%"=="1" goto finish
if exist Unwanted.a goto finish
"Bin\lean-elan-view.exe" build ..\Assembly\0047.s Objects\0046.o >Occupied.txt 2>&1
if not "%errorlevel%"=="1" goto finish
call :check Objects\0046.o @FIRST@ || goto finish
echo PASS - changed order refused and occupied object preserved.>>Report.txt
@LINK@
set "rc=0"
:finish
if exist Report.txt type Report.txt
popd
:done
if not "%rc%"=="0" echo FAIL - see the first unsuccessful step and the new Elan directory.
if /i not "%~1"=="--batch" pause
popd
exit /b %rc%
