#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Create trusted split module fixtures with a copied Lean toolchain."""
import argparse
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
PIN = b"d633083e56e123dccdbeb6ca4e392fa47ad54e5a"
PACKAGE = ("ChoiceProof", "RelationTests", "RelationForward")
STEMS = (*PACKAGE, "RecordTests", "RecordForward", "CacheImportLeaf", "CacheImportMiddle",
         "CacheImportRoot", "PlainExample")
PARTS = (".lean", ".olean", ".olean.server", ".olean.private")


def source(stem):
    if stem == "ChoiceProof":
        return (HERE/"ChoiceProof.lean").read_bytes()
    if stem == "PlainExample":
        return b"prelude\ntheorem plain (p : Prop) (h : p) : p := h\n"
    name = stem[0].lower()+stem[1:] if stem.startswith("Cache") else stem
    s = (HERE.parent/"core-check"/(name+".lean")).read_text(encoding="utf-8")
    s = s.replace("\nprelude\n", "\nmodule\nprelude\n", 1).replace("\nimport ", "\npublic import ")
    # The empty prelude has no runtime type lcAny. Only the body is used.
    if stem == "RecordTests":
        s = s.replace("def ident.", "noncomputable def ident.")
    if stem in ("ProductTests", "DependentTests"):
        # The newer PProd and PSigma can inhabit Prop when both fields are proofs.
        s = s.replace("Sort (max r s 1)", "Sort (max r s)")
    if stem in ("ProductTests", "DependentTests", "VariantTests", "OperationTests", "DualTests", "AlternativeTests"):
        # Required for generated code only. The checker cannot use these axioms.
        s = s.replace("namespace " + stem, "unsafe axiom lcAny : Type\n"
                      "unsafe axiom lcErased : Type\nnamespace " + stem)
    if stem == "NullaryTests":
        # Only 4.19 needs the bootstrap option used in its Init.Prelude.
        s = s.replace("set_option bootstrap.inductiveCheckResultingUniverse false in\n", "")
    if stem == "DecisionTests":
        # The empty v5 prelude needs the compiler's erased-field placeholder.
        # No proof is allowed to use that axiom as a dependency.
        s = s.replace("namespace DecisionTests", "unsafe axiom lcErased : Type\nnamespace DecisionTests")
    return s.replace("set_option autoImplicit", "@[expose] public section\nset_option autoImplicit", 1).encode()


def prepare(toolchain, folder, stems=STEMS):
    tc = toolchain.resolve(strict=True)
    folder = folder.resolve()
    if folder.is_relative_to(tc):
        raise ValueError("choose an output directory outside the toolchain copy")
    folder.mkdir(exist_ok=True, parents=True)
    if any(folder.iterdir()):
        raise ValueError("use an empty output directory")
    lean = tc / "bin" / ("lean.exe" if os.name == "nt" else "lean")
    env = dict(os.environ, LEAN_SYSROOT=str(tc), HOME=str(folder), TEMP=str(folder),
               TMP=str(folder), LEAN_NUM_THREADS="1", ELAN_HOME=str(folder/"no-elan"),
               LEAN_PATH=os.pathsep.join((str(folder), str(tc/"lib/lean"))))
    if subprocess.check_output([lean, "--githash"], env=env, cwd=folder, timeout=90).strip() != PIN:
        raise ValueError("requires a copy of the pinned 4.39 nightly build")
    for stem in stems:
        (folder/(stem+".lean")).write_bytes(source(stem))
        subprocess.run([lean, "-j1", "-o", stem+".olean", stem+".lean"], cwd=folder, env=env,
                       check=True, timeout=300)
        for ext in (PARTS[:2] if stem == "PlainExample" else PARTS):
            if not (folder/(stem+ext)).is_file():
                raise RuntimeError(f"missing {stem}{ext}")
    print("Lean 4.39 proof fixtures:", len(stems), "modules", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--toolchain", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    prepare(args.toolchain, args.out)
