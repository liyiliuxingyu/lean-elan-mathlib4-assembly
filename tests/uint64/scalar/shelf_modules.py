#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Recreate the fixed Lean -> C input set in a new directory from a local SDK and a Mathlib build."""
import argparse
import json
import os
from pathlib import Path
import subprocess

from build_shelf import SCALAR, digest, require

PLAN = "14d127523e393fd5fc9edfde68ea3024a9bc325dbefdeaafb28114d343b00e98"
VERSION = b"d633083e56e123dccdbeb6ca4e392fa47ad54e5a"
JS = "ad9b49e146566a1552956e89525ff3784660da014027d06e9e5eda6df88ceb4d"
PACKAGES = {"Aesop": "aesop", "Batteries": "batteries", "Plausible": "plausible",
            "ImportGraph": "importGraph", "ProofWidgets": "proofwidgets"}


def rebuild(dest, mathlib, sdk, core):
    plan = (SCALAR/"shelf/Plan.json").read_bytes().replace(b"\r\n", b"\n")
    require(digest(plan) == PLAN, "changed plan")
    dest.mkdir()
    env = dict(os.environ, LEAN_NUM_THREADS="1", LEAN_PATH=os.pathsep.join([str(sdk/"lib/lean"), str(dest)]),
               LEAN_SRC_PATH="", LEAN_SYSROOT=str(sdk), TEMP=str(dest), TMP=str(dest), TMPDIR=str(dest),
               ELAN_HOME=str(dest/"unused"), HOME=str(dest))
    lean = sdk/"bin"/("lean.exe" if os.name == "nt" else "lean")
    got = subprocess.check_output([lean, "--githash"], cwd=dest, env=env)
    require(got.strip() == VERSION, "wrong SDK")
    (dest/"Plan.json").write_bytes(plan)
    js = "widget/js/makeEditLink.js"
    data = (mathlib/".lake/packages/proofwidgets"/js).read_bytes()
    require(digest(data) == JS, js)
    (dest/js).parent.mkdir(parents=True)
    (dest/js).write_bytes(data)
    for row in json.loads(plan):
        name, key = row["module"], row["id"]
        package = name.split("/")[0]
        base = mathlib
        if package in PACKAGES:
            base = mathlib/".lake/packages"/PACKAGES[package]
        if package == "Lean":
            base = core
        raw = (base/(name+".lean")).read_bytes()
        require(digest(raw) == row["source"], name, "source")
        (dest/name).parent.mkdir(exist_ok=True, parents=True)
        (dest/(name+".lean")).write_bytes(raw)
        args = [lean, "-j1", "--root=."]
        if row["setup"]:
            cfg = json.loads((base/".lake/build/ir"/(name+".setup.json")).read_bytes())
            cfg["importArts"] = {}
            settings = (json.dumps(cfg, sort_keys=True, ensure_ascii=False, indent=1)+"\n").encode()
            require(digest(settings) == row["setup"], name, "settings")
            (dest/(key+".json")).write_bytes(settings)
            args += ["--setup="+key+".json"]
        args += ["-o", name+".olean", "-i", name+".ilean", "-c", name+".c", name+".lean"]
        subprocess.run(args, cwd=dest, env=env, check=True)
        require(digest((dest/(name+".c")).read_bytes()) == row["expected"], name, "C output")
        print(key, name, flush=True)
    print("PASS - 96 Lean sources compiled to the exact C modules")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mathlib", type=Path, required=True, help="built source checkout with package metadata")
    p.add_argument("--sdk", type=Path, required=True, help="SDK with the pinned library and matching oleans")
    p.add_argument("--core", type=Path, required=True, help="Lean source root containing Lean/Message.lean")
    p.add_argument("--out", type=Path, required=True, help="a fresh directory")
    a = p.parse_args()
    rebuild(a.out.resolve(), a.mathlib.resolve(strict=True), a.sdk.resolve(strict=True), a.core.resolve(strict=True))
