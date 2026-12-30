#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Package lean-edges, lean-axioms, their sources and the six-module sample."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

from edges_data import data, require, PIN

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT/"tests/edges"
sys.path.insert(0, str(ROOT/"windows"))
import audit

NAME = "LeanAsm-Edges"
SAMPLE = ["Init.Prelude","Init.Coe","Init.Notation","Init.Tactics","Init.SizeOf","Init.Core"]
CASES = [
    ("Add", "Core", "Nat.add_zero"), ("Funext", "Prelude", "funext"),
    ("Nat", "Prelude", "Nat"), ("Plus", "Prelude", "Nat.add"),
    ("EqRefl", "Prelude", "Eq.refl"), ("Rec", "Prelude", "Eq.rec"),
    ("Quot", "Prelude", "Quot"), ("Sound", "Prelude", "Quot.sound"),
    ("Choice", "Prelude", "Classical.choice"), ("Opaque", "Prelude", "System.Platform.getNumBits")]


def sha(b):
    return sha256(b).hexdigest()


def dos(p):
    return p.read_text(encoding="utf-8").replace("\n", "\r\n").encode()


def run(*args):
    p = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, check=True, timeout=600)
    require(not p.stderr, (args, p.stderr[:100]))
    return p.stdout


def examples(a, files, tmp):
    reader = (a.edges/"lean-edges.exe").resolve(strict=True)
    solver = (a.axioms/"lean-axioms.exe").resolve(strict=True)
    spec = json.loads((UI/"Expected.json").read_bytes())["Init"]
    libs = tmp/"Modules"
    modules = run(reader, "--modules", a.lib, "Init.Core")
    require(sha(modules) == spec["order"] and modules.decode().splitlines() == SAMPLE, "imports")
    files["Expected/Modules.txt"] = modules
    for mod in SAMPLE:
        for suffix in (".olean", ".olean.server", ".olean.private"):
            k = mod.replace(".", "/")+suffix
            p = libs/k
            p.parent.mkdir(parents=True, exist_ok=True)
            b = (a.lib/k).read_bytes()
            files["Modules/"+k] = b
            p.write_bytes(b)
    rows = a.refs.read_bytes().replace(b"\r\n",b"\n")
    require(sha(rows) == PIN, "expected output of Refs.lean")
    files["Expected/Names.txt"] = "".join(" ".join(r)+"\n" for r in CASES).encode()
    for key, mod, name in CASES:
        b = run(reader, "--refs", libs/("Init/"+mod+".olean"), name)
        require(b"@\tInit."+mod.encode()+b"\n"+b in rows, key)
        files["Expected/"+key+".tsv"] = b
    b = run(reader, "--graph", libs, "Init.Core")
    require(sha(b) == spec["graph"], "reference graph")
    files["Expected/Graph.sha256"] = (sha(b)+"\n").encode()
    graph = tmp/"Generated.bin"
    graph.write_bytes(b)
    table = run(solver, "--table", graph)
    files["Expected/Init.tsv"] = table
    masks = run(solver, "--digest", graph)
    require(masks == (spec["masks"]+"\n").encode(), "masks")
    files["Expected/Masks.txt"] = masks
    path = run(solver, "--path", "7", "Quot.sound", graph)
    require(b"7\tInit.Prelude\tfunext\tQuot.sound\n" in path and
            path.endswith(b"1\t2361\ta\tQuot.sound\n"), "path")
    files["Expected/Path.tsv"] = path
    files["Data.js"] = data(rows, b, table)


