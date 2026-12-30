@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "batch="
if /i "%~1"=="--batch" set "batch=1"
pushd "%~dp0" || exit /b 1
set "PATH=%SystemRoot%\System32"
set "out=Lookup-%RANDOM%-%RANDOM%"
mkdir "%out%" || goto failed
set "tool=.\lean-module.exe"
ver >"%out%\Report.txt" || goto failed
"%tool%" --theorem Theorems.tsv Eq.symm >>"%out%\Report.txt" || goto failed
"%tool%" --theorem Theorems.tsv Nat.add_comm >>"%out%\Report.txt" || goto failed
"%tool%" --theorem Theorems.tsv Nat.le_trans >>"%out%\Report.txt" || goto failed
"%tool%" --theorem Theorems.tsv Nat.succ_lt_succ >>"%out%\Report.txt" || goto failed
"%tool%" --theorem Theorems.tsv Nat.pow_pos >>"%out%\Report.txt" || goto failed
"%tool%" --theorem Theorems.tsv Nat.add_left_comm >>"%out%\Report.txt" || goto failed
"%tool%" --theorem Theorems.tsv Nat.succ_mul >>"%out%\Report.txt" || goto failed
"%tool%" --theorem Theorems.tsv Nat.mul_comm >>"%out%\Report.txt" || goto failed
"%tool%" --theorem Theorems.tsv Char.ofNat._proof_1 >>"%out%\Report.txt" || goto failed
"%tool%" --theorem Theorems.tsv Set.ext >>"%out%\Report.txt" || goto failed
"%tool%" --prefix Theorems.tsv Bool.bne >>"%out%\Report.txt" || goto failed
"%tool%" --proofs Theorems.tsv Mathlib.Data.UInt >"%out%\module.txt" || goto failed
"%tool%" --proofs Theorems.tsv m007978 >"%out%\by-id.txt" || goto failed
fc.exe /b "%out%\module.txt" "%out%\by-id.txt" >nul || goto failed
findstr.exe /l /c:"m000655" "%out%\Report.txt" >nul || goto failed
findstr.exe /b /l /c:"checked	Nat.add_comm" "%out%\Report.txt" >nul || goto failed
findstr.exe /b /l /c:"checked	Nat.le_trans" "%out%\Report.txt" >nul || goto failed
findstr.exe /b /l /c:"checked	Nat.succ_lt_succ" "%out%\Report.txt" >nul || goto failed
findstr.exe /b /l /c:"checked	Nat.pow_pos" "%out%\Report.txt" >nul || goto failed
findstr.exe /b /l /c:"checked	Nat.add_left_comm" "%out%\Report.txt" >nul || goto failed
findstr.exe /b /l /c:"checked	Nat.succ_mul" "%out%\Report.txt" >nul || goto failed
findstr.exe /b /l /c:"checked	Nat.mul_comm" "%out%\Report.txt" >nul || goto failed
findstr.exe /b /l /c:"checked	Char.ofNat._proof_1" "%out%\Report.txt" >nul || goto failed
findstr.exe /l /c:"quotient" "%out%\Report.txt" >nul || goto failed
findstr.exe /l /c:"Bool.bne_assoc" "%out%\Report.txt" >nul || goto failed
findstr.exe /l /c:"Mathlib.Data.UInt" "%out%\module.txt" >nul || goto failed
"%tool%" --theorem Theorems.tsv Eq.sym >nul 2>&1
if not "%errorlevel%"=="2" goto failed
"%tool%" --theorem "%out%\Report.txt" Eq.symm >nul 2>&1
if not "%errorlevel%"=="1" goto failed
echo PASS - native lookup, diagnostics, prefix, module ID and negative controls.>>"%out%\Report.txt"
type "%out%\Report.txt"
echo Reports in %out%
popd
if not defined batch pause
exit /b 0
:failed
echo FAIL - verify the complete package in a writable directory.
popd
if not defined batch pause
exit /b 1
