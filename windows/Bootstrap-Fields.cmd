@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "batch=1"
set "mode=full"
if not "%~2"=="" goto usage
if "%~1"=="" (
    set "batch="
    goto begin
)
if /i "%~1"=="--batch" goto begin
if /i "%~1"=="--all" goto begin
if /i "%~1"=="--tools" (
    set "mode=tools"
    goto begin
)
if /i "%~1"=="--check" (
    set "mode=check"
    goto begin
)
:usage
echo Build.cmd [--batch or --all or --tools or --check]
exit /b 1

:begin
pushd "%~dp0" || exit /b 1
set "PATH=%SystemRoot%\System32"
set "out=Boot-%RANDOM%-%RANDOM%"
mkdir "%out%" || goto failed
set "base=%CD%\%out%"
if not "%base:~122,1%"=="" (
    echo Choose a shorter extraction path. The rebuild tool allows 128 characters.
    goto failed
)
set "TEMP=%base%"
set "TMP=%base%"
set "HOME=%base%"
set "ELAN_HOME=%base%\Home"
set "LEAN_SYSROOT=%base%\Store"
set "LEAN_PATH="
set "LEAN_SRC_PATH="
set "LEAN_NUM_THREADS=1"
set "log=%out%\Build.log"
ver >"%log%" || goto failed
echo Rebuilding from .field64 on modern 64-bit Windows
echo Working in %out%. Progress goes to Build.log.
echo [1/4] Building the assembler, linker, checkers and rebuild tools...
set "tools=Seeds"
set "dest=%out%\First"
call :tools >>"%log%" 2>&1 || goto failed
echo [2/4] Repeating with the newly built tools...
set "tools=%dest%\bin"
set "dest=%out%\Second"
call :tools >>"%log%" 2>&1 || goto failed
call :compare >>"%log%" 2>&1 || goto failed
echo PASS - 46 objects and 10 programs in both generations.>"%out%\Tools.txt"
echo PASS - two seed programs reproduced. Nat.le_trans checked.>>"%out%\Tools.txt"
type "%out%\Tools.txt"
if "%mode%"=="tools" goto done
echo [3/4] Preparing isolated assembly inputs for Elan and Lean...
call :prepare >>"%log%" 2>&1 || goto failed
if "%mode%"=="check" goto check
echo Assembling 29 archives and 3 startup objects with the cross-platform tool...
call :libraries >>"%log%" 2>&1 || goto failed
echo Rebuilding Elan 4.2.4 from 785 assembly files...
"%out%\Elan\ElanRebuild.exe" --all >>"%log%" 2>&1 || goto failed
echo Rebuilding Lean and Lake from 12,326 assembly inputs...
"%out%\Lean\LeanRebuild.exe" --all >>"%log%" 2>&1 || goto failed
call :products >>"%log%" 2>&1 || goto failed
echo [4/4] Compiling new Lean code and checking the resulting proofs...
call :example >>"%log%" 2>&1 || goto failed
type "%out%\Tools.txt" >"%out%\MATCH.txt" || goto failed
echo PASS - 32 independent library inputs. All original SHA-256 values matched.>>"%out%\MATCH.txt"
echo PASS - 25 Lean and 179 Elan results matched the reference.>>"%out%\MATCH.txt"
echo PASS - Lean, Lake and Elan ran. Two proof terms, identical C and IR. Bad proof refused.>>"%out%\MATCH.txt"
type "%out%\MATCH.txt"
echo Lean programs in %lean%
echo Elan in %elan%
echo Lean example in %out%\Proof
goto done

:check
echo [4/4] Checking all assembly inputs without creating upstream programs...
"%out%\Elan\ElanRebuild.exe" --check >>"%log%" 2>&1 || goto failed
"%out%\Lean\LeanRebuild.exe" --check >>"%log%" 2>&1 || goto failed
echo PASS - both input checks completed.>"%out%\Checked.txt"
type "%out%\Checked.txt"

:done
echo Results in %out%
popd
if not defined batch pause
exit /b 0

