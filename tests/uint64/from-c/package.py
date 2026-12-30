#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Bundle two native readers, a fixed Lean compiler sample and the Windows rebuild."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import sys
import tempfile
import zipfile

from c_output import reference, require

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT/"windows"))
import audit

NAME = "LeanAsm-From-C"


def digest(data):
    return sha256(data).hexdigest()


def windows(file):
    return file.read_text(encoding="ascii").replace("\n", "\r\n").encode()


def collect(out, tools, linux, example):
    files = {"LICENSE": (ROOT/"LICENSE").read_bytes(),
             "README.txt": b"\xef\xbb\xbf" + (HERE/"Guide.txt").read_text(encoding="utf-8").replace("\n", "\r\n").encode(),
             "Test-C.sh": (HERE/"Test-C.sh").read_text(encoding="ascii").encode(),
             "Win7-Test.cmd": windows(HERE/"Win7-Test.cmd")}
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        names = reference(work, {}, HERE/"Arith.lean", None, example)
        for key in names:
            files["Example/"+key] = (work/key).read_bytes()
    raw = files["Example/Arith.c"]
    old, new = b"v___x_4_ = 3ULL;", b"v___x_4_ = 5ULL;"
    require(old in raw and raw.index(b" l_mix(uint64_t v_") < raw.index(old) <
            raw.index(b"return v___x_6_;"), "unexpected multiplication")
    files["Example/Changed.c"] = raw.replace(old, new, 1)
    mix, = [s for s in files["Example/Arith.lean"].splitlines() if s.startswith(b"def mix ")]
    files["Example/Mix.lean"] = mix + b"\n"
    files["Example/Answers.txt"] = b"22\n32\n133\n17\n7\n"
    for name in ["lean", "lean-object", "lean-assemble", "lean-link"]:
        files["Windows/"+name+".exe"] = (tools/(name+".exe")).read_bytes()
    image = (out/"lean-c-u64.exe").read_bytes()
    require((out/"Native/lean-c-u64.exe").read_bytes() == image, "different Windows reader")
    files["Windows/lean-c-u64.exe"] = image
    inventory = ""
    for k in ["system", "main", "uint64-compiler"]:
        obj = (out/(k+".o")).read_bytes()
        require(obj == (out/"Native"/(k+".o")).read_bytes(), k)
        inventory += k + " " + digest(obj) + "\n"
        files["Sources/"+k+".s"] = (out/"Sources"/(k+".s")).read_bytes()
    for name, data in [("OBJECTS.txt", inventory), ("IMAGE.txt", digest(image)+"\n")]:
        require((out/"Sources"/name).read_bytes() == data.encode(), name)
        files["Sources/"+name] = data.encode()
    with tempfile.TemporaryDirectory() as folder:
        for k, data in files.items():
            if k.startswith("Windows/"):
                (Path(folder)/Path(k).name).write_bytes(data)
        report = audit.audit(Path(folder))
        require(report.count("\nPASS\t") == 5, "missing Windows program")
        files["Windows/Win7-PE.txt"] = report.replace("\n", "\r\n").encode()
    for k in ("lean", "lean-c-u64"):
        data = (linux/k).read_bytes()
        require(data[:6] == b"\x7fELF\x02\x01" and data[18:20] == b"\x3e\x00", k)
        files["Linux/"+k] = data
    files["SHA256SUMS.txt"] = "".join(f"{digest(v)}  {k}\n" for k, v in sorted(files.items())).encode()
    return files


def package(files, output):
    require(output.suffix.lower() == ".zip" and not os.path.lexists(output), "use a new ZIP")
    with zipfile.ZipFile(output, "x") as z:
        for k, data in sorted(files.items()):
            entry = zipfile.ZipInfo(NAME + "/" + k)
            entry.create_system = 3
            executable = k.startswith("Linux/") or k.endswith((".sh", ".exe"))
            entry.external_attr = (0o100755 if executable else 0o100644) << 16
            z.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(output) as z:
        require(len(z.infolist()) == len(files), "wrong member count")
        for k, data in files.items():
            require(z.read(NAME+"/"+k) == data, k)
    print("Verified", len(files), "files", digest(output.read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for flag in ("win", "tools", "linux", "sample", "out"):
        p.add_argument("--"+flag, required=True, type=Path)
    a = p.parse_args()
    package(collect(a.win, a.tools, a.linux, a.sample), a.out)