def content(a, tmp):
    files = {"LICENSE": (ROOT/"LICENSE").read_bytes(),
             "README.txt": b"\xef\xbb\xbf"+dos(UI/"Guide.txt"),
             "Win7-Test.cmd": dos(ROOT/"windows/Edges-Test.cmd"),
             "Test-Edges.sh": (ROOT/"linux/Edges-Test.sh").read_text(encoding="utf-8").encode()}
    for k in ("Index.html", "View.js", "View.css"):
        files[k] = (UI/k).read_text(encoding="utf-8").encode()
    human = {
        "lean4": ["lean-edges.s","edges-imports.inc","edges-direct.inc","edges-collect.inc",
                  "edges-write.inc","lean-axioms.s","axioms-graph.inc","axioms-query.inc",
                  "axioms-routes.inc","axioms-io.inc"],
        "mathlib4": ["catalog_layout.inc","catalog_memory.s","sha256.s","v5_regions.inc",
                     "v5_records.inc","v5_stream.inc","v5_expr.inc","v5_versions.inc"],
        "windows": ["system.s","process.inc","directory.inc","files.inc","memory.inc"]}
    for folder, entries in human.items():
        for k in entries:
            files[f"Sources/LeanAsm/{folder}/{k}"] = (ROOT/folder/k).read_text(encoding="utf-8").encode()
    for src in (UI/"Refs.lean", ROOT/"tests/v5/AxiomEdges.lean"):
        files["Sources/Lean/"+src.name] = src.read_text(encoding="utf-8").encode()
    for text in ("LICENSE", "LICENSES"):
        files["LICENSES/Lean/"+text] = (a.notices/text).read_bytes()
    files["Expected/Groups.json"] = (UI/"Expected.json").read_text(encoding="utf-8").encode()
    files["Check-Library.cmd"] = dos(ROOT/"windows/Edges-All.cmd")
    files["Check-Library.sh"] = (ROOT/"linux/Edges-All.sh").read_text(encoding="utf-8").encode()
    groups = json.loads(files["Expected/Groups.json"])
    files["Expected/Groups.txt"] = "".join(
        " ".join([k, v["order"], v["graph"], v["masks"], *v["imports"]])+"\n"
        for k, v in groups.items()).encode()
    records = b""
    for tool, path, objects in (("Edges", a.edges, ("system","edges","catalog_memory")),
                                 ("Axioms", a.axioms, ("axioms","sha256"))):
        name = "lean-"+tool.lower()+".exe"
        b = (path/name).read_bytes()
        require(b == (path/"Native"/name).read_bytes(), name)
        files["Windows/"+name] = b
        src = path/"Sources"
        pin = (src/"IMAGE.txt").read_bytes()
        require(sha(b) == pin.decode().strip(), name)
        files["Sources/Windows/"+tool+".txt"] = pin
        for obj in objects:
            files["Sources/Windows/"+obj+".s"] = (src/(obj+".s")).read_bytes()
            b = (path/(obj+".o")).read_bytes()
            require(b == (path/"Native"/(obj+".o")).read_bytes(), obj)
            records += (obj+" "+sha(b)+"\n").encode()
    files["Sources/Windows/OBJECTS.txt"] = records
    for k in ("lean-assemble.exe", "lean-link.exe", "lean-object.exe"):
        files["Windows/"+k] = (a.tools/k).read_bytes()
    files["Windows/VerifyAssembly.exe"] = a.verifier.read_bytes()
    for k in ("lean-edges", "lean-axioms", "lean-assemble", "lean-object"):
        b = (a.linux/k).read_bytes()
        require(b[:7] == b"\x7fELF\x02\x01\x01" and b[16:20] == b"\x02\0\x3e\0", k)
        files["Linux/"+k] = b
    for k in ("edges.s", "v5-catalog_memory.s", "axioms.s", "pack-sha256.s"):
        files["Sources/Linux/"+k] = (a.linux/k).read_bytes()
    examples(a, files, tmp)
    pe = tmp/"PE"
    pe.mkdir()
    for k, b in files.items():
        require(re.fullmatch("[A-Za-z0-9._/-]+", k) and ".." not in k and b, k)
        if k.endswith(".exe"):
            (pe/Path(k).name).write_bytes(b)
    report = audit.audit(pe)
    require(report.count("\nPASS\t") == 6, "expected six PE files")
    files["Win7-PE.txt"] = report.replace("\n","\r\n").encode()
    files["SHA256SUMS.txt"] = "".join(sha(v)+"  "+k+"\n" for k, v in sorted(files.items())).encode()
    return files


def pack(files, output):
    with zipfile.ZipFile(output, "x") as z:
        for k, data in sorted(files.items()):
            entry = zipfile.ZipInfo(NAME+"/"+k)
            entry.create_system = 3
            mode = 0o100755 if k.endswith((".sh",".exe")) or k.startswith("Linux/lean-") else 0o100644
            entry.external_attr = mode << 16
            z.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=5)
    with zipfile.ZipFile(output) as z:
        require(len(z.infolist()) == len(files), "wrong file count")
        for k, b in files.items():
            require(z.read(NAME+"/"+k) == b, k)
    print("Verified", len(files), "files", output.stat().st_size, "bytes", sha(output.read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("edges", "axioms", "linux", "tools", "verifier", "lib", "notices", "refs", "scratch", "out"):
        p.add_argument("--"+arg, type=Path, required=True)
    a = p.parse_args()
    with tempfile.TemporaryDirectory(dir=a.scratch) as folder:
        pack(content(a, Path(folder)), a.out)
