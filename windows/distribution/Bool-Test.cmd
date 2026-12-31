@echo off
rem SPDX-License-Identifier: Apache-2.0
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PATH=%SystemRoot%\System32"
set "rc=1"
set "dest=Bool-%RANDOM%-%RANDOM%"
set "ref=LeanAsm-Xor3"
set "mods=%ref%"
if not "%~2"=="" set "mods=%~2"
set "obj=LeanAsm-Fixed\Windows\lean-object-elf.exe"
set "asm=LeanAsm-Fixed\Windows\lean-assemble-elf.exe"
set "link=LeanAsm-ELF-Build\Windows"
mkdir "%dest%" || goto done
echo Results in "%CD%\%dest%"
call :make Windows d340a77157a120e62540116615d275c8a62b924072b7873532d4ea5703597b4c b4a275fd25668306d003b5dc092fba2ff14f1886b995255c69a1638b6be6cec7 || goto done
call :make Linux 43a054aa97f1e3e694d40bb3df1cf057a7dffadd214ee3b04ebc420c9e8dd850 628f2fe83cb243c3cdb6ed982fe13bddf5ac8d6efdd85176b35a0f21fdaefc03 || goto done
"%link%\lean-link.exe" --expect 72f9857f084dc19751a0b93b0d376d3b532dbca7ee0942eabae059d28b9ba345 win_start "%dest%\Xor3.exe" "%dest%\Windows.o" || goto done
"%link%\lean-link-elf.exe" --expect 652a0c4a67eeb4c67c4695f19cb45a6ff50089da97905120fcdaa58340bd81e4 _start "%dest%\xor3" "%dest%\Linux.o" || goto done
"%dest%\Xor3.exe"
set "mask=%errorlevel%"
echo Native truth table mask = %mask%
if not "%mask%"=="150" goto done
LeanAsm-216\Windows\Lean216.exe --batch Bool\Inputs.txt >"%dest%\Answers.txt" || goto done
fc.exe /b Bool\Expected.txt "%dest%\Answers.txt" >nul || goto done
echo PASS - extracted both 36-byte functions, Windows mask 150 and eight independent answers.
set "rc=0"
:done
if not "%rc%"=="0" echo FAIL - keep the Bool folder and the generated files for review.
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:make
set "file=%dest%\%~1"
set "src=%ref%\%~1"
for %%F in (Direct ViaText Again) do (
    fc.exe /b "%mods%\%~1\Module.o" "%src%\%%F.o" >nul || exit /b 1
)
"%obj%" --image "%mods%\%~1\Module.o" "%file%-Module.s" || exit /b 1
fc.exe /b "%file%-Module.s" "%src%\Recovered.s" >nul || exit /b 1
fc.exe /b "%file%-Module.s" "LeanAsm-Fixed\Sample\%~1\src\Mathlib.Data.Bool.Basic.s" >nul || exit /b 1
"%asm%" --expect %~2 "%file%-Module.s" "%file%-Again.o" || exit /b 1
fc.exe /b "%file%-Again.o" "%src%\Module.o" >nul || exit /b 1
rem Only use instruction rows in the just-recovered, verified listing.
rem The two columns map file offsets. All relative jumps stay within the function.
(for /f "usebackq tokens=1,2" %%A in ("Bool\%~1.tsv") do (
    for /f "tokens=1,*" %%C in ('findstr.exe /b /r /c:"%%A[	 ][a-z]" "%file%-Module.s"') do echo %%B	%%D
)) >"%file%-Body.inc"
copy /b "Bool\%~1-Start.inc"+"%file%-Body.inc"+"Bool\%~1-End.inc" "%file%.s" >nul || exit /b 1
"%asm%" --expect %~3 "%file%.s" "%file%.o" || exit /b 1
exit /b 0
