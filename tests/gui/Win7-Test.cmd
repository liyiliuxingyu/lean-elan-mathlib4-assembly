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
ver >"%out%\Report.txt"
echo Build directory "%CD%\%out%"
echo [1/5] Reassemble Windows tools from .field64 text
call :check "Windows\lean-fields.exe" @Windows/lean-fields.exe@ || goto done
call :check "Windows\lean-link.exe" @Windows/lean-link.exe@ || goto done
for %%a in (fieldview inflate sha256 gui-link dialog-tool LeanFieldInspect LeanFieldDesk) do (
    "Windows\lean-fields.exe" build "Windows\%%a.s" "%out%\%%a.o" || goto done
)
echo PASS - seven COFF objects from .field64 text.>>"%out%\Report.txt"
echo [2/5] Link the new linker, relink it and build three tools
"Windows\lean-link.exe" --expect @Windows/lean-gui-link.exe@ win_start "%out%\lean-gui-link.exe" "%out%\gui-link.o" "%out%\sha256.o" || goto done
set "link=%out%\lean-gui-link.exe"
"%link%" --expect @Windows/lean-gui-link.exe@ win_start "%out%\Self.exe" "%out%\gui-link.o" "%out%\sha256.o" || goto done
fc.exe /b "%link%" "%out%\Self.exe" >nul || goto done
"%link%" --expect @Windows/lean-dialog.exe@ win_start "%out%\lean-dialog.exe" "%out%\dialog-tool.o" || goto done
"%link%" --expect @Windows/lean-fieldview.exe@ win_start "%out%\lean-fieldview.exe" "%out%\fieldview.o" "%out%\inflate.o" "%out%\sha256.o" || goto done
"%link%" --expect @Windows/LeanFieldInspect.exe@ win_start "%out%\LeanFieldInspect.exe" "%out%\LeanFieldInspect.o" || goto done
echo PASS - self-link, resource compiler, field viewer and inspection driver.>>"%out%\Report.txt"
echo [3/5] Compile the dialog and manifest, then link a Windows GUI
set "view=%out%\lean-fieldview.exe"
set "compiler=%out%\lean-dialog.exe"
"%compiler%" --field Resources\object.rc Resources\application.manifest "%out%\object.o" || goto done
call :check "%out%\object.o" @Windows/object.o@ || goto done
"%view%" dump "%out%\object.o" "%out%\object.s" || goto done
"%view%" build "%out%\object.s" "%out%\object.back" || goto done
fc.exe /b "%out%\object.o" "%out%\object.back" >nul || goto done
"%link%" --gui61 --expect @Windows/LeanFieldDesk.exe@ win_start "%out%\LeanFieldDesk.exe" "%out%\LeanFieldDesk.o" "%out%\object.back" || goto done
for %%a in (LeanFieldDesk LeanFieldInspect lean-fieldview) do (
    fc.exe /b "%out%\%%a.exe" "Ready\%%a.exe" >nul || goto done
)
echo PASS - compiled resources, exact Windows 6.1 GUI image.>>"%out%\Report.txt"
echo [4/5] Check both bundled Mathlib objects in the rebuilt window
mkdir "%out%\examples" || goto done
call :example Windows @Windows/Basic.o@ @Windows/Basic.txt@ || goto done
call :example Linux @Linux/Basic.o@ @Linux/Basic.txt@ || goto done
echo PASS - COFF and ELF examples, exact fields, bytes and instructions.>>"%out%\Report.txt"
echo [5/5] Check reassembly, refusal and preservation of existing files
start "" /wait "%CD%\%out%\LeanFieldDesk.exe" --smoke-file "%CD%\%out%\Linux\Program.s" "%CD%\%out%\Restored"
if errorlevel 1 goto done
fc.exe /b "%out%\examples\Linux.o" "%out%\Restored\Program.o" >nul || goto done
"%compiler%" --classic Resources\studio.rc Resources\application.manifest "%out%\object.o" >nul 2>&1
if not errorlevel 1 goto done
call :check "%out%\object.o" @Windows/object.o@ || goto done
"%link%" --gui61 --entry win_start "%out%\Unexpected.exe" "%out%\LeanFieldDesk.o" >nul 2>&1
if not errorlevel 1 goto done
if exist "%out%\Unexpected.exe" goto done
echo PASS - .s preview and negative checks.>>"%out%\Report.txt"
if /i "%~2"=="--modern" (
    call :modern || goto done
)
if /i "%~2"=="--custom" (
    call :custom || goto done
)
type "%out%\Report.txt"
echo Open "%CD%\%out%\LeanFieldDesk.exe"
set "rc=0"
:done
if not "%rc%"=="0" echo FAIL - keep "%out%" and check the preceding message.
popd
if /i not "%~1"=="--batch" pause
exit /b %rc%

:example
set "obj=%out%\examples\%1.o"
"%view%" build "%1\Basic.s" "%obj%" || exit /b 1
call :check "%obj%" %2 || exit /b 1
fc.exe /b "%obj%" "Ready\examples\%1.o" >nul || exit /b 1
start "" /wait "%CD%\%out%\LeanFieldDesk.exe" --smoke-file "%CD%\%obj%" "%CD%\%out%\%1"
if errorlevel 1 exit /b 1
fc.exe /b "%obj%" "%out%\%1\Direct.obj" >nul || exit /b 1
fc.exe /b "%obj%" "%out%\%1\Program.o" >nul || exit /b 1
fc.exe /b "%1\Basic.s" "%out%\%1\Program.s" >nul || exit /b 1
call :check "%out%\%1\Program.disasm.txt" %3 || exit /b 1
if exist "%out%\%1\Program.exe" exit /b 1
exit /b 0

:modern
echo [extra] Modern SDK window and driver, Windows 8 or later PE profile
for %%a in (LeanFieldStudio LeanFieldBuild) do (
    "%view%" build "Windows\%%a.s" "%out%\%%a.o" || exit /b 1
)
"%compiler%" --field Resources\studio.rc Resources\application.manifest "%out%\studio.o" || exit /b 1
call :check "%out%\studio.o" @Windows/studio.o@ || exit /b 1
"%link%" --gui62 --expect @Windows/LeanFieldStudio.exe@ win_start "%out%\LeanFieldStudio.exe" "%out%\LeanFieldStudio.o" "%out%\studio.o" || exit /b 1
"%link%" --win62 --expect @Windows/LeanFieldBuild.exe@ win_start "%out%\LeanFieldBuild.exe" "%out%\LeanFieldBuild.o" || exit /b 1
echo PASS - modern PE files rebuilt. The full Lean SDK is separate.>>"%out%\Report.txt"
exit /b 0

:custom
echo [extra] Compile your edited Custom.rc into a separate application
"%compiler%" --field Custom.rc Resources\application.manifest "%out%\Custom.o" || exit /b 1
"%link%" --gui61 --entry win_start "%out%\CustomDesk.exe" "%out%\LeanFieldDesk.o" "%out%\Custom.o" || exit /b 1
echo PASS - edited resource and new CustomDesk.exe built, not started.>>"%out%\Report.txt"
echo Custom GUI "%CD%\%out%\CustomDesk.exe"
exit /b 0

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
set "out=Rebuild-%RANDOM%-%RANDOM%"
mkdir "%out%" 2>nul && exit /b 0
if exist "%out%" goto again
exit /b 1
