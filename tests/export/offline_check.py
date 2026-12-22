#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise a trusted offline kit outside its directory with no installed Lean."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from windows_native import NUMBERS, expected
from link_assembly import canonical, digest, hash_path, require
import offline


def exercise(folder, cwd):
    spec = json.loads((folder / "OFFLINE.json").read_bytes())
    offline.validate(spec)
    for exe in spec["programs"].values():
        key = "bin/" + exe
        require(hash_path(folder / key) == spec["files"][key], "program changed " + key)
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC") if k in os.environ}
    env.update(PATH=str(folder / "bin") + os.pathsep + str(Path(env["SystemRoot"]) / "System32"),
               HOME=str(cwd), USERPROFILE=str(cwd), TEMP=str(cwd), TMP=str(cwd), TMPDIR=str(cwd),
               LEAN_NUM_THREADS="2")
    checks = {}

    def run(tag, program, *args, code=0, local=False):
        child = dict(env)
        if local:
            child["LEAN_PATH"] = str(cwd)
        exe = folder / "bin" / (program + ".exe")
        p = subprocess.run([exe, *args], cwd=cwd, env=child, input=b"", capture_output=True, timeout=2400)
        text = p.stdout.replace(b"\r\n", b"\n")
        require(p.returncode == code, f"{tag}: {p.returncode} {(text+p.stderr)[:400]!r}")
        require(not p.stderr or code, f"{tag}: unexpected diagnostic {p.stderr[:300]!r}")
        checks[tag] = dict(code=code, size=len(text))
        print("PASS", tag, flush=True)
        return text

    for key in offline.EXAMPLES:
        shutil.copyfile(folder / "examples" / (key + ".lean"), cwd / (key + ".lean"))
    solver = "examples/Solver.lean"
    if solver in spec["files"]:
        require(hash_path(folder / solver) == spec["files"][solver], "different solver example")
        shutil.copyfile(folder / solver, cwd / "Solver.lean")
        require(run("solver", "lean", "-j1", "--run", "Solver.lean") == b"UNSAT SAT SAT UNSAT\n",
                "unexpected SAT result")
    prefix = run("prefix", "lean", "--print-prefix")
    require(Path(prefix.decode().strip()).samefile(folder), "incorrect prefix after relocation")
    version = run("version", "lean", "--version")
    require(spec["revision"].encode() in version, "wrong compiler revision")
    require(b"Lake version" in run("lake", "lake", "--version"), "missing Lake version")
    require(b"check_id" in run("typecheck", "lean", "-j2", "-o", "Identity.olean",
                               "-c", "Identity.c", "Identity.lean"), "missing declaration")
    require(b"Type mismatch" in run("wrong source", "lean", "-j2", "Rejected.lean", code=1),
            "unexpected diagnostic")
    for module, name in [("Identity", "check_id"), ("Init", "Nat.add_comm"),
                         ("Mathlib.Data.Bool.Basic", "Bool.carry")]:
        data = run("export " + name, "leanexport", module, "--", name, local=module == "Identity")
        require(len(data.splitlines()) > 1, "empty export")
        path = cwd / (module + ".jsonl")
        path.write_bytes(data)
        reply = run("replay " + name, "leanchecker", "--from-export", path)
        require(b"accepts the solution" in reply, "missing kernel acceptance")
        if module == "Identity":
            rows = [json.loads(b) for b in data.splitlines()]
            # A valid reference to Prop in place of the lambda proof.
            bad = next(row["ie"] for row in rows if row.get("sort") == 0)
            thm, = [row["thm"] for row in rows if "thm" in row]
            require(thm["value"] != bad, "unchanged negative control")
            thm["value"] = bad
            path.write_bytes(b"".join(json.dumps(r, separators=(",", ":")).encode() + b"\n" for r in rows))
            reply = run("wrong exported proof", "leanchecker", "--from-export", path, code=1)
            require(b"rejects the solution" in reply and b"declaration type mismatch" in reply and
                    b"check_id" in reply, "wrong reason for rejecting the exported proof")
    setup = dict(name="Init.Data.UInt.Basic", isModule=True, importArts={}, plugins=[], dynlibs=[], options={})
    (cwd / "setup.json").write_bytes(canonical(setup))
    run("IR", "leanir", "setup.json", "Test.ir", "Test.c", local=True)
    require((cwd / "Test.ir").stat().st_size > 100 and
            b"Init_Data_UInt_Basic" in (cwd / "Test.c").read_bytes(), "empty IR or C")
    values = list(map(str, NUMBERS))
    reference = expected(NUMBERS)
    for label, program, argv in [
            ("interpreted", "lean", ["-j2", "--run", "Probe.lean"]), ("native", "Everything", [])]:
        require(run(label, program, *argv, *values) == reference, "numeric mismatch")
        require(run(label + " error", program, *argv, "65", "invalid", code=2) == expected([65]),
                "invalid input handling")
    # Verify the complete Mathlib import, including the C produced at this location.
    run("full import", "lean", "-j2", "-c", "Everything.c", "Everything.lean")
    build = json.loads((folder / "reports/everything.json").read_bytes())
    require(hash_path(cwd / "Everything.c") == build["files"]["Everything.c"], "different full C")
    return dict(revision=spec["revision"], schema=1, checks=checks, inputs=len(values),
                reference_sha256=digest(reference), kit_manifest=hash_path(folder / "OFFLINE.json"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    folder = args.folder.resolve(strict=True)
    require(os.name == "nt", "Windows host required")
    with tempfile.TemporaryDirectory(dir=folder.parent) as temp:
        result = exercise(folder, Path(temp))
    if args.report:
        with args.report.open("xb") as f:
            f.write(canonical(result))
    print("Verified", len(result["checks"]), "processes and", result["inputs"], "numeric inputs")


if __name__ == "__main__":
    main()
