#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
export LC_ALL=C
umask 077
out=$(mktemp -d ./Rebuild-Linux-XXXXXX)
echo "Build directory $out"
# All canonical inputs are checked. Custom.rc is the editable copy.
sha256sum -c SHA256SUMS.txt
mkdir "$out/Linux" "$out/Windows" "$out/Windows/examples"
l=$out/Linux
w=$out/Windows
for part in fieldview inflate sha256 gui-link dialog-tool
do
    ./Linux/lean-fields build "Linux/$part.s" "$l/$part.o"
done
./Linux/lean-link-elf --expect @Linux/lean-fieldview@ _start "$l/lean-fieldview" "$l/fieldview.o" "$l/inflate.o" "$l/sha256.o"
./Linux/lean-link-elf --expect @Linux/lean-gui-link@ _start "$l/lean-gui-link" "$l/gui-link.o" "$l/sha256.o"
./Linux/lean-link-elf --expect @Linux/lean-dialog@ _start "$l/lean-dialog" "$l/dialog-tool.o"
echo "PASS - rebuilt three native static Linux tools." > "$out/Report.txt"
view=$l/lean-fieldview
link=$l/lean-gui-link
rc=$l/lean-dialog
for part in fieldview inflate sha256 gui-link dialog-tool LeanFieldDesk LeanFieldInspect LeanFieldStudio LeanFieldBuild
do
    "$view" build "Windows/$part.s" "$w/$part.o"
    "$view" dump "$w/$part.o" "$w/$part.s"
    cmp "$w/$part.s" "Windows/$part.s"
done
echo "PASS - nine COFF objects and exact field text." >> "$out/Report.txt"
for name in object studio
do
    "$rc" --field "Resources/$name.rc" Resources/application.manifest "$w/$name.o"
    "$view" dump "$w/$name.o" "$w/$name.s"
    "$view" build "$w/$name.s" "$w/$name.back"
    cmp "$w/$name.o" "$w/$name.back"
done
printf '%s  %s\n' @Windows/object.o@ "$w/object.o" @Windows/studio.o@ "$w/studio.o" | sha256sum -c -
echo "PASS - both Windows dialogs compiled on Linux." >> "$out/Report.txt"
"$link" --expect @Windows/lean-gui-link.exe@ win_start "$w/lean-gui-link.exe" "$w/gui-link.o" "$w/sha256.o"
"$link" --expect @Windows/lean-dialog.exe@ win_start "$w/lean-dialog.exe" "$w/dialog-tool.o"
"$link" --expect @Windows/lean-fieldview.exe@ win_start "$w/lean-fieldview.exe" "$w/fieldview.o" "$w/inflate.o" "$w/sha256.o"
"$link" --expect @Windows/LeanFieldInspect.exe@ win_start "$w/LeanFieldInspect.exe" "$w/LeanFieldInspect.o"
"$link" --gui61 --expect @Windows/LeanFieldDesk.exe@ win_start "$w/LeanFieldDesk.exe" "$w/LeanFieldDesk.o" "$w/object.back"
"$link" --win62 --expect @Windows/LeanFieldBuild.exe@ win_start "$w/LeanFieldBuild.exe" "$w/LeanFieldBuild.o"
"$link" --gui62 --expect @Windows/LeanFieldStudio.exe@ win_start "$w/LeanFieldStudio.exe" "$w/LeanFieldStudio.o" "$w/studio.back"
for name in LeanFieldDesk LeanFieldInspect lean-fieldview
do
    cmp "Ready/$name.exe" "$w/$name.exe"
done
echo "PASS - seven matching Windows PE files, not executed on Linux." >> "$out/Report.txt"
for name in Windows Linux
do
    "$view" build "$name/Basic.s" "$w/examples/$name.o"
    cmp "Ready/examples/$name.o" "$w/examples/$name.o"
    "$view" list "$w/examples/$name.o" "$out/$name.txt"
done
printf '%s  %s\n' @Windows/Basic.txt@ "$out/Windows.txt" @Linux/Basic.txt@ "$out/Linux.txt" | sha256sum -c -
echo "PASS - both samples and their complete machine-code listings." >> "$out/Report.txt"
if [ "$#" -eq 1 ] && [ "$1" = "--custom" ]; then
    "$rc" --field Custom.rc Resources/application.manifest "$w/Custom.o"
    "$link" --gui61 --entry win_start "$w/CustomDesk.exe" "$w/LeanFieldDesk.o" "$w/Custom.o"
    echo "PASS - edited dialog linked to CustomDesk.exe." >> "$out/Report.txt"
fi
cat "$out/Report.txt"
