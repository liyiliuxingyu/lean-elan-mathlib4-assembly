#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Collect the two tested CLI programs, exact Lean inputs and unsigned controls."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import zipfile

from build_shelf import ROOT, SCALAR, census, IDLE, types, digest, require
from check_shelf import C_HASH, GOLD_HASH, INPUT_HASH
sys.path.insert(0, str(ROOT/"windows"))
import audit

NAME = "LeanAsm-216"
PLAN = "14d127523e393fd5fc9edfde68ea3024a9bc325dbefdeaafb28114d343b00e98"
LAYOUT = ("d4c07b40f428576cab347c2649f3cfc43e3ccb42fd2f372ac2af7da47f27c399",
          "22f86284c468dcc3abf7ff5a868eacedf7af11701e62ac4ae0e8ef5c5738aff6")
WIDGET = "ad9b49e146566a1552956e89525ff3784660da014027d06e9e5eda6df88ceb4d"
PROBES = ("d783cd76621e491011602ec5a6b8bae7547c87b05547f0f0232c11a9fd196a14",
          "8082f78d540f874f32fd7e4d1e46d3c5f0c2a54fde2b2e1c13e1c25adab4be5c")


def crlf(text):
    return text.replace("\r\n", "\n").replace("\n", "\r\n").encode()


def get(path, sha):
    data = path.read_bytes()
    require(digest(data) == sha, path)
    return data



def explorer(rows, files):
    data = []
    for row in rows:
        signature = row["signature"]
        ret, args = types(signature)
        both = None
        if row["id"] not in IDLE:
            both = [files[os_name+"/Records/"+row["key"]+".s"].decode("ascii")
                    for os_name in ("Windows", "Linux")]
        data.append(dict(i=row["id"], m=row["module"], n=row["name"], r=int(ret[4:-2]),
                         w=[int(x[4:-2]) for x in args], t=signature, d=both))
    template = (SCALAR/"shelf/Index.html").read_text(encoding="utf8")
    payload = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
    for marker, content in (("DATA", payload), ("ENGINE", (SCALAR/"shelf/engine.js").read_text(encoding="utf8")),
                            ("APP", (SCALAR/"shelf/app.js").read_text(encoding="utf8"))):
        token = "@@"+marker+"@@"
        require(template.count(token) == 1 and "</script" not in content.lower(), marker)
        template = template.replace(token, content)
    return template.encode("utf8")

