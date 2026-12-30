#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Create and verify the Windows/Linux offline axiom index."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

from axiom_data import build as export_data
from axiom_routes import Graph
from check_axioms import GROUPS, HEADER, compare, execute, require, sha

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT/"tests/axioms"
sys.path.insert(0, str(ROOT/"windows"))
import audit

NAME = "LeanAsm-Axioms"


def dos(p):
    return p.read_text(encoding="utf-8").replace("\n", "\r\n").encode()


def lines(rows):
    return "".join("\t".join(map(str, r))+"\n" for r in rows).encode()


def run(*args):
    p = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, check=True, timeout=600)
    require(not p.stderr, (args, p.stderr[:100]))
    return p.stdout


def check_samples(tool, a, files, root):
    g = a.graphs
    masks, table = execute(tool, g/"Init.bin", root, "Init")
    sample = compare("Init", a.sample, g/"Init.bin", masks, table)
    require((sample["constants"], sample["statements"]) == (4504, 662), sample)
    files["Expected/Init.tsv"] = table.read_bytes()
    files["Expected/Init.txt"] = (sample["masks"]+"\n").encode()
    files["Expected/Init.json"] = (json.dumps(sample, sort_keys=True, indent=2)+"\n").encode()
    files["Graphs/Init.bin"] = (g/"Init.bin").read_bytes()
    tables = {"Init": table.read_bytes().splitlines(keepends=True)[1:]}
    for k in ("Mathlib", "Lake"):
        tables[k] = (a.inventory/(k+".table")).read_bytes().splitlines(keepends=True)[1:]
    for dest, group, row in [("Add", "Mathlib", 965), ("Other", "Lake", 1730)]:
        expected = HEADER+tables[group][row]
        require(run(tool, "--show", str(row), g/(group+".bin")) == expected, dest)
        files["Expected/"+dest+".tsv"] = expected
    same = HEADER+b"".join(r for r in tables["Mathlib"] if b"List.zipWith.eq_def" in r)
    require(run(tool, "--find", "List.zipWith.eq_def", g/"Mathlib.bin") == same, "same")
    files["Expected/Same.tsv"] = same
    demo = Graph(files["Graphs/Mathlib.bin"])
    tiny = Graph(files["Graphs/Init.bin"])
    routes = json.loads((a.routes/"Mathlib.json").read_bytes())
    for dest, k, row, ax in [("Choice","Mathlib",1438,"Classical.choice"),
                              ("Prime","Mathlib",213440,"Classical.choice"),
                              ("Quot","Init",7,"Quot.sound"), ("Ext","Init",240,"propext")]:
        model = demo if k == "Mathlib" else tiny
        cert = run(tool, "--routes", ax, g/(k+".bin"))
        if k == "Mathlib":
            require(sha(cert) == routes[ax][1], dest)
            files["Expected/Next.sha256"] = (sha(cert)+"\n").encode()
        model.check(ax, cert, masks.read_bytes() if k == "Init" else (a.inventory/"Mathlib.masks").read_bytes())
        hops = memoryview(cert).cast("I")
        v = model.n+row
        trace = [[0, v, "s", model.names[model.nodes[4*v+3]]]]
        while v != model.axes[ax]:
            v = hops[v]
            require(v < model.n and len(trace) < 1024, dest)
            trace.append([len(trace), v, chr(model.nodes[4*v+3]), model.names[v]])
        answer = HEADER+tables[k][row]+b"step\tvertex\tkind\tdeclaration\n"+lines(trace)
        require(run(tool, "--path", str(row), ax, g/(k+".bin")) == answer, dest)
        files["Expected/"+dest+".tsv"] = answer


