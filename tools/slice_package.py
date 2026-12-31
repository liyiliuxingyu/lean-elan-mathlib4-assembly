#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build and re-read the standalone cross-platform function extraction kit on Windows."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "tests/slice"
sys.path.insert(0, str(ROOT / "windows"))
import audit

DATA = json.loads((SRC / "expected.json").read_text("utf-8"))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(body):
    return sha256(body).hexdigest()


def same(body, h, description):
    require(digest(body) == h, description)
    return body


def checked(path, h):
    return same(path.read_bytes(), h, str(path))


def lines(rows):
    return ("\n".join(rows) + "\n").encode("ascii")


def run(where, *args):
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC") if k in os.environ}
    env.update(PATH=str(Path(env["SystemRoot"]) / "System32"), TEMP=str(where), TMP=str(where))
    subprocess.run(args, cwd=where, env=env, stdin=subprocess.DEVNULL, check=True, timeout=120)


def prepare(inputs, tmp):
    files = {}
    for key, h in DATA["inputs"].items():
        p = ROOT / "examples" if key == "Rebuilt.lean" else inputs
        files[key] = checked(p / key, h)
    for path in (inputs / "LICENSES").rglob("*"):
        if path.is_file():
            k = path.relative_to(inputs).as_posix()
            require(re.fullmatch(r"LICENSES/[A-Za-z0-9_/-]+", k), k)
            files[k] = path.read_bytes()
    for key in ("mathlib/mathlib/LICENSE", "sdk/lean4/LICENSE", "sdk/lean4/LICENSES"):
        require("LICENSES/" + key in files, "missing " + key)
    files["LICENSE.txt"] = (ROOT / "LICENSE").read_text("utf-8").rstrip("\n").encode("utf-8") + b"\n"
    for k in ("Win7-Test.cmd", "Linux.sh", "From-C.cmd", "From-C.sh", "README.txt",
              "expected.json", "xor3.s"):
        text = (SRC / k).read_text("utf-8")
        if k.endswith((".cmd", ".txt")):
            text = text.replace("\n", "\r\n")
        files[k] = text.encode("utf-8-sig" if k.endswith(".txt") else "ascii")
    win = tmp / "Windows"
    win.mkdir()
    # Stage only pinned tools. Never invoke programs from an unverified object directory.
    for target, tools in DATA["tools"].items():
        for tool, h in tools.items():
            k = target + "/" + tool
            body = checked(inputs / k, h)
            if tool == "slice.o":
                continue
            files[k] = body
            if target == "Windows":
                (win / tool).write_bytes(body)
    report = audit.audit(win)
    require("PASS: 6 binaries," in report, report)
    files["Win7-Audit.txt"] = report.replace("\n", "\r\n").encode("utf-8-sig")
    tool_rows, object_rows, call_rows = [], [], []
    dump = win / "lean-object-elf.exe"
    for target, tools in DATA["tools"].items():
        program = "lean-slice" + (".exe" if target == "Windows" else "")
        obj = inputs / target / "slice.o"
        dest = tmp / (target + ".s")
        run(tmp, dump, "--image", obj, dest)
        files["Sources/" + target + "/slice.s"] = dest.read_bytes()
        tool_rows.append(" ".join((target, tools["slice.o"], tools[program])))
    for key, data in DATA["objects"].items():
        p = inputs / "Objects" / key
        prefix = "Objects/" + key + "/"
        dest = tmp / (key.replace("/", "") + ".s")
        files[prefix + "Direct.o"] = checked(p / "Direct.o", data["sha256"])
        files[prefix + "Compiler.s"] = checked(p / "Compiler.s", data["compiler"])
        run(tmp, dump, "--image", p / "Direct.o", dest)
        files[prefix + "Recovered.s"] = checked(dest, data["assembly"])
        object_rows.append(key.replace("/", " ") + " " + data["sha256"])
    rows = {}
    for r in DATA["cases"]:
        target, level = r["target"], r["level"]
        key = target + level
        source = "Objects/" + target + "/Basic" + level + "/Direct.o"
        data = same(files[source], r["source"], key)
        lo = r["offset"]
        hi = lo + r["length"]
        code = data[lo:hi]
        require(code.hex() == r["code"] and digest(code) == r["sha"], key)
        template = inputs / "Templates" / (key + ".o")
        obj = checked(template, r["template"])
        dest = tmp / (key + ".s")
        run(tmp, dump, "--image", template, dest)
        start = r["origin"]
        end = start + r["length"]
        # Verify the rel32 call target, not the first padding byte after the entry.
        listing = dest.read_bytes()
        calls = re.findall(rb"^([0-9a-f]{8})\tcall\t(-?[0-9]+)$", listing, re.M)
        require(len(calls) == 1, key)
        site, rel = int(calls[0][0], 16), int(calls[0][1])
        require(obj[site] == 232 and site + 5 + rel == start, key)
        require(obj[start:end] == b"\x90" * len(code), key)
        same(obj[:start] + code + obj[end:], r["object"], key)
        before, hole, after = [], [], []
        for row in listing.splitlines(True):
            pos = -1 if row.startswith(b".image64 ") else int(row[:8], 16)
            (before if pos < start else after if pos >= end else hole).append(row)
        require(hole and all(b".nops" in line for line in hole) and
                int(hole[0][:8], 16) == start and int(after[0][:8], 16) == end, key)
        files["Calls/" + key + "/Start.inc"] = b"".join(before)
        files["Calls/" + key + "/End.inc"] = b"".join(after)
        part = tmp / (key + ".inc")
        run(tmp, win / "lean-slice.exe", inputs / source, r["name"], part, f"{start:08x}")
        body = checked(part, r["listing"]).decode("ascii").splitlines()
        require(len(body) == r["lines"], key)
        rows[key] = body
        call_rows.append(" ".join((target, level, f"{start:08x}", r["listing"],
                                   r["object"], r["program"])))
    require(len(object_rows) == 18 and len(rows) == 10, "reference coverage")
    files["Tools.txt"] = lines(tool_rows)
    files["Objects.txt"] = lines(object_rows)
    files["Calls.txt"] = lines(call_rows)
    page = (SRC / "Index.html").read_text("utf-8")
    content = json.dumps({"data": DATA, "rows": rows}, ensure_ascii=True, separators=(",", ":"))
    require(page.count("/*INJECT*/null") == 1, "viewer data slot")
    files["Index.html"] = page.replace("/*INJECT*/null", content.replace("<", "\\u003c")).encode()
    files["Core.sha256"] = lines(f"{digest(files[k])}  {k}" for k in sorted(files))
    return files


def package(inputs, out):
    with tempfile.TemporaryDirectory(dir=out.parent) as folder:
        files = prepare(inputs, Path(folder))
    with zipfile.ZipFile(out, "x") as z:
        for k, body in sorted(files.items()):
            entry = zipfile.ZipInfo("LeanAsm-Slice/" + k, (2026, 12, 31, 0, 0, 0))
            executable = k.startswith("Linux/") or k.endswith(".sh")
            entry.create_system = 3
            entry.external_attr = (0o100755 if executable else 0o100644) << 16
            z.writestr(entry, body, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(out) as z:
        require(z.namelist() == ["LeanAsm-Slice/" + k for k in sorted(files)], "zip names")
        for k, body in files.items():
            require(z.read("LeanAsm-Slice/" + k) == body, k)
    print(out.name, len(files), "files", out.stat().st_size, digest(out.read_bytes()))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--inputs", required=True, type=Path)
    cli.add_argument("--out", required=True, type=Path)
    a = cli.parse_args()
    package(a.inputs.resolve(strict=True), a.out.resolve())
