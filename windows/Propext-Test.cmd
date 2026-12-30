@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "PATH=%SystemRoot%\System32"
set "LEAN_PATH=%CD%\Examples"
set "exe=Windows\lean-v5-check.exe"
set "root=Examples\ExtProof.olean"
set "out=Proof-%RANDOM%-%RANDOM%"
if exist "%out%" goto io
mkdir "%out%" || goto io
set "log=%out%\Report.txt"
echo LeanAsm 138 / offline proof check >"%log%"
echo Checking 12 theorems without an extra axiom...
call :all --explain Strict || goto bad
echo Checking the same proof terms with propext enabled...
call :all --with-propext Conditional || goto bad
call :named --explain ExtProof.refl 0 StrictRefl || goto bad
call :named --explain ExtProof.same 1 StrictSame || goto bad
call :named --with-propext ExtProof.refl 0 ConditionalRefl || goto bad
call :named --with-propext ExtProof.same 4 ConditionalSame || goto bad
call :named --with-propext ExtProof.mixed 1 OtherAxiom || goto bad
call :named --with-propext ExtProof.Pretend.shadow 1 Shadow || goto bad
fc.exe /b "%out%\ConditionalSame.err" "Expected\Notice.txt" >>"%log%" || goto bad
fc.exe /b "%out%\StrictSame.txt" "Expected\StrictSame.txt" >>"%log%" || goto bad
fc.exe /b "%out%\OtherAxiom.txt" "Expected\OtherAxiom.txt" >>"%log%" || goto bad
fc.exe /b "%out%\Shadow.txt" "Expected\Shadow.txt" >>"%log%" || goto bad
"%exe%" --pack-library --lean-path <"Expected\Modules.nul" >"%out%\Closure.bin" 2>>"%log%"
if not "%errorlevel%"=="0" goto bad
set "LEAN_PATH="
"%exe%" --with-propext --packed-library <"%out%\Closure.bin" >"%out%\Stream.tsv" 2>>"%log%"
if not "%errorlevel%"=="1" goto bad
fc.exe /b "%out%\Stream.tsv" "Expected\Stream.tsv" >>"%log%" || goto bad
set "LEAN_PATH=%CD%\Examples"
"%exe%" --with-propext Proof-Code\Plain\ExtProof.olean ExtProof.same --lean-path >"%out%\Plain.txt" 2>>"%log%"
if not "%errorlevel%"=="0" goto bad
fc.exe /b Proof-Code\With\ExtProof.c Proof-Code\Plain\ExtProof.c >>"%log%" || goto bad
fc.exe /b Proof-Code\With\ExtProof.olean Proof-Code\Plain\ExtProof.olean >>"%log%" || goto bad
fc.exe /b Proof-Code\With\ExtProof.olean.private Proof-Code\Plain\ExtProof.olean.private >nul
if not "%errorlevel%"=="1" goto bad
for %%P in (Windows Linux) do (
    fc.exe /b "Proof-Code\With\%%P\Direct.o" "Proof-Code\Plain\%%P\Direct.o" >>"%log%" || goto bad
    fc.exe /b "Proof-Code\With\%%P\Direct.o" "Proof-Code\With\%%P\Clang.o" >>"%log%" || goto bad
    fc.exe /b "Proof-Code\With\%%P\Direct.o" "Proof-Code\Plain\%%P\Clang.o" >>"%log%" || goto bad
)
Windows\lean-object.exe Proof-Code\With\Windows\Direct.o "%out%\Win.s" >>"%log%" 2>&1 || goto bad
Windows\lean-assemble.exe "%out%\Win.s" "%out%\Win.o" >>"%log%" 2>&1 || goto bad
fc.exe /b "%out%\Win.s" Proof-Code\With\Windows\Code.s >>"%log%" || goto bad
fc.exe /b "%out%\Win.o" Proof-Code\With\Windows\Direct.o >>"%log%" || goto bad
Windows\lean-elf.exe --recover Proof-Code\With\Linux\Direct.o "%out%\Linux.s" >>"%log%" 2>&1 || goto bad
Windows\lean-elf.exe "%out%\Linux.s" "%out%\Linux.o" >>"%log%" 2>&1 || goto bad
fc.exe /b "%out%\Linux.s" Proof-Code\With\Linux\Code.s >>"%log%" || goto bad
fc.exe /b "%out%\Linux.o" Proof-Code\With\Linux\Direct.o >>"%log%" || goto bad
echo PASS - altered private proof, same C and matching COFF and ELF objects.
echo PASS - altered private proof, same C and matching COFF and ELF objects. >>"%log%"
type "%out%\Conditional.tsv"
echo PASS - 3 strict, 6 conditional on propext, 3 unsupported.
echo PASS - 3 strict, 6 conditional on propext, 3 unsupported. >>"%log%"
echo PASS - direct and packed, 6 named queries, shadow and unrelated axiom refused.
echo PASS - direct and packed, 6 named queries, shadow and unrelated axiom refused. >>"%log%"
set "rc=0"
goto done

:all
"%exe%" %1 "%root%" --all --lean-path >"%out%\%2.tsv" 2>>"%log%"
if not "%errorlevel%"=="1" exit /b 1
fc.exe /b "%out%\%2.tsv" "Examples\%2.tsv" >>"%log%" || exit /b 1
type "%out%\%2.tsv" >>"%log%"
exit /b 0

:named
"%exe%" %1 "%root%" %2 --lean-path >"%out%\%4.txt" 2>"%out%\%4.err"
set "got=%errorlevel%"
echo %1 %2 exit %got% expected %3 >>"%log%"
if not "%got%"=="%3" exit /b 1
exit /b 0

:bad
echo FAIL - keep the report and files for inspection.
echo FAIL >>"%log%"
set "rc=1"
goto done
:io
echo Cannot create a fresh output directory.
popd
exit /b 1
:done
echo Results in "%CD%\%out%"
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%
