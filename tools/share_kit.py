#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compose the independent proof-checker kit from two validated assembly builds."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests/v5"
SCRIPTS = FIX / "sharing"
sys.path.insert(0, str(FIX))
from sharing import Module, PARTS, inspect, require, source


def digest(data):
    return sha256(data).hexdigest()


def kit(base, windows, linux, gui, elf_linker, cross, cases, extra, notices, output):
    """Supply the extracted GUI kit plus its Linux.sh output in cross."""
    records = {}
    pins = json.loads((SCRIPTS/"pins.json").read_bytes())

    def add(name, data):
        require(name not in records and ".." not in name and not name.startswith("/"), name)
        require(data, name)
        records[name] = data

    def file(name, path):
        add(name, path.read_bytes())

    file("LICENSE", ROOT/"LICENSE")
    for n in ("LICENSE", "LICENSES"):
        file("LICENSES/Lean/"+n, notices/n)
    for dest, path in {
        "Windows/lean-fieldview.exe": gui/"Ready/lean-fieldview.exe",
        "Windows/lean-link.exe": gui/"Windows/lean-link.exe",
        "Windows/VerifyAssembly.exe": gui/"Windows/VerifyAssembly.exe",
        "Windows/lean-link-elf.exe": elf_linker,
        "Windows/lean-v5-check.exe": base/"bin/lean-v5-check.exe",
        "Linux/lean-fieldview": cross/"lean-fieldview",
        "Linux/lean-link-elf": gui/"Linux/lean-link-elf",
        "Linux/lean-gui-link": cross/"lean-gui-link",
        "Linux/lean-v5-check": linux/"lean-v5-check",
    }.items():
        file(dest, path)
    expected = {
        "PE": digest((windows/"lean-v5-share.exe").read_bytes()),
        "ELF-SHA": digest((linux/"share-fields/Rebuilt").read_bytes()),
        "ARCHIVE": digest((linux/"share-fields/liblean-asm-standalone.a").read_bytes()),
    }

    def objects(folder, platform, total):
        with (folder/"Objects.tsv").open(encoding="ascii", newline="") as f:
            data = list(csv.DictReader(f, delimiter="\t"))
        require(len(data) == total, platform)
        names = set()
        for i, item in enumerate(data):
            key, name = item["number"], item["object"]
            require(key == f"{i:03d}" and re.fullmatch(r"[a-zA-Z0-9_.-]+\.o", name), item)
            require(name.casefold() not in names, name)
            names.add(name.casefold())
            require(item.get("group", "direct") == ("direct" if i < 7 or platform == "Windows" else "archive"), item)
            file(platform + "/" + key + ".s", folder/(key+".s"))
        add(platform+"/Objects.tsv", (folder/"Objects.tsv").read_text(encoding="ascii").encode())
        return data

    win = objects(windows/"Windows", "Windows", 34)
    lin = objects(linux/"share-fields", "Linux", 33)
    for stem, path in [("Sharing", cases), ("ExtProof", extra)]:
        for suffix in (".lean", *PARTS):
            file("Examples/"+stem+suffix, path/(stem+suffix))
    require(records["Examples/Sharing.lean"] == source(), "example")
    for n in ["New.tsv", "Old.tsv", "Changes.tsv", "Graph.json", "Lean.txt"]:
        file("Examples/"+n, cases/n)
    for n in ["Conditional.tsv", "Strict.tsv"]:
        file("Examples/"+n, extra/n)
    for name in ("Core", "SizeOf", "Tactics", "Notation", "Coe", "Prelude"):
        for suffix in PARTS:
            item = "Init/" + name + suffix
            file("Examples/"+item, extra/item)
            if name == "Prelude":
                require((cases/item).read_bytes() == records["Examples/"+item], item)
    add("Examples/Root.nul", b"Sharing\0")
    add("Examples/Mapped.tsv", b"unit\t0\tSharing.olean\n"+records["Examples/New.tsv"])
    add("Examples/Notice.txt", b"lean-v5-check: conditional on propext\n")

    # Copy a single, known bad binder reference for the assembly verifier only.
    # Never load this negative fixture into the official compiler.
    image = Module(cases/"Sharing.olean")
    graph, changes = inspect(image)
    require(graph == json.loads(records["Examples/Graph.json"]), "graph")
    name, slot, new, issue, targets = changes[0]
    require((name, issue, targets) == ("bad-right", "kernel", "doubled"), name)
    path, before, start = image.where(slot, len(new))
    require(path.name == "Sharing.olean.private" and start == graph[0]["second"][1], "edge")
    for suffix in PARTS:
        key = "Sharing"+suffix
        b = records["Examples/"+key]
        if key == path.name:
            require(b == before and b[start:start+8] != new and len(new) == 8, name)
            b = b[:start]+new+b[start+8:]
        add("Invalid/"+key, b)
    good = records["Examples/New.tsv"]
    bad = good.replace(b"checked\tSharing.doubled\n", b"rejected\tSharing.doubled\tproof\tkernel\t-\n")
    bad = bad.replace(b"module\t5\t5\t0\t0\n", b"module\t5\t4\t0\t1\n")
    require(digest(bad).encode() in records["Examples/Changes.tsv"], "negative check")
    add("Invalid/Expected.tsv", bad)

    checks = dict(expected, **{k: digest(b) for k, b in records.items()})
    require(checks == pins, ("fixed input changed", sorted(set(checks) ^ set(pins)),
                             [k for k in pins if k in checks and pins[k] != checks[k]]))
    add("Pins.json", (json.dumps(checks, indent=2, sort_keys=True)+"\n").encode())

    def script(name, windows):
        sep, out = ("\\", "%out%") if windows else ("/", "$out")
        actions = dict(checks)

        def path(folder, item):
            return '"' + sep.join([out, folder, item["object"]]) + '"'

        for tag, folder, rows in [("COFF", "Windows", win), ("ELF", "Linux", lin)]:
            lines = []
            for item in rows:
                text = folder + sep + item["number"] + ".s"
                cmd = '"%view%"' if windows else '"$view"'
                line = cmd + ' build "' + text + '" ' + path(tag, item)
                lines.append(line + (" || goto done" if windows else ""))
            actions[tag] = "\n".join(lines)
        for key, tag, group in [("DIRECT", "ELF", lin[:7]), ("MEMBERS", "ELF", lin[7:]),
                                ("WIN-OBJECTS", "COFF", win)]:
            actions[key] = " ".join(path(tag, item) for item in group)
        original = (SCRIPTS/name).read_text(encoding="ascii")
        complete = re.sub(r"@([a-zA-Z0-9./-]+)@", lambda m: actions[m[1]], original)
        require(max(map(len, complete.splitlines())) < 3800, "command length")
        add(name, (complete.replace("\n", "\r\n") if windows else complete).encode("ascii"))

    script("Win7-Test.cmd", True)
    script("Linux.sh", False)
    for name in ("README.txt", "Index.html"):
        add(name, (SCRIPTS/name).read_text(encoding="utf-8").encode())
    add("SHA256SUMS.txt", "".join(digest(records[k])+"  "+k+"\n" for k in sorted(records)).encode())
    require(len({name.casefold() for name in records}) == len(records), "duplicate")
    with zipfile.ZipFile(output, mode="x") as z:
        for k, data in sorted(records.items()):
            f = zipfile.ZipInfo("LeanAsm-Proof-Sharing/"+k, (2026, 12, 31, 0, 0, 0))
            executable = k.endswith((".exe", ".cmd", ".sh")) or (k.startswith("Linux/") and not k.endswith((".s", ".tsv")))
            f.create_system = 3
            f.external_attr = (0o100755 if executable else 0o100644) << 16
            z.writestr(f, data, zipfile.ZIP_DEFLATED, compresslevel=6)
    print("PASS proof kit", len(records), sum(map(len, records.values())), digest(output.read_bytes()))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for item in ("base", "windows", "linux", "gui", "elf_linker", "cross", "cases", "extra", "notices", "output"):
        cli.add_argument(item, type=Path)
    kit(**vars(cli.parse_args()))