:tools
mkdir "%dest%" || exit /b 1
mkdir "%dest%\obj" || exit /b 1
mkdir "%dest%\bin" || exit /b 1
set /a count=0 >nul
for /f "usebackq skip=1 tokens=1,2" %%A in ("OBJECTS.tsv") do (
    echo Assembling %%A
    "%tools%\lean-fields.exe" build "Sources\%%A.s" "%dest%\obj\%%A.o" || exit /b 1
    "%tools%\lean-fields.exe" dump "%dest%\obj\%%A.o" "%dest%\obj\%%A.s" || exit /b 1
    fc.exe /b "Sources\%%A.s" "%dest%\obj\%%A.s" >nul || exit /b 1
    set /a count+=1 >nul
)
if not "%count%"=="46" exit /b 1
call "Link-Tools.cmd" || exit /b 1
for /f "usebackq skip=1 tokens=1,2" %%A in ("OBJECTS.tsv") do (
    "%dest%\bin\VerifyAssembly.exe" --batch --sum "%dest%\obj\%%A.o" >"%out%\Digest.txt" || exit /b 1
    findstr.exe /l /x /c:"SHA-256 %%B" "%out%\Digest.txt" >nul || exit /b 1
)
for %%T in (lean-fields lean-link) do (
    fc.exe /b "Seeds\%%T.exe" "%dest%\bin\%%T.exe" >nul || exit /b 1
)
exit /b 0

:compare
for /f "usebackq skip=1 tokens=1" %%A in ("OBJECTS.tsv") do (
    fc.exe /b "%out%\First\obj\%%A.o" "%dest%\obj\%%A.o" >nul || exit /b 1
)
for %%T in (lean-assemble lean-object lean-link lean-fields VerifyAssembly lean-pack lean-v5-check LeanRebuild ElanRebuild lean-fieldlib) do (
    fc.exe /b "%out%\First\bin\%%T.exe" "%dest%\bin\%%T.exe" >nul || exit /b 1
)
"%dest%\bin\lean-v5-check.exe" --explain Example\Init\Prelude.olean Nat.le_trans || exit /b 1
exit /b 0

:copyinputs
if exist "%out%\%~1" exit /b 1
mkdir "%out%\%~1" || exit /b 1
robocopy.exe "Inputs\%~1-Rebuild" "%out%\%~1" /E /COPY:DAT /XJ /R:0 /W:0 /NFL /NDL /NJH /NJS /NP
if not "%errorlevel%"=="1" exit /b 1
if exist "%out%\%~1\%~1Rebuild.exe" exit /b 1
if exist "%out%\%~1\bin" exit /b 1
for /d %%D in ("%out%\%~1\Run-*") do exit /b 1
mkdir "%out%\%~1\bin" || exit /b 1
copy /b "%dest%\bin\%~1Rebuild.exe" "%out%\%~1\%~1Rebuild.exe" >nul || exit /b 1
fc.exe /b "%dest%\bin\%~1Rebuild.exe" "%out%\%~1\%~1Rebuild.exe" >nul || exit /b 1
copy /b "%dest%\bin\lean-pack.exe" "%out%\%~1\bin\lean-pack.exe" >nul || exit /b 1
fc.exe /b "%dest%\bin\lean-pack.exe" "%out%\%~1\bin\lean-pack.exe" >nul || exit /b 1
exit /b 0

:prepare
call :copyinputs Elan || exit /b 1
for %%T in (lean-object lean-assemble) do (
    copy /b "%dest%\bin\%%T.exe" "%out%\Elan\bin\%%T.exe" >nul || exit /b 1
    fc.exe /b "%dest%\bin\%%T.exe" "%out%\Elan\bin\%%T.exe" >nul || exit /b 1
)
call :copyinputs Lean || exit /b 1
exit /b 0

:libraries
mkdir "%out%\Libraries" || exit /b 1
set /a count=0 >nul
for /f "usebackq tokens=1,2,3" %%A in ("Libraries.txt") do (
    echo Building %%C
    "%dest%\bin\lean-fieldlib.exe" archive %%A %%B "%out%\Lean\Link-Sources\%%C.s" "%out%\Libraries\%%C" || exit /b 1
    "%dest%\bin\VerifyAssembly.exe" --batch --sum "%out%\Libraries\%%C" >"%out%\Digest.txt" || exit /b 1
    findstr.exe /l /x /c:"SHA-256 %%B" "%out%\Digest.txt" >nul || exit /b 1
    set /a count+=1 >nul
)
if not "%count%"=="32" exit /b 1
exit /b 0

