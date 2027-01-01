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
set "check=%out%\lean-v5-depth.exe"
ver >"%out%\Report.txt"
echo Results in "%CD%\%out%"
mkdir "%out%\COFF" || goto done
mkdir "%out%\ELF" || goto done
echo [1/10] Assemble 35 Windows objects and link the proof checker
call :check "%view%" @Windows/lean-fieldview.exe@ || goto done
call :check "Windows\lean-link.exe" @Windows/lean-link.exe@ || goto done
call :check "Windows\lean-link-elf.exe" @Windows/lean-link-elf.exe@ || goto done
call :check "Windows\lean-v5-defaults.exe" @Windows/lean-v5-defaults.exe@ || goto done
@COFF@
"Windows\lean-link.exe" --expect @PE@ win_start "%check%" @WIN-OBJECTS@ || goto done
call :check "%check%" @PE@ || goto done
echo PASS - rebuilt and verified the new Windows checker.>>"%out%\Report.txt"
echo [2/10] Assemble 34 Linux objects and link the static ELF checker
@ELF@
"Windows\lean-link-elf.exe" --archive-expect @ARCHIVE@ "%out%\Runtime.a" @MEMBERS@ || goto done
"Windows\lean-link-elf.exe" --expect @ELF-SHA@ _start "%out%\lean-v5-depth" @DIRECT@ "%out%\Runtime.a" || goto done
call :check "%out%\lean-v5-depth" @ELF-SHA@ || goto done
echo PASS - rebuilt the Linux checker and verified every byte.>>"%out%\Report.txt"
echo [3/10] Compare the old and new depth limits
"Windows\lean-v5-defaults.exe" --explain Examples\Depth.olean --all --lean-path >"%out%\Old.tsv"
if not "%errorlevel%"=="1" goto done
fc.exe /b Examples\Old.tsv "%out%\Old.tsv" >nul || goto done
"%check%" --explain Examples\Depth.olean --all --lean-path >"%out%\New.tsv"
if not "%errorlevel%"=="1" goto done
fc.exe /b Examples\New.tsv "%out%\New.tsv" >nul || goto done
echo PASS - 28 checked, eight limits, no rejected original proofs.>>"%out%\Report.txt"
echo [4/10] Compare mapped and packed inputs including limit reports
"%check%" --explain --library --lean-path <Examples\Root.nul >"%out%\Mapped.tsv"
if not "%errorlevel%"=="1" goto done
"%check%" --pack-library --lean-path <Examples\Root.nul >"%out%\Module.bin" || goto done
set "LEAN_PATH="
"%check%" --explain --packed-library <"%out%\Module.bin" >"%out%\Packed.tsv"
if not "%errorlevel%"=="1" goto done
fc.exe /b "%out%\Mapped.tsv" "%out%\Packed.tsv" >nul || goto done
fc.exe /b Examples\Mapped.tsv "%out%\Mapped.tsv" >nul || goto done
echo PASS - packed and mapped inputs agree.>>"%out%\Report.txt"
set "LEAN_PATH=%CD%\Examples"
echo [5/10] Check named proofs and expanded type depth
for %%N in (bind77 bind78 bind207 proof150 share7) do (
  "%check%" --explain Examples\Depth.olean Depth.%%N --lean-path || goto done
)
"%check%" --explain Examples\Depth.olean Depth.bind208 --lean-path >"%out%\LimitType.tsv" 2>"%out%\LimitType.txt"
if not "%errorlevel%"=="1" goto done
fc.exe /b Examples\LimitType.tsv "%out%\LimitType.tsv" >nul || goto done
fc.exe /b Examples\Limit.txt "%out%\LimitType.txt" >nul || goto done
"%check%" --explain Examples\Depth.olean Depth.proof212 --lean-path >"%out%\Limit.tsv" 2>"%out%\Limit.txt"
if not "%errorlevel%"=="1" goto done
fc.exe /b Examples\Limit.tsv "%out%\Limit.tsv" >nul || goto done
fc.exe /b Examples\Limit.txt "%out%\Limit.txt" >nul || goto done
echo PASS - named results distinguish proof limits and type limits.>>"%out%\Report.txt"
echo [6/10] Test 67 native depth and graph boundaries
call :check "Windows\depth-edges.exe" @Windows/depth-edges.exe@ || goto done
"Windows\depth-edges.exe" || goto done
echo PASS - 67 depth walk checks.>>"%out%\Report.txt"
echo [7/10] Check a proof with a different declared type
"%check%" --explain Signature\Depth.olean --all --lean-path >"%out%\Signature.tsv"
if not "%errorlevel%"=="1" goto done
fc.exe /b Signature\Expected.tsv "%out%\Signature.tsv" >nul || goto done
echo PASS - the substituted proof was rejected.>>"%out%\Report.txt"
echo [8/10] Check a shared local variable under the wrong binder
"%check%" --explain Invalid\Depth.olean --all --lean-path >"%out%\Invalid.tsv"
if not "%errorlevel%"=="1" goto done
fc.exe /b Invalid\Expected.tsv "%out%\Invalid.tsv" >nul || goto done
echo PASS - three proof errors detected in the shared body.>>"%out%\Report.txt"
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
