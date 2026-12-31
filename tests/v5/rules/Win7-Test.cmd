@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "errorlevel="
set "rc=1"
call :reserve || goto done
set "TEMP=%CD%\%out%"
set "TMP=%TEMP%"
set "LEAN_PATH=%CD%\Examples"
set "view=Windows\lean-fieldview.exe"
set "check=%out%\lean-v5-rules.exe"
ver >"%out%\Report.txt"
echo Results in "%CD%\%out%"
mkdir "%out%\COFF" || goto done
mkdir "%out%\ELF" || goto done
echo [1/8] Assemble 34 Windows objects and link the proof checker
call :check "%view%" @Windows/lean-fieldview.exe@ || goto done
call :check "Windows\lean-link.exe" @Windows/lean-link.exe@ || goto done
call :check "Windows\lean-link-elf.exe" @Windows/lean-link-elf.exe@ || goto done
call :check "Windows\lean-v5-records.exe" @Windows/lean-v5-records.exe@ || goto done
@COFF@
"Windows\lean-link.exe" --expect @PE@ win_start "%check%" @WIN-OBJECTS@ || goto done
call :check "%check%" @PE@ || goto done
echo PASS - rebuilt and verified the new Windows checker.>>"%out%\Report.txt"
echo [2/8] Assemble 33 Linux objects and link the static ELF checker
@ELF@
"Windows\lean-link-elf.exe" --archive-expect @ARCHIVE@ "%out%\Runtime.a" @MEMBERS@ || goto done
"Windows\lean-link-elf.exe" --expect @ELF-SHA@ _start "%out%\lean-v5-rules" @DIRECT@ "%out%\Runtime.a" || goto done
call :check "%out%\lean-v5-rules" @ELF-SHA@ || goto done
echo PASS - rebuilt the Linux checker and verified every byte.>>"%out%\Report.txt"
echo [3/8] Compare recursor checks before and after the extension
"Windows\lean-v5-records.exe" --explain Examples\Rules.olean --all --lean-path >"%out%\Old.tsv"
if not "%errorlevel%"=="1" goto done
fc.exe /b "Examples\Old.tsv" "%out%\Old.tsv" >nul || goto done
"%check%" --explain Examples\Rules.olean --all --lean-path >"%out%\New.tsv" || goto done
fc.exe /b "Examples\New.tsv" "%out%\New.tsv" >nul || goto done
"%check%" --explain Examples\Rules.olean Rules.last --lean-path || goto done
echo PASS - strict checks increased from five to 23 in this example.>>"%out%\Report.txt"
echo [4/8] Compare mapped and packed library reports
"%check%" --explain --library --lean-path <Examples\Root.nul >"%out%\Mapped.tsv" || goto done
"%check%" --pack-library --lean-path <Examples\Root.nul >"%out%\Module.bin" || goto done
set "LEAN_PATH="
"%check%" --explain --packed-library <"%out%\Module.bin" >"%out%\Packed.tsv" || goto done
fc.exe /b "%out%\Mapped.tsv" "%out%\Packed.tsv" >nul || goto done
fc.exe /b "Examples\Mapped.tsv" "%out%\Mapped.tsv" >nul || goto done
echo PASS - packed and mapped inputs agree.>>"%out%\Report.txt"
echo [5/8] Check the effect of swapping the last two arguments of the recursor rule
set "LEAN_PATH=%CD%\Swapped;%CD%\Examples"
"%check%" --explain Examples\Rules.olean --all --lean-path >"%out%\Swapped.tsv"
if not "%errorlevel%"=="1" goto done
fc.exe /b "Swapped\Expected.tsv" "%out%\Swapped.tsv" >nul || goto done
echo PASS - inconsistent recursor marked unsupported.>>"%out%\Report.txt"
echo [6/8] Reject a proof using field 14 instead of field 15
set "LEAN_PATH=%CD%\Examples"
"%check%" --explain Invalid\Rules.olean --all --lean-path >"%out%\Invalid.tsv"
if not "%errorlevel%"=="1" goto done
fc.exe /b "Invalid\Expected.tsv" "%out%\Invalid.tsv" >nul || goto done
echo PASS - incorrect proof rejected by the kernel.>>"%out%\Report.txt"
echo [7/8] Compare strict and explicitly conditional checks
"%check%" --explain Examples\ExtProof.olean --all --lean-path >"%out%\Strict.tsv"
if not "%errorlevel%"=="1" goto done
fc.exe /b "Examples\Strict.tsv" "%out%\Strict.tsv" >nul || goto done
"%check%" --with-propext Examples\ExtProof.olean --all --lean-path >"%out%\Conditional.tsv"
if not "%errorlevel%"=="1" goto done
fc.exe /b "Examples\Conditional.tsv" "%out%\Conditional.tsv" >nul || goto done
echo PASS - three strict, six conditional and three unsupported.>>"%out%\Report.txt"
echo [8/8] Check the separate propext exit status
"%check%" --with-propext Examples\ExtProof.olean ExtProof.same --lean-path 2>"%out%\Notice.txt"
if not "%errorlevel%"=="4" goto done
fc.exe /b "Examples\Notice.txt" "%out%\Notice.txt" >nul || goto done
echo PASS - conditional result kept separate with exit code 4.>>"%out%\Report.txt"
set "rc=0"
:done
if defined out if exist "%out%\Report.txt" type "%out%\Report.txt"
if not "%rc%"=="0" echo FAIL - see the first unsuccessful step.
if /i not "%~1"=="--batch" pause
popd
exit /b %rc%

:check
"Windows\VerifyAssembly.exe" --batch --sum "%~1" >"%out%\Digest.txt" || exit /b 1
findstr.exe /l /x /c:"SHA-256 %~2" "%out%\Digest.txt" >nul || exit /b 1
exit /b 0

:reserve
set "RANDOM="
set "attempt=0"
:again
set /a attempt+=1 >nul
if %attempt% gtr 48 exit /b 1
set "out=Check-%RANDOM%-%RANDOM%"
mkdir "%out%" 2>nul && exit /b 0
if exist "%out%" goto again
exit /b 1
