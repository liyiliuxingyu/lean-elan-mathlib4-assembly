#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run the modern Windows test suite on trusted local builds only."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "windows"))
from link_assembly import canonical, digest, environment, hash_path, require

GOOD = """import Lean
theorem swapAsm (p q : Prop) : (p ∧ q) → q ∧ p := by
  intro h
  exact ⟨h.2, h.1⟩
#check swapAsm
""".encode()
BAD = b"theorem reject (p q : Prop) (hp : p) : q := hp\n"
NUMBERS = [*range(256), 256, 257, 2**32 - 1, 2**63, 2**64 - 1, 2**64, 2**64 + 65, 10**80]


def expected(values):
    lines = []
    for number in values:
        x = number % 2**64
        b = x % 256
        upper, lower, digit = 65 <= b <= 90, 97 <= b <= 122, 48 <= b <= 57
        alpha, even = upper or lower, x % 2 == 0
        carry = even + upper + lower >= 2
        xor3 = even ^ (alpha or digit) ^ digit
        lines.append(f"{x} {b} {alpha} {digit} {carry} {xor3}\n".lower())
    return "".join(lines).encode("ascii")


def inventory(folder):
    meta = json.loads((folder / "LINK.json").read_bytes())
    require(meta["schema"] == 1 and meta["platform"] == "windows", "unexpected manifest")
    require(meta["executable"] in meta["files"], "untracked executable")
    for name, checksum in meta["files"].items():
        require(Path(name).name == name and hash_path(folder / name) == checksum,
                "changed artifact " + name)
    require(not any("lean" in name for name in meta["imports"]), "unexpected Lean DLL")
    return meta


def run_suite(args, tmp):
    builds = args.build.resolve(strict=True)
    tc = args.toolchain.resolve(strict=True)
    system = Path(os.environ["SystemRoot"]) / "System32"
    env = environment(tc, system, args.mathlib.resolve(strict=True), tmp)
    env["PATH"] = str(system)
    bare = {k: v for k, v in env.items() if not k.startswith("LEAN_")}
    records = {}
    for item in ("frontend", "self", "probe", "everything", "repeat", "lake"):
        records[item] = inventory(builds / item)
    require(len({r["archive_sha256"] for r in records.values()}) == 1, "inconsistent archive")
    for first, second in [("frontend", "self"), ("everything", "repeat")]:
        require(records[first] == records[second], "different repeat build " + first)
    require(records["everything"]["mathlib"] == 8803, "expected this snapshot's 8,803 Mathlib modules")

    results = {}

    def check(tag, exe, argv, code=0, stdin=b"", use=env):
        p = subprocess.run([exe, *argv], cwd=tmp, env=use, input=stdin,
                           timeout=1800, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        out = p.stdout.replace(b"\r\n", b"\n")
        require(p.returncode == code,
                f"{tag}: unexpected code {p.returncode} {(out + p.stderr)[:400]!r}")
        if code == 0:
            require(not p.stderr, f"{tag}: unexpected stderr {p.stderr[:300]!r}")
        results[tag] = dict(code=p.returncode, stdout_sha256=digest(out))
        print("PASS", tag, flush=True)
        return out

    for key in ("Probe", "Everything"):
        shutil.copyfile(HERE / (key + ".lean"), tmp / (key + ".lean"))
    (tmp / "Good.lean").write_bytes(GOOD)
    (tmp / "Bad.lean").write_bytes(BAD)
    shutil.copyfile(ROOT / "windows/AsmFrontend.lean", tmp / "AsmFrontend.lean")
    official, frontend = tc / "bin/lean.exe", builds / "frontend/asm-lean.exe"
    for flag in ("--version", "--githash", "--short-version"):
        stock = check("lean " + flag, official, [flag])
        require(stock.strip() and check("frontend " + flag, frontend, [flag]) == stock, flag)
    require(b"asm-lean" in check("help", frontend, ["--help"]), "help")
    for bad in (["--unknown"], ["-o"], ["--run"], []):
        check("bad arguments " + " ".join(bad), frontend, bad, 2)
    require(b"swapAsm" in check("stdin", frontend, ["--stdin"], stdin=GOOD), "stdin result")
    invalid = check("reject", frontend, ["Bad.lean"], 1)
    require(b"Type mismatch" in invalid, "wrong reason for rejecting proof")
    proof = check("proof", frontend, ["-o", "Good.olean", "-i", "Good.ilean", "Good.lean"])
    require(b"swapAsm" in proof and all((tmp / p).stat().st_size for p in ["Good.olean", "Good.ilean"]),
            "correct proof or metadata missing")
    for key in ("Probe", "AsmFrontend"):
        check("emit " + key, frontend, ["-c", key + ".c", key + ".lean"])
        main = "frontend" if key == "AsmFrontend" else "probe"
        require(hash_path(tmp / (key + ".c")) == records[main]["files"][key + ".c"],
                "different emitted C for " + key)
    numbers = list(map(str, NUMBERS))
    reference = expected(NUMBERS)
    for label, exe, argv, use in [
            ("stock", official, ["-j2", "--run", "Probe.lean"], env),
            ("interpreted", frontend, ["--run", "Probe.lean"], env),
            ("native probe", builds / "probe/Probe.exe", [], bare),
            ("full Mathlib", builds / "everything/Everything.exe", [], bare)]:
        require(check(label, exe, argv + numbers, use=use) == reference, "wrong result in " + label)
        require(check(label + " invalid", exe, argv + ["65", "x", "97"], 2, use=use)
                == expected([65]), "unexpected failure path in " + label)
    require(b"Lake version" in check("Lake version", builds / "lake/LakeMain.exe", ["--version"]),
            "Lake did not start")
    return dict(schema=1, cases=results, values=len(NUMBERS), repeat_builds=["frontend", "everything"],
                reference_sha256=digest(reference),
                programs={k: dict(sha256=r["files"][r["executable"]], required=r["required"],
                                  linked=r["linked"], mathlib=r["mathlib"])
                          for k, r in records.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ("build", "toolchain", "mathlib"):
        parser.add_argument("--" + opt, required=True, type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    require(os.name == "nt", "use a Windows host")
    with tempfile.TemporaryDirectory(dir=args.build.resolve()) as td:
        result = run_suite(args, Path(td))
    if args.report:
        with args.report.open("xb") as f:
            f.write(canonical(result))
    print("Verified", len(result["cases"]), "processes and", result["values"], "inputs per driver")


if __name__ == "__main__":
    main()
