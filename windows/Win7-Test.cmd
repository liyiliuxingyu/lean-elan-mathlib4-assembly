@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "log=WinCheck-OS-%RANDOM%-%RANDOM%.txt"
if exist "%log%" goto nofile
ver >"%log%"
if errorlevel 1 goto nofile
>>"%log%" echo Architecture %PROCESSOR_ARCHITECTURE% %PROCESSOR_ARCHITEW6432%
"%~dp0WinCheck.exe" --batch >>"%log%" 2>&1
set "rc=%errorlevel%"
>>"%log%" echo WinCheck exit code %rc%
if "%rc%"=="0" call :programs >>"%log%" 2>&1
type "%log%"
echo.
echo Report in %log%
goto done
:nofile
echo Cannot create a report in this directory.
ver
"%~dp0WinCheck.exe" --batch
set "rc=%errorlevel%"
if "%rc%"=="0" call :programs
:done
if not "%rc%"=="0" echo Test failed. Extract the whole ZIP on Windows x64 and try a short path.
if /i not "%~1"=="--batch" pause
popd
exit /b %rc%

:programs
if not defined TEMP goto program_error
set "dir=%TEMP%\Lean-U64-%RANDOM%-%RANDOM%"
mkdir "%dir%" || goto program_error
"bin\lean.exe" --compile-u64-exe "examples\Mix.lean" "%dir%\Mix.exe" || goto program_error
"bin\lean.exe" --assemble-u64 "examples\Six.s" "%dir%\Six.o" || goto program_error
"%SystemRoot%\System32\fc.exe" /b "examples\Six.o" "%dir%\Six.o" >nul || goto program_error
"bin\lean.exe" --link-u64-o "%dir%\Six.o" "%dir%\Six.exe" || goto program_error
"%SystemRoot%\System32\fc.exe" /b "examples\Mix.exe" "%dir%\Mix.exe" >nul || goto program_error
"%SystemRoot%\System32\fc.exe" /b "examples\Six.exe" "%dir%\Six.exe" >nul || goto program_error
"bin\lean-pack.exe" --archive "examples\Images" "%dir%\images" || goto archive_error
"%SystemRoot%\System32\fc.exe" /b "examples\ImageExpected.a" "%dir%\images\libImages.a" >nul || goto archive_error
del /q "%dir%\images\libImages.a" || goto archive_error
rmdir "%dir%\images" || goto archive_error
echo PASS - image archive and symbol index
if not exist "examples\v5\" goto skip_graph
set "LEAN_PATH=examples\v5"
"bin\lean-v5-check.exe" "examples\v5\CacheImportRoot.olean" --closure --lean-path >"%dir%\closure.tsv" || goto graph_error
"%SystemRoot%\System32\fc.exe" /b "examples\v5\closure.tsv" "%dir%\closure.tsv" >nul || goto graph_error
"bin\lean-v5-check.exe" --library --lean-path <"examples\v5\modules.nul" >"%dir%\library.tsv" || goto graph_error
"%SystemRoot%\System32\fc.exe" /b "examples\v5\library.tsv" "%dir%\library.tsv" >nul || goto graph_error
echo PASS - v5 import closure and two library roots
"bin\lean-v5-check.exe" --pack-library --lean-path <"examples\v5\modules.nul" >"%dir%\graph.bin" || goto graph_error
set "LEAN_PATH="
"bin\lean-v5-check.exe" --packed-library <"%dir%\graph.bin" >"%dir%\packed.tsv" || goto graph_error
"%SystemRoot%\System32\fc.exe" /b "examples\v5\library.tsv" "%dir%\packed.tsv" >nul || goto graph_error
"bin\lean-v5-check.exe" --packed-library <"examples\v5\modules.nul" >"%dir%\invalid.tsv" 2>nul
if not "%errorlevel%"=="2" goto graph_error
for %%A in ("%dir%\invalid.tsv") do if not "%%~zA"=="0" goto graph_error
del /q "%dir%\closure.tsv" "%dir%\library.tsv" "%dir%\packed.tsv" "%dir%\graph.bin" "%dir%\invalid.tsv" || goto graph_error
echo PASS - v5 packed library without LEAN_PATH and invalid input
:skip_graph
del /q "%dir%\Mix.exe" "%dir%\Six.exe" "%dir%\Six.o" || goto program_error
rmdir "%dir%" || goto program_error
echo PASS - standalone UInt64 compiler and linker
"%~dp0LeanAsm.exe" --smoke
if errorlevel 1 goto editor_error
if not "%errorlevel%"=="0" goto editor_error
echo PASS - desktop assembly edit and link
exit /b 0
:graph_error
echo FAIL - v5 import graph or module list.
set "rc=1"
exit /b 1
:editor_error
echo FAIL - desktop assembly edit and link.
set "rc=1"
exit /b 1
:archive_error
echo FAIL - image archive or symbol index. Check the TEMP folder.
set "rc=1"
exit /b 1
:program_error
echo FAIL - standalone UInt64 compiler or linker. Check the TEMP folder.
set "rc=1"
exit /b 1
