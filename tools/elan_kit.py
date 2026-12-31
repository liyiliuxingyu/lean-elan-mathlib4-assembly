#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Create deterministic local Elan kits without including any Elan executable or input binary."""
import argparse
import json
from pathlib import Path
import re
import zipfile

from elan_elf import sha, require

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT/"tests/elanelf"
TOOLS = {"lean-elan-view": ["elan-view", "reloc-inflate", "pack-sha256"],
         "lean-elfar": ["elfar", "pack-sha256"], "lean-link-elan": ["elan-link", "pack-sha256"]}
SAMPLE = [0, 2, 4, 5, 46, 47, 50, 51, 158, 159, 211, 337, 640, 703]
LIBS = ["A054", "A056", "A110"]
IMAGE = "4cb8ba6c87a7a55a1a5bac82484a1602cf0a6071612ddf3f06621a7381551c71"


def scripts(full, windows, selected, keys, table, stats, pins):
    def name(k):
        return k.replace("/", "\\") if windows else k

    def command(words):
        result = " ".join(words)
        return result+" || goto finish" if windows else result

    boot, archives, link = [], [], []
    if windows:
        for k, signature in sorted(pins.items()):
            if k.startswith("Windows/"):
                boot.append(command(["call :check", name("../"+k), signature]))
    root = "../Windows/" if windows else "../Linux/"
    suffix = ".exe" if windows else ""
    view = name(root+"lean-fieldview"+suffix)
    for kind in ("COFF", "ELF"):
        ld = ("lean-link" if windows else "lean-gui-link") if kind == "COFF" else "lean-link-elf"
        entry = "win_start" if kind == "COFF" else "_start"
        for unit in sorted(set(sum(TOOLS.values(), []))):
            src = name("../"+kind+"/"+unit+".s")
            obj = name(kind+"/"+unit+".o")
            boot.append(command([view, "build", src, obj, ">>Trace.txt"]))
        for exe, units in TOOLS.items():
            target = exe+(".exe" if kind == "COFF" else "")
            boot.append(command([name(root+ld+suffix), "--expect", pins["Expected/"+target],
                                 entry, name("Bin/"+target),
                                 *(name(kind+"/"+k+".o") for k in units), ">>Trace.txt"]))
    objects = []
    if windows:
        for start in range(0, len(selected), 40):
            numbers = " ".join(f"{n:04d}" for n in selected[start:start+40])
            objects += [f"echo   processing {start+1} through {min(start+40, len(selected))}",
                        "for %%I in ("+numbers+") do (", "  call :one %%I || goto finish", ")"]
    for key in keys:
        rec = table[key]
        dest = name("Inputs/"+key)
        if "objects" in rec:
            archives.append(command([name("Bin/lean-elfar"+suffix), name("../Headers/"+key+".s"),
                                     dest, *(name(f"Objects/{n:04d}.o") for n in rec["objects"]),
                                     ">>Trace.txt"]))
        else:
            archives.append(command(["copy /b" if windows else "cp",
                                     name(f"Objects/{rec['object']:04d}.o"), dest, ">>Trace.txt"]))
    linker = name("Bin/lean-link-elan"+suffix)
    if full:
        link.append("echo [5/5] Link and verify the complete x86-64 Linux Elan")
        link.append(command([linker, name("../Layout/Elan.emap"), "elan",
                             *(name("Inputs/"+k) for k in keys)]))
        if windows:
            link.append(command(["call :check elan", IMAGE]))
        else:
            link.append("echo '"+IMAGE+"  elan' | sha256sum -c -")
        link.append("echo PASS - assembled Linux Elan 4.2.4 and verified the whole ELF.>>Report.txt")
    else:
        link.append("echo [5/5] Check the link command in this sample")
        link.append(command([linker, "--help", ">LinkHelp.txt"]))
        link.append("echo PASS - sample complete. Use the full kit to link Elan.>>Report.txt")
    template = TEMPLATES/("Win7-Test.cmd" if windows else "Linux.sh")
    fields = dict(BOOT="\n".join(boot), OBJECTS="\n".join(objects), LINK="\n".join(link),
                  COUNT=str(len(selected)), FIRST=stats[46][4], LIBRARIES="\n".join(archives),
                  LIBS=str(sum("objects" in table[k] for k in keys)))
    script = re.sub(r"@([A-Z]+)@", lambda m: fields[m[1]], template.read_text(encoding="ascii"))
    require(max(map(len, script.splitlines())) < 6500, "command length")
    return (script.replace("\n", "\r\n") if windows else script).encode("ascii")


