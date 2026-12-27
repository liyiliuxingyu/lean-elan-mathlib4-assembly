@echo off
setlocal DisableDelayedExpansion
set "rc=2"
if "%~1"=="" goto usage
if not "%~2"=="" if /i not "%~2"=="--batch" goto usage
if not "%~3"=="" goto usage
set "src=%~f1"
set "kind=%~x1"
if /i not "%kind%"==".lean" if /i not "%kind%"==".o" if /i not "%kind%"==".s" goto usage
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
if /i "%kind%"==".o" (
    "bin\lean.exe" --disassemble-u64-o "%src%" >nul || goto failed
)
set "RANDOM="
set "tries=32"
:reserve
set "d=UInt64-%RANDOM%-%RANDOM%"
mkdir "%d%" 2>nul && goto reserved
if not exist "%d%" goto failed
set /a tries-=1 >nul
if %tries% gtr 0 goto reserve
goto failed
:reserved
if /i "%kind%"==".o" goto link
if /i "%kind%"==".s" goto assemble
"bin\lean.exe" --compile-u64-o "%src%" "%d%\Program.o" || goto empty
goto object
:assemble
"bin\lean.exe" --assemble-u64 "%src%" "%d%\Program.o" || goto empty
:object
set "src=%d%\Program.o"
:link
"bin\lean.exe" --disassemble-u64-o "%src%" >"%d%\Program.s" || goto failed
"bin\lean.exe" --link-u64-o "%src%" "%d%\Program.exe" || goto failed
echo Created %d%\Program.s and %d%\Program.exe
echo For a trusted program, run it with the decimal arguments of the last definition.
set "rc=0"
goto done
:empty
rmdir "%d%" 2>nul
:failed
echo Build failed. Use a supported UInt64 definition, object or canonical assembly.
echo Check the file and use a writable folder.
set "rc=1"
:done
popd
goto finish
:usage
echo Drop a trusted UInt64 .lean, .o or .s file on Build-UInt64.cmd.
echo Try examples\Mix.lean and run the resulting Program.exe with 7 2.
:finish
if /i not "%~2"=="--batch" pause
exit /b %rc%