:products
set "lean="
set "elan="
for /d %%D in ("%out%\Lean\Run-*") do (
    if defined lean exit /b 1
    set "lean=%%D"
)
for /d %%D in ("%out%\Elan\Run-*") do (
    if defined elan exit /b 1
    set "elan=%%D"
)
if not defined lean exit /b 1
if not defined elan exit /b 1
fc.exe /b "Expected\Lean.txt" "%lean%\MATCH.txt" >nul || exit /b 1
fc.exe /b "Expected\Elan.txt" "%elan%\MATCH.txt" >nul || exit /b 1
"%lean%\lean.exe" --version >"%out%\Lean.txt" || exit /b 1
if exist "%lean%\lake.exe" exit /b 1
copy /b "%lean%\LakeMain.exe" "%lean%\lake.exe" >nul || exit /b 1
fc.exe /b "%lean%\LakeMain.exe" "%lean%\lake.exe" >nul || exit /b 1
"%lean%\lake.exe" --version >"%out%\Lake.txt" || exit /b 1
"%elan%\elan.exe" --version >"%out%\Elan.txt" || exit /b 1
for %%T in (Lean Lake Elan) do (
    type "%out%\%%T.txt"
    fc.exe /b "Expected\%%T-version.txt" "%out%\%%T.txt" >nul || exit /b 1
)
exit /b 0

:example
mkdir "%out%\Proof" || exit /b 1
for %%F in (Rebuilt.lean Wrong.lean) do (
    copy /b "Example\%%F" "%out%\Proof\%%F" >nul || exit /b 1
)
set "LEAN_PATH=%CD%\Example"
set "compiler=%CD%\%lean%\lean.exe"
set "checker=%CD%\%dest%\bin\lean-v5-check.exe"
pushd "%out%\Proof" || exit /b 1
call :compile
set "result=%errorlevel%"
popd
if not "%result%"=="0" exit /b 1
fc.exe /b Expected\Rebuilt.c "%out%\Proof\Rebuilt.c" >nul || exit /b 1
fc.exe /b Expected\Proofs.tsv "%out%\Proof\Proofs.tsv" >nul || exit /b 1
mkdir "%out%\Alternate" || exit /b 1
copy /b "Example\Alternate.lean" "%out%\Alternate\Rebuilt.lean" >nul || exit /b 1
pushd "%out%\Alternate" || exit /b 1
call :positive
set "result=%errorlevel%"
popd
if not "%result%"=="0" exit /b 1
for %%F in (Proofs.tsv Rebuilt.c Rebuilt.ir Rebuilt.olean) do (
    fc.exe /b "%out%\Proof\%%F" "%out%\Alternate\%%F" >nul || exit /b 1
)
fc.exe /b "%out%\Proof\Rebuilt.olean.private" "%out%\Alternate\Rebuilt.olean.private" >nul
if not "%errorlevel%"=="1" exit /b 1
fc.exe /b "%out%\Proof\Rebuilt.olean.server" "%out%\Alternate\Rebuilt.olean.server" >nul
if not "%errorlevel%"=="1" exit /b 1
echo PASS - private and server shards changed. Public module, C and IR matched.
exit /b 0

:positive
"%compiler%" -j1 -o Rebuilt.olean -c Rebuilt.c Rebuilt.lean || exit /b 1
"%checker%" --explain Rebuilt.olean --all --lean-path >Proofs.tsv || exit /b 1
type Proofs.tsv
"%checker%" --explain Rebuilt.olean Rebuilt.order --lean-path || exit /b 1
exit /b 0

:compile
call :positive || exit /b 1
"%compiler%" -j1 -o Wrong.olean -c Wrong.c Wrong.lean >Wrong.log 2>&1
if not "%errorlevel%"=="1" exit /b 1
findstr.exe /l /c:"type mismatch" Wrong.log >nul || exit /b 1
if exist Wrong.c exit /b 1
if exist Wrong.olean exit /b 1
exit /b 0

:failed
echo FAIL - check the input package, path length, free disk space and %log%
popd
if not defined batch pause
exit /b 1
