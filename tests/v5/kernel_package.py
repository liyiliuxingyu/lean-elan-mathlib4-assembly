#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Assemble and verify a standalone comparison kit using trusted local builds."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "windows"))
import audit  # noqa: E402

NAME = "LeanAsm-Kernel"
EXPECTED = {
    "prior-nat": "ac177a4fb12adc53cd1e48dc529e4effaf97990b3d077ff4bbcb94076af8304e",
    "current-nat": "17a334002c18880d46c9ea4091d0599d3aa5bdfe3a4c28e2832aa3ace3b8dc3a",
    "prior-cases": "f6603777da81877b368d5de93493b133a7cc67167e1956dcfc9e60311005d579",
    "current-cases": "e5474ee9c243cef4dc83fb1b5f607a04cef799deb71acc765e794ab380b96a15",
    "library": "662467f545f3970f4f3cfa68159610c4f52aee1940f234dc7ba11af2079ccc06",
}
SAMPLES = {
    "Collisions.lean": "4a1236b81de6968b371383dd6843806cf6faab8172710831760861925ae03856",
    "Collisions.olean": "533a388839f15cbef5b5dbb846852deda38b528f076cf736c3e03cc34e88c04f",
    "Collisions.olean.server": "6205c8390abb7a46bf23acabf2c3cc1a76b0ba3a3ae0312da1236cd54f3cefc6",
    "Collisions.olean.private": "d69608fe208b7249f94e5ae588b0ea2087f78e8a9c17bda7773be55a3bd36b0c",
}


def require(ok, what):
    if not ok:
        raise ValueError(what)


def digest(data):
    return sha256(data).hexdigest()


def pinned(path, stamp):
    data = path.read_bytes()
    require(digest(data) == stamp, f"unexpected input {path}")
    return data


def sources(files, key):
    name = "Source/" + key
    if name in files:
        return
    require(re.fullmatch(r"lean4/[\w-]+\.(inc|s)", key), key)
    source = (ROOT / key).read_text("utf-8")
    files[name] = source.encode("utf-8")
    for inc in re.findall(r'^\s*\.include\s+"([^"]+)"', source, re.M):
        sources(files, inc)


def generate(files, tmp):
    # Use the host's actual executable format. Both native tests replay these
    # same five transcripts, including diagnostics and declaration order.
    for key, value in files.items():
        dest = tmp / key
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_bytes(value)
    env = dict(os.environ, LEAN_PATH="examples", PATH="")
    current, prior = (("Windows/lean-v5-check.exe", "Windows/previous.exe") if os.name == "nt"
                      else ("Linux/lean-v5-check", "Linux/previous"))
    if os.name != "nt":
        for key in (current, prior):
            (tmp / key).chmod(0o755)

    def report(name, program, args, rc, data=b""):
        proc = subprocess.run([tmp / program, "--explain", *args, "--lean-path"],
                              cwd=tmp, env=env, input=data, capture_output=True, timeout=300)
        require((proc.returncode, proc.stderr) == (rc, b""), (name, proc.returncode, proc.stderr[:120]))
        require(digest(proc.stdout) == EXPECTED[name], f"different proof report {name}")
        files[f"reports/{name}.tsv"] = proc.stdout

    for key, program in (("prior", prior), ("current", current)):
        report(key + "-nat", program, ["examples/Init/Data/Nat/Basic.olean", "--all"], 1)
        report(key + "-cases", program, ["examples/Collisions.olean", "--all"], int(key == "prior"))
    report("library", current, ["--library"], 1, files["modules.nul"])
    audit_text = audit.audit(tmp / "Windows")
    require("PASS: 2 binaries, 3 system DLLs, 53 unique imports." in audit_text, "PE audit")
    files["Win7-PE.txt"] = audit_text.replace("\n", "\r\n").encode("ascii")


def package(a):
    files = {}
    for k, path in (("lean-v5-check.exe", a.win), ("previous.exe", a.previous_win)):
        files["Windows/" + k] = path.read_bytes()
    for k, path in (("lean-v5-check", a.elf), ("previous", a.previous_elf)):
        elf = path.read_bytes()
        require(elf[:7] == b"\x7fELF\x02\x01\x01" and elf[16:20] == b"\x02\0>\0",
                f"expected Linux x86-64 executable {k}")
        files["Linux/" + k] = elf
    manifest = (HERE / "NAT_INPUTS.txt").read_text("ascii").encode("ascii")
    require(digest(manifest) == "3d777a5affefc4e27ecd79ea07a00b3c79bde0b4f722fa618ab9569b9381b322",
            "wrong Nat import closure")
    for row in manifest.decode("ascii").splitlines():
        stamp, k = row.split("  ")
        files["examples/" + k] = pinned(a.lib / k, stamp)
    for k, stamp in SAMPLES.items():
        files["examples/" + k] = pinned(a.cases / k, stamp)
    files["modules.nul"] = b"Init.Data.Nat.Basic\0Collisions\0"
    files["Lean-LICENSE.txt"] = pinned(a.notices / "LICENSE",
                                       "8b28515ffffc5c0fe2807d8ae3735b00b324d9b7ce807dd63ff6ac8922fbce7e")
    files["Lean-NOTICES.txt"] = pinned(a.notices / "LICENSES",
                                       "0b3a608e1a0026e69d27a994a57717e2a31d0540104a86b4cdd1134f46f304aa")
    files["LICENSE"] = (ROOT / "LICENSE").read_text("utf-8").encode("utf-8")
    files["Win7-Test.cmd"] = (ROOT / "windows/Kernel-Test.cmd").read_text("ascii").replace("\n", "\r\n").encode()
    files["Test-Kernel.sh"] = (ROOT / "linux/Kernel-Test.sh").read_text("ascii").encode()
    files["README.txt"] = (HERE / "Kernel.txt").read_text("utf-8").replace("\n", "\r\n").encode("utf-8-sig")
    for name in ("core-check.s", "core-check-test.s"):
        sources(files, "lean4/" + name)
    with tempfile.TemporaryDirectory(dir=a.scratch.resolve(strict=True)) as temp:
        generate(files, Path(temp))
    files["SHA256SUMS.txt"] = "".join(f"{digest(v)}  {k}\n" for k, v in sorted(files.items())).encode()
    executable = {"Linux/previous", "Linux/lean-v5-check", "Test-Kernel.sh"}
    output = a.out
    with zipfile.ZipFile(output, "x") as z:
        for key, data in sorted(files.items()):
            info = zipfile.ZipInfo(NAME + "/" + key)
            info.create_system = 3
            info.external_attr = (0o100755 if key in executable else 0o100644) << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(output) as z:
        require(z.namelist() == [NAME + "/" + k for k in sorted(files)], "unexpected members")
        for k, body in files.items():
            info = z.getinfo(NAME + "/" + k)
            require(bool((info.external_attr >> 16) & 0o111) == (k in executable), k)
            require(z.read(info) == body, k)
    print("Verified", len(files), "files", output.stat().st_size, digest(output.read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("win", "previous-win", "elf", "previous-elf", "lib", "cases", "notices", "scratch", "out"):
        p.add_argument("--" + arg, type=Path, required=True)
    package(p.parse_args())
