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
    "prior-prelude": "b4d9b462eabe8b95ac73cde304155a77c8bc08d55ce4f7c331f174eca0732989",
    "current-prelude": "1cb952dcf350933f4235b07a77310eb50d2b99d57be7205ce69edc59083c3994",
    "prior-nat": "e26092d0592b217bfe663fbd9ddcb96c2ca9636df6953c752dcd1dd1ff0f0ee0",
    "current-nat": "6025b491a7ea266b688a1831bcf8a82b26e3d0c3c6f4dfe2a9ba0b3142d001c3",
    "prior-history": "69dc208d0fc92c4f538d006aaf48c689d0aaa2ed6f712c09313ab09a76640d61",
    "current-history": "69dc208d0fc92c4f538d006aaf48c689d0aaa2ed6f712c09313ab09a76640d61",
    "prior-cases": "e5474ee9c243cef4dc83fb1b5f607a04cef799deb71acc765e794ab380b96a15",
    "current-cases": "e5474ee9c243cef4dc83fb1b5f607a04cef799deb71acc765e794ab380b96a15",
    "library": "db4a76abf1ed24ac4224639fa6dbf2c72b39ef49386442c9e5a1a2117d726e9e",
}
HISTORY = {
    "History.lean": "d455a35bf095efd16e08ea85402589354ab1073357e1bf13757c96c8f26c9e64",
    "History.olean": "8f61b17ca7f5402a9d41cd4649a2efbb4d6e26055ea0dfe5499e94d6b0c1a8dd",
    "History.olean.private": "d5196e941fcdac2107d26ea96792e196e9099ddfff171c7976e69b1e9568b76e",
    "History.olean.server": "3c12a40c9d1d683045501a2663d25ae92eeb6523d7ddddbc64ff9a3cef86281c",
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
    require(re.fullmatch(r"(?:lean4|mathlib4)/[\w-]+\.(inc|s)", key), key)
    source = (ROOT / key).read_text("utf-8")
    files[name] = source.encode("utf-8")
    for inc in re.findall(r'^\s*\.include\s+"([^"]+)"', source, re.M):
        if "/" not in inc:
            choices = [prefix + "/" + inc for prefix in ("lean4", "mathlib4")
                       if (ROOT / prefix / inc).is_file()]
            require(len(choices) == 1, ("missing or ambiguous include", inc))
            inc, = choices
        sources(files, inc)


def generate(files, tmp):
    # Use the host's actual executable format. Both native tests replay these
    # same nine transcripts, including diagnostics and declaration order.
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
        report(key + "-prelude", program, ["examples/Init/Prelude.olean", "--all"], 1)
        report(key + "-nat", program, ["examples/Init/Data/Nat/Basic.olean", "--all"], 1)
        report(key + "-history", program, ["examples/History.olean", "--all"], 0)
        report(key + "-cases", program, ["examples/Collisions.olean", "--all"], 0)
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
    for k, stamp in HISTORY.items():
        files["examples/" + k] = pinned(a.history / k, stamp)
    files["modules.nul"] = b"Init.Prelude\0Init.Data.Nat.Basic\0History\0Collisions\0"
    files["Lean-LICENSE.txt"] = pinned(a.notices / "LICENSE",
                                       "8b28515ffffc5c0fe2807d8ae3735b00b324d9b7ce807dd63ff6ac8922fbce7e")
    files["Lean-NOTICES.txt"] = pinned(a.notices / "LICENSES",
                                       "0b3a608e1a0026e69d27a994a57717e2a31d0540104a86b4cdd1134f46f304aa")
    files["LICENSE"] = (ROOT / "LICENSE").read_text("utf-8").encode("utf-8")
    files["Win7-Test.cmd"] = (ROOT / "windows/Kernel-Test.cmd").read_text("ascii").replace("\n", "\r\n").encode()
    files["Test-Kernel.sh"] = (ROOT / "linux/Kernel-Test.sh").read_text("ascii").encode()
    files["README.txt"] = (HERE / "Kernel.txt").read_text("utf-8").replace("\n", "\r\n").encode("utf-8-sig")
    for name in ("cache-check.s", "core-check.s", "core-check-test.s", "core-key-test.s"):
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
    for arg in ("win", "previous-win", "elf", "previous-elf", "lib", "cases", "history", "notices", "scratch", "out"):
        p.add_argument("--" + arg, type=Path, required=True)
    package(p.parse_args())