def collect(a):
    base = a.modules.resolve(strict=True)
    rows = census([base])
    files = {"LICENSE": (ROOT/"LICENSE").read_bytes(),
             "Lean-LICENSE": get(a.lean_notices/"LICENSE",
                                 "e872b4a399a9cd078babf679143a42d6277bc1ee152b6e286ea95b4cee8e227f"),
             "Lean-LICENSES": get(a.lean_notices/"LICENSES",
                                  "a064cac877128fb0ff3ce1caa858eb3a9ef57755885c5a7689642bbacaef0017"),
             "Mathlib-LICENSE": get(a.mathlib/"LICENSE",
                                    "b40930bbcf80744c86c46a12bc9da056641d722716c378f5659b9e555ef833e1"),
             "Plan.json": get(base/"Plan.json", PLAN),
             "Lean/widget/js/makeEditLink.js": get(base/"widget/js/makeEditLink.js", WIDGET),
             "Control/Inputs.txt": get(a.control/"Inputs.txt", INPUT_HASH),
             "Control/Golden.txt": get(a.control/"Golden.txt", GOLD_HASH),
             "Control/Control.c": get(a.control/"Control.c", C_HASH),
             "Control/Rejected.txt": b"68 1 0\n204 0 1\n",
             "Shelf.s": (SCALAR/"Shelf.s").read_bytes().replace(b"\r\n", b"\n"),
             "README.txt": b"\xef\xbb\xbf"+crlf((SCALAR/"Shelf.txt").read_text(encoding="utf8")),
             "Full.cmd": crlf((ROOT/"windows/Shelf-Full.cmd").read_text()),
             "Test-216.sh": (ROOT/"linux/Shelf-Test.sh").read_bytes().replace(b"\r\n", b"\n")}
    for pkg in ["batteries", "importGraph", "aesop", "plausible", "proofwidgets"]:
        files[pkg+"-LICENSE"] = get(a.mathlib/".lake/packages"/pkg/"LICENSE",
                                    "c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4")
    work = []
    for info in json.loads(files["Plan.json"]):
        name, k = info["module"], info["id"]
        require(re.fullmatch("[A-Za-z0-9_/]+", name), name)
        for suffix, key, group in ((".lean", "source", "Lean"), (".c", "expected", "C")):
            path = name+suffix
            files[group+"/"+path] = get(base/path, info[key])
        if info["setup"]:
            files["Setup/"+k+".json"] = get(base/(k+".json"), info["setup"])
        work.append(k+" "+name.replace("/", "\\")+(" setup" if info["setup"] else " -")+"\n")
    files["Modules.txt"] = crlf("".join(work))
    for k in ["Index.txt", "Examples.txt", "Expected.txt", "Registry.inc"]:
        files[k] = (a.windows/k).read_bytes()
        require(files[k] == (a.linux/k).read_bytes(), k)
    tasks, keys = [], []
    for row in rows:
        if row["id"] in IDLE:
            continue
        keys.append(row["key"])
        target = row["path"].relative_to(base).as_posix()
        dep = row["provider"]
        extra = dep.relative_to(base).as_posix() if dep else "-"
        task = " ".join((row["key"], row["compiler"], row["name"], target, extra))
        require(re.fullmatch("[A-Za-z0-9_ ./-]+", task), task)
        tasks.append(task+"\n")
    groups = " ".join(f"--group {k} {k}.o --end" for k in keys)
    text = (ROOT/"windows/Shelf-Test.cmd").read_text()
    require(text.count("@@GROUPS@@") == 1 and len(groups) < 7000, "Windows command line")
    files["Win7-Test.cmd"] = crlf(text.replace("@@GROUPS@@", groups))
    compilers = ["lean-c-"+k for k in ["tags", "pair", "closed", "ctz", "chars"]]
    with zipfile.ZipFile(a.extern) as z:
        for n, (platform, folder) in enumerate([("Windows/", a.windows), ("Linux/", a.linux)]):
            suffix = "" if n else ".exe"
            part = "RootProbe"+suffix
            probe = z.read("LeanAsm-Extern/"+platform+part)
            require(digest(probe) == PROBES[n], part)
            files[platform+part] = probe
            jobs = "".join(tasks)
            files[platform+"Jobs.txt"] = jobs.encode() if n else crlf(jobs.replace("/", "\\"))
            native = get(folder/"Native.txt", LAYOUT[n])
            files[platform+"Native.txt"] = native
            for record in [*keys, "Entry", "Link", *([] if n else ["Hash"])]:
                path = "Records/"+record+".s"
                files[platform+path] = (folder/path).read_bytes()
            for line in native.decode().splitlines():
                sha, name = line.split()
                if not name.endswith(".o"):
                    files[platform+name] = get(folder/name, sha)
            tools = folder if n else a.tools
            for name in compilers+["lean"]+(["lean-assemble-scalar"] if n else ["lean-assemble", "lean-link"]):
                program = name+suffix
                files[platform+program] = (tools/program).read_bytes()
    with tempfile.TemporaryDirectory() as td:
        for key, value in files.items():
            if key.endswith(".exe"):
                (Path(td)/Path(key).name).write_bytes(value)
        report = audit.audit(Path(td))
        require(report.count("\nPASS\t") == 11, "eleven Windows images")
        files["Windows/Win7-PE.txt"] = crlf(report)
    files["Index.html"] = explorer(rows, files)
    files["SHA256SUMS.txt"] = "".join(f"{digest(v)}  {k}\n" for k, v in sorted(files.items())).encode()
    return files


def package(files, output):
    require(output.suffix.lower() == ".zip" and not os.path.lexists(output), "use a new ZIP")
    with zipfile.ZipFile(output, "x") as z:
        for k, data in sorted(files.items()):
            entry = zipfile.ZipInfo(NAME + "/" + k)
            entry.create_system = 3
            executable = (k.startswith("Linux/") and "." not in k) or k.endswith((".sh", ".exe"))
            entry.external_attr = (0o100755 if executable else 0o100644) << 16
            z.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(output) as z:
        require(len(z.infolist()) == len(files), "wrong member count")
        for k, data in files.items():
            require(z.read(NAME+"/"+k) == data, k)
    print("Verified", len(files), "files", digest(output.read_bytes()))



if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for flag in ("modules", "tools", "windows", "linux", "control",
                 "lean-notices", "mathlib", "extern", "out"):
        p.add_argument("--"+flag, type=Path, required=True)
    args = p.parse_args()
    package(collect(args), args.out)
