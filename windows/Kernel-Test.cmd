@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "batch="
if /i "%~1"=="--batch" set "batch=1"
pushd "%~dp0" || exit /b 1
set "PATH=%SystemRoot%\System32"
set "out=Kernel-%RANDOM%-%RANDOM%"
mkdir "%out%" || goto failed
set "LEAN_PATH=examples"
set "nat=examples\Init\Data\Nat\Basic.olean"
set "exe=Windows\lean-v5-check.exe"
ver >"%out%\Report.txt" || goto failed
echo Checking native x64 type inference on the same Lean 4.39 modules.
call :reports Windows\previous.exe prior 0 || goto failed
call :reports Windows\lean-v5-check.exe current 0 || goto failed
for %%N in (Nat.succ_le_succ Nat.le_trans Nat.le_antisymm Nat.lt_trans Nat.eq_of_beq_eq_true Nat.pow_pos Nat.sub_lt List.hasDecEq.go Char.ofNat._proof_1) do (
    echo Checking %%N
    "%exe%" --explain examples\Init\Prelude.olean %%N --lean-path || goto failed
    echo checked %%N>>"%out%\Report.txt"
)
"%exe%" --explain examples\History.olean History.eliminate --lean-path || goto failed
for %%N in (Nat.succ_add Nat.add_comm Nat.add_assoc Nat.sub_self Nat.zero_mul Nat.succ_lt_succ Nat.le_of_not_lt Nat.add_left_comm Nat.add_right_comm Nat.zero_sub Nat.succ_mul Nat.mul_comm Nat.beq.eq_def Nat.add_one_mul Nat.le_of_sub_le_sub_right) do (
    echo Checking %%N
    "%exe%" --explain "%nat%" %%N --lean-path || goto failed
    echo checked %%N>>"%out%\Report.txt"
)
Windows\previous.exe --explain "%nat%" Nat.succ_mul --lean-path >"%out%\prior-limit.tsv" 2>"%out%\prior-limit.err"
if not "%errorlevel%"=="1" goto failed
findstr.exe /l /c:"kernel-limit" "%out%\prior-limit.tsv" >nul || goto failed
"%exe%" --explain "%nat%" Nat.sub_le_sub_iff_right --lean-path >"%out%\limit.tsv" 2>"%out%\limit.err"
if not "%errorlevel%"=="1" goto failed
findstr.exe /l /c:"kernel-limit" "%out%\limit.tsv" >nul || goto failed
"%exe%" --explain --library --lean-path <modules.nul >"%out%\files.tsv" 2>"%out%\files.err"
if not "%errorlevel%"=="1" goto failed
fc.exe /b reports\library.tsv "%out%\files.tsv" >nul || goto failed
"%exe%" --pack-library --lean-path <modules.nul >"%out%\modules.bin" || goto failed
set "LEAN_PATH="
"%exe%" --explain --packed-library <"%out%\modules.bin" >"%out%\stream.tsv" 2>"%out%\stream.err"
if not "%errorlevel%"=="1" goto failed
fc.exe /b "%out%\files.tsv" "%out%\stream.tsv" >nul || goto failed
"%exe%" --explain --packed-library <modules.nul >"%out%\bad.tsv" 2>"%out%\bad.err"
if "%errorlevel%"=="0" goto failed
for %%F in ("%out%\files.err" "%out%\stream.err" "%out%\bad.tsv") do if not "%%~zF"=="0" goto failed
echo PASS - Prelude 109 to 111 of 164. Nat.Basic 180 to 185 of 356. History 15 of 15. Collisions 201 of 201.>>"%out%\Report.txt"
echo PASS - restored import graph, identical file and stream reports, invalid input refused.>>"%out%\Report.txt"
type "%out%\Report.txt"
echo Results in %out%
popd
if not defined batch pause
exit /b 0

:reports
"%~1" --explain examples\Init\Prelude.olean --all --lean-path >"%out%\%~2-prelude.tsv" 2>"%out%\%~2-prelude.err"
if not "%errorlevel%"=="1" exit /b 1
fc.exe /b "reports\%~2-prelude.tsv" "%out%\%~2-prelude.tsv" >nul || exit /b 1
for %%F in ("%out%\%~2-prelude.err") do if not "%%~zF"=="0" exit /b 1
"%~1" --explain examples\Init\Data\Nat\Basic.olean --all --lean-path >"%out%\%~2-nat.tsv" 2>"%out%\%~2-nat.err"
if not "%errorlevel%"=="1" exit /b 1
fc.exe /b "reports\%~2-nat.tsv" "%out%\%~2-nat.tsv" >nul || exit /b 1
for %%F in ("%out%\%~2-nat.err") do if not "%%~zF"=="0" exit /b 1
"%~1" --explain examples\History.olean --all --lean-path >"%out%\%~2-history.tsv" 2>"%out%\%~2-history.err"
if not "%errorlevel%"=="%~3" exit /b 1
fc.exe /b "reports\%~2-history.tsv" "%out%\%~2-history.tsv" >nul || exit /b 1
for %%F in ("%out%\%~2-history.err") do if not "%%~zF"=="0" exit /b 1
"%~1" --explain examples\Collisions.olean --all --lean-path >"%out%\%~2-cases.tsv" 2>"%out%\%~2-cases.err"
if not "%errorlevel%"=="0" exit /b 1
fc.exe /b "reports\%~2-cases.tsv" "%out%\%~2-cases.tsv" >nul || exit /b 1
for %%F in ("%out%\%~2-cases.err") do if not "%%~zF"=="0" exit /b 1
echo %~2 reports matched>>"%out%\Report.txt"
exit /b 0

:failed
echo FAIL - check the program, reference reports, cache files and available space.
echo Any new results are in %out%
popd
if not defined batch pause
exit /b 1