def content(a, tmp):
    files = {"LICENSE": (ROOT/"LICENSE").read_bytes(),
             "README.txt": b"\xef\xbb\xbf"+dos(UI/"Guide.txt"),
             "Win7-Test.cmd": dos(ROOT/"windows/Axioms-Test.cmd"),
             "Test-Axioms.sh": (ROOT/"linux/Axioms-Test.sh").read_text(encoding="utf-8").encode()}
    for k in ("Index.html","View.js","View.css"):
        files[k] = (UI/k).read_text(encoding="utf-8").encode()
    for k in ("lean-axioms.s", "axioms-graph.inc", "axioms-query.inc",
              "axioms-routes.inc", "axioms-io.inc"):
        files["Sources/LeanAsm/"+k] = (ROOT/"lean4"/k).read_text(encoding="utf-8").encode()
    files["Sources/LeanAsm/sha256.s"] = (ROOT/"mathlib4/sha256.s").read_text(encoding="utf-8").encode()
    files["Sources/Lean/AxiomEdges.lean"] = (ROOT/"tests/v5/AxiomEdges.lean").read_text(encoding="utf-8").encode()
    for path in sorted(a.notices.rglob("*")):
        if path.is_file() and path.name in ("LICENSE","LICENSES"):
            files["LICENSES/"+path.relative_to(a.notices).as_posix()] = path.read_bytes()
    require(sum(k.startswith("LICENSES/") for k in files) >= 12, "need notices for all packages")
    tool = (a.windows/"lean-axioms.exe").resolve(strict=True)
    files["Windows/lean-axioms.exe"] = tool.read_bytes()
    require(tool.read_bytes() == (a.windows/"Native"/tool.name).read_bytes(), "native link")
    for k in ("lean-assemble.exe", "lean-link.exe", "lean-object.exe"):
        files["Windows/"+k] = (a.tools/k).read_bytes()
    files["Windows/VerifyAssembly.exe"] = a.verifier.read_bytes()
    for k in ("axioms.s", "sha256.s", "OBJECTS.txt", "IMAGE.txt"):
        files["Sources/Windows/"+k] = (a.windows/"Sources"/k).read_bytes()
    require(sha(tool.read_bytes()) == files["Sources/Windows/IMAGE.txt"].decode().strip(), "pin")
    for k in ("lean-axioms", "lean-assemble", "lean-object"):
        b = (a.linux/k).read_bytes()
        require(b[:7] == b"\x7fELF\x02\x01\x01" and b[16:20] == b"\x02\0\x3e\0", k)
        files["Linux/"+k] = b
    for k in ("axioms.s", "pack-sha256.s"):
        files["Sources/Linux/"+k] = (a.linux/k).read_bytes()

    info = json.loads((a.inventory/"Inventory.json").read_bytes())
    files["Inventory.json"] = (a.inventory/"Inventory.json").read_bytes()
    files["Contexts.tsv"] = lines([["module","theorem","group","id","axioms",
                                    "other_group","other_id","other_axioms"]]+info["cross_graph_changes"])
    for k in GROUPS:
        report = info["source_graphs"][k]
        src = a.graphs/(k+".bin")
        require(sha(src.read_bytes()) == report["graph"], k)
        files["Graphs/"+src.name] = src.read_bytes()
        masks = run(tool, "--masks", src)
        require(sha(masks) == report["masks"] and masks == (a.inventory/(k+".masks")).read_bytes(), k)
        require(sha((a.inventory/(k+".table")).read_bytes()) == report["table"], k)
        files["Expected/"+k+".txt"] = (report["masks"]+"\n").encode()
    check_samples(tool, a, files, tmp)
    export_data(a.inventory, a.graphs, a.routes, tmp/"Data")
    for f in sorted((tmp/"Data").glob("*.js")):
        files["Data/"+f.name] = f.read_bytes()

    pe = tmp/"PE"
    pe.mkdir()
    for k, b in files.items():
        require(re.fullmatch("[A-Za-z0-9._/-]+", k) and ".." not in k and b, k)
        if k.endswith(".exe"):
            (pe/Path(k).name).write_bytes(b)
    report = audit.audit(pe)
    require(report.count("\nPASS\t") == 5, "expected five PE files")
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
    for arg in ("windows", "linux", "tools", "verifier", "notices", "graphs", "inventory",
                "routes", "sample", "scratch", "out"):
        p.add_argument("--"+arg, type=Path, required=True)
    a = p.parse_args()
    with tempfile.TemporaryDirectory(dir=a.scratch) as folder:
        pack(content(a, Path(folder)), a.out)