def kit(source, layout, support, notices, output, full):
    records = {}
    folder = "LeanAsm-Elan-"+("Full" if full else "Test")
    pins = json.loads((TEMPLATES/"pins.json").read_bytes())
    table = json.loads((source/"Plan.json").read_bytes())
    stats = json.loads((source/"ObjectStats.json").read_bytes())
    order = (layout/"Inputs.txt").read_text(encoding="ascii").splitlines()
    require(len(order) == 172 and len(stats) == 929, "Elan reference inputs")
    require(order == sorted(k for k in table if "name" in table[k]), "input order")
    require(all(re.fullmatch(r"[AL][0-9]{3}", k) for k in order), "short key")
    selected = list(range(len(stats))) if full else SAMPLE
    keys = order if full else LIBS

    def add(name, data, pin=None):
        require(name not in records and ".." not in name and not name.startswith("/"), name)
        require(re.fullmatch(r"[a-zA-Z0-9_+./-]+", name) and data, name)
        if pin:
            require(sha(data) == pin, name)
        records[name] = data

    add("LICENSE", (ROOT/"LICENSE").read_bytes())
    for k, h in pins.items():
        raw = (support/k).read_bytes()
        require(sha(raw) == h, "seed "+k)
        if not k.startswith("Expected/"):
            add(k, raw)
    for p in sorted(notices.rglob("*")):
        if p.is_file():
            add("LICENSES/"+p.relative_to(notices).as_posix(), p.read_bytes())
    require("LICENSES/elan/LICENSE" in records and "LICENSES/Crates.tsv" in records, "license set")
    for k in keys:
        spec = table[k]
        if "objects" in spec:
            require(all(i in selected for i in spec["objects"]), k)
            add("Headers/"+k+".s", (source/"Headers"/(k+".s")).read_bytes(), spec["text_sha256"])
    if full:
        for k in ("Elan.emap", "Inputs.txt", "Link.json", "Sections.tsv"):
            add("Layout/"+k, (layout/k).read_bytes())
        for k in ("Plan.json", "Slots.json"):
            add("Layout/"+k, (source/k).read_bytes())
        require(sha(records["Layout/Elan.emap"]) ==
                "6be09aa5470e02b396bc21190f02b5d12632839944267457a5311b572bdf7737", "layout")
    origins = {}
    for group, name, start, end, digest, idx in json.loads((source/"Slots.json").read_bytes()):
        origins.setdefault(idx, (group, name, digest))
    catalog = ["ID\tGroup\tLibrary\tMember\tBytes\tAssembly\tListing\tInstructionsWithPadding\tRELA\tSymbols\tSHA256"]
    for i in selected:
        row = stats[i]
        num = f"{i:04d}"
        group, member, h = origins[i]
        require(row[0] == num and row[4] == h, num)
        for part, suffix, pin in (("Assembly", ".s", row[5]), ("Listings", ".txt", row[6])):
            path = part+"/"+num+suffix
            add(path, (source/path).read_bytes(), pin)
        catalog.append("\t".join(map(str, [num, group, table[group]["name"], member, *row[1:4],
                                           *row[8:11], h])))
    add("Objects.tsv", ("\n".join(catalog)+"\n").encode())
    add("Names.txt", "".join(f"{i:04d}\n" for i in selected).encode())
    add("ObjectHashes.txt", "".join(stats[i][4]+f"  Objects/{i:04d}.o\n" for i in selected).encode())
    add("ObjectSums.txt", "".join("Reading file...\r\nSHA-256 "+stats[i][4]+"\r\n" for i in selected).encode())
    for win, filename in ((True, "Full.cmd" if full else "Win7-Test.cmd"), (False, "Linux.sh")):
        add(filename, scripts(full, win, selected, keys, table, stats, pins))
    add("README.txt", (TEMPLATES/("FULL.txt" if full else "README.txt")).read_text("utf-8").encode())
    add("Notices.txt", (TEMPLATES/"Notices.txt").read_text("utf-8").encode())
    add("SHA256SUMS.txt", "".join(sha(records[k])+"  "+k+"\n" for k in sorted(records)).encode())
    require(len({n.casefold() for n in records}) == len(records), "case collision")
    with zipfile.ZipFile(output, mode="x") as z:
        for k, data in sorted(records.items()):
            f = zipfile.ZipInfo(folder+"/"+k, (2026, 12, 31, 0, 0, 0))
            executable = k.endswith((".exe", ".cmd", ".sh")) or k.startswith("Linux/")
            f.create_system = 3
            f.external_attr = (0o100755 if executable else 0o100644) << 16
            z.writestr(f, data, zipfile.ZIP_DEFLATED, compresslevel=6)
    print("PASS", folder, len(records), sum(map(len, records.values())), sha(output.read_bytes()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("source", "layout", "support", "notices", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--full", action="store_true")
    kit(**vars(parser.parse_args()))
