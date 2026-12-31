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
set "check=%out%\lean-v5-defaults.exe"
ver >"%out%\Report.txt"
echo Results in "%CD%\%out%"
mkdir "%out%\COFF" || goto done
mkdir "%out%\ELF" || goto done
echo [1/10] Assemble 35 Windows objects and link the proof checker
call :check "%view%" @Windows/lean-fieldview.exe@ || goto done
call :check "Windows\lean-link.exe" @Windows/lean-link.exe@ || goto done
call :check "Windows\lean-link-elf.exe" @Windows/lean-link-elf.exe@ || goto done
call :check "Windows\lean-v5-rules.exe" @Windows/lean-v5-rules.exe@ || goto done
@COFF@
"Windows\lean-link.exe" --expect @PE@ win_start "%check%" @WIN-OBJECTS@ || goto done
call :check "%check%" @PE@ || goto done
echo PASS - rebuilt and verified the new Windows checker.>>"%out%\Report.txt"
echo [2/10] Assemble 34 Linux objects and link the static ELF checker
@ELF@
"Windows\lean-link-elf.exe" --archive-expect @ARCHIVE@ "%out%\Runtime.a" @MEMBERS@ || goto done
"Windows\lean-link-elf.exe" --expect @ELF-SHA@ _start "%out%\lean-v5-defaults" @DIRECT@ "%out%\Runtime.a" || goto done
call :check "%out%\lean-v5-defaults" @ELF-SHA@ || goto done
echo PASS - rebuilt the Linux checker and verified every byte.>>"%out%\Report.txt"
echo [3/10] Compare default annotations before and after the extension
"Windows\lean-v5-rules.exe" --explain Examples\Default.olean --all --lean-path >"%out%\Old.tsv"
if not "%errorlevel%"=="1" goto done
fc.exe /b "Examples\Old.tsv" "%out%\Old.tsv" >nul || goto done
"%check%" --explain Examples\Default.olean --all --lean-path >"%out%\New.tsv" || goto done
fc.exe /b "Examples\New.tsv" "%out%\New.tsv" >nul || goto done
"%check%" --explain Examples\Default.olean Default.remember --lean-path || goto done
echo PASS - strict checks increased from two to 21 using pinned Prelude data.>>"%out%\Report.txt"
echo [4/10] Compare mapped and packed library reports
"%check%" --explain --library --lean-path <Examples\Root.nul >"%out%\Mapped.tsv" || goto done
"%check%" --pack-library --lean-path <Examples\Root.nul >"%out%\Module.bin" || goto done
set "LEAN_PATH="
"%check%" --explain --packed-library <"%out%\Module.bin" >"%out%\Packed.tsv" || goto done
fc.exe /b "%out%\Mapped.tsv" "%out%\Packed.tsv" >nul || goto done
fc.exe /b "Examples\Mapped.tsv" "%out%\Mapped.tsv" >nul || goto done
echo PASS - packed and mapped inputs agree.>>"%out%\Report.txt"
echo [5/10] Check altered autoParam body
mkdir "%out%\Domain\Init" || goto done
copy /b "Domain\Init\Tactics.olean" "%out%\Domain\Init\Tactics.olean" >nul || goto done
copy /b "Domain\Init\Tactics.olean.server" "%out%\Domain\Init\Tactics.olean.server" >nul || goto done
copy /b "Domain\Init\Tactics.olean.private" "%out%\Domain\Init\Tactics.olean.private" >nul || goto done
copy /b "Examples\Init\Prelude.olean" "%out%\Domain\Init\Prelude.olean" >nul || goto done
copy /b "Examples\Init\Prelude.olean.server" "%out%\Domain\Init\Prelude.olean.server" >nul || goto done
copy /b "Examples\Init\Prelude.olean.private" "%out%\Domain\Init\Prelude.olean.private" >nul || goto done
copy /b "Examples\Init\Coe.olean" "%out%\Domain\Init\Coe.olean" >nul || goto done
copy /b "Examples\Init\Coe.olean.server" "%out%\Domain\Init\Coe.olean.server" >nul || goto done
copy /b "Examples\Init\Coe.olean.private" "%out%\Domain\Init\Coe.olean.private" >nul || goto done
copy /b "Examples\Init\Notation.olean" "%out%\Domain\Init\Notation.olean" >nul || goto done
copy /b "Examples\Init\Notation.olean.server" "%out%\Domain\Init\Notation.olean.server" >nul || goto done
copy /b "Examples\Init\Notation.olean.private" "%out%\Domain\Init\Notation.olean.private" >nul || goto done
set "LEAN_PATH=%CD%\%out%\Domain"
"%check%" --explain Examples\Default.olean --all --lean-path >"%out%\Domain.tsv"
if not "%errorlevel%"=="1" goto done
fc.exe /b "Domain\Expected.tsv" "%out%\Domain.tsv" >nul || goto done
echo PASS - only two independent results survive a changed annotation.>>"%out%\Report.txt"
echo [6/10] Check an open term in place of syntax
set "LEAN_PATH=%CD%\Examples"
"%check%" --explain Data\Default.olean --all --lean-path >"%out%\Data.tsv"
if not "%errorlevel%"=="1" goto done
fc.exe /b "Data\Expected.tsv" "%out%\Data.tsv" >nul || goto done
echo PASS - three uses of the malformed syntax were not accepted.>>"%out%\Report.txt"
echo [7/10] Check autoParam with the wrong universe
set "LEAN_PATH=%CD%\Examples"
"%check%" --explain Universe\Default.olean --all --lean-path >"%out%\Universe.tsv"
if not "%errorlevel%"=="1" goto done
fc.exe /b "Universe\Expected.tsv" "%out%\Universe.tsv" >nul || goto done
echo PASS - wrong argument universe rejected by the kernel.>>"%out%\Report.txt"
echo [8/10] Check the other equality in a chain
set "LEAN_PATH=%CD%\Examples"
"%check%" --explain Invalid\Default.olean --all --lean-path >"%out%\Invalid.tsv"
if not "%errorlevel%"=="1" goto done
fc.exe /b "Invalid\Expected.tsv" "%out%\Invalid.tsv" >nul || goto done
echo PASS - incorrect proof rejected by the kernel.>>"%out%\Report.txt"
echo [9/10] Compare strict and explicitly conditional checks
"%check%" --explain Examples\ExtProof.olean --all --lean-path >"%out%\Strict.tsv"
if not "%errorlevel%"=="1" goto done
fc.exe /b "Examples\Strict.tsv" "%out%\Strict.tsv" >nul || goto done
"%check%" --with-propext Examples\ExtProof.olean --all --lean-path >"%out%\Conditional.tsv"
if not "%errorlevel%"=="1" goto done
fc.exe /b "Examples\Conditional.tsv" "%out%\Conditional.tsv" >nul || goto done
echo PASS - three strict, six conditional and three unsupported.>>"%out%\Report.txt"
echo [10/10] Check the separate propext exit status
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
