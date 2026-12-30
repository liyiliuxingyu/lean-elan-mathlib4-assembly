#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check four Mathlib exports against separately compiled declarations and definitions."""
import argparse
from pathlib import Path
from check_library import (compile_one, counts, harness, inventory, rename, require,
                           run, selected, source)

# Each function occurs once as a scalar declaration in a caller and once
# as an export with the same ABI in its provider. Only the original
# module bytes enter the assembly compiler.
SOURCES = (
    ("Lean.Message", "l_Lean_instBEqTraceResult_beq",
     "f56bc39e2bcdf5f5c969558c9f4bb3e40c63d19f0a7425ec96f2fb22e85cac4a",
     "586990fa4a83f2281bc5ddbe57becee97ae3d56b552766963d22d5b216160583"),
    ("Mathlib.Basic.Sign.Defs", "lp_mathlib_instDecidableEqSignType",
     "6eea57e66b76e945d4a07af3903e9ed7c4a7e3345e7939a8507ea156b660106f",
     "58c828397932c3bdddfa5e8ca17f70f34f9708fc6272ceb7b9a76f8d449bb47e"),
)
CASES = ((47, 0, "0"), (48, 0, "0"), (103, 1, "1"), (104, 1, "1"))


def prepare(roots):
    rows = inventory(True)
    cache, providers, calls, paths = {}, [], [], []
    for module, name, full, body in SOURCES:
        item = dict(module=module, name=name, signature="uint8_t(uint8_t,uint8_t)",
                    body_sha256=body, file_sha256=full)
        item["path"] = source(item, roots, cache)
        providers.append(item)
    for i, which, answer in CASES:
        row = rows[i]
        require(row["status"] == "unsupported", i)
        caller = source(row, roots, cache)
        dep = providers[which]
        require(dep["name"]+"(" in row["body"], i)
        row.update(status="checked", example_output=answer)
        paths.append((caller, dep["path"]))
        calls.append(row)
    all_ok = [row for row in rows if row["status"] == "checked"]
    math = [row for row in all_ok if row["module"].startswith("Mathlib.")]
    require((len(all_ok), len({r["module"] for r in all_ok})) == (204, 81), "census")
    require((len(math), len({r["module"] for r in math})) == (157, 62), "Mathlib census")
    require(counts(calls) == b"4\n66304\n" and len(cache) == 4, "coverage")
    require(counts(all_ok) == b"204\n106582299\n", "total")
    return calls, providers, paths


def inputs(work, calls, providers):
    # Compile as two independent translation units. There is deliberately
    # no inlining across the calls under test. Preserve the exact bodies.
    header = "".join("uint8_t "+r["name"]+"(uint8_t, uint8_t);\n" for r in providers)
    body = selected(calls).replace(b"#include <lean/lean.h>\n",
                                   b"#include <lean/lean.h>\n"+header.encode(), 1)
    (work/"Caller.c").write_bytes(body)
    (work/"Provider.c").write_bytes(selected(providers))
    (work/"Harness.c").write_bytes(harness(calls))


def validate(work, tool, driver, roots):
    calls, providers, paths = prepare(roots)
    for (i, which, _), row, (caller, provider) in zip(CASES, calls, paths):
        folder = work/f"m{i:03}"
        folder.mkdir()
        require(compile_one(row, caller, folder, tool, driver, provider), row["name"])
        for bad in [caller, providers[1-which]["path"]]:
            require(not run(folder, [tool, "--object", row["name"], caller,
                                     bad, "wrong.o"], code=1), "unexpected output")
            require(not (folder/"wrong.o").exists(), "wrong provider accepted")
        print("Verified", i, row["module"], "with", providers[which]["module"])
    inputs(work, calls, providers)
    print("PASS - four cross-module exports, both round trips, eight wrong pairs refused")
    return calls


def suite(work, tool, driver, roots, flow):
    """Run the entire manifest again and build one independent ABI test."""
    from check_library import validate as local
    single, pair = work/"single", work/"pairs"
    single.mkdir()
    pair.mkdir()
    regular = local(single, flow, driver, roots, True)
    calls = validate(pair, tool, driver, roots)
    merged = {r["name"]: r for r in regular + calls}
    require(len(merged) == 204, "duplicate call")
    order = inventory(True)
    accepted = [merged[r["name"]] for r in order if r["name"] in merged]
    require(counts(accepted) == b"204\n106582299\n", "incomplete combined set")
    # The SignType provider is already in the single-file test set.
    # Define it just once and link the four callers from a separate unit.
    _, providers, _ = prepare(roots)
    extra = []
    for item in providers:
        if item["name"] in merged:
            require(merged[item["name"]]["body"] == item["body"], "changed provider")
        else:
            extra.append(item)
    require(len(extra) == 1, "unexpected provider overlap")
    (work/"Provider.c").write_bytes(selected(regular + extra))
    (work/"Caller.c").write_bytes((pair/"Caller.c").read_bytes())
    (work/"Harness.c").write_bytes(harness(accepted))
    remaining = [r["module"]+"\t"+r["name"] for r in order if r["name"] not in merged]
    require(len(remaining) == 12, "unexpected number of unresolved functions")
    (work/"Remaining.tsv").write_text("module\tname\n"+"\n".join(remaining)+"\n",
                                      encoding="utf-8", newline="\n")
    print("PASS - 204 of 216 exports, 81 modules, 12 unsupported, both round trips")
    return accepted


def main(a):
    work = a.out.resolve()
    work.mkdir()
    inputs = (work, a.tool.resolve(strict=True), a.lean.resolve(strict=True),
              [p.resolve(strict=True) for p in a.ir])
    calls = suite(*inputs, a.flow.resolve(strict=True)) if a.flow else validate(*inputs)
    if a.cc:
        flags = [a.cc, "-O2", "-fno-ident", "-I", a.include.resolve(strict=True)]
        objects = []
        for name in ("Provider", "Caller", "Harness"):
            objects.append(name+".o")
            run(work, [*flags, "-c", name+".c", "-o", objects[-1]])
        aliases = rename(work, calls, a.objcopy)
        run(work, [a.cc, *objects, *aliases, "-o", "Compare.exe"])
        result = run(work, [work/"Compare.exe"]).replace(b"\r\n", b"\n")
        require(result == counts(calls), result)
        print("PASS -", int(result.splitlines()[1]), "comparisons with separately compiled C bodies")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tool", type=Path, help="lean-c-pair")
    p.add_argument("lean", type=Path, help="assembly driver")
    p.add_argument("--ir", type=Path, action="append", required=True, help="C file root")
    p.add_argument("--out", type=Path, required=True, help="new work directory")
    p.add_argument("--flow", type=Path, help="include all 216 rows using lean-c-flow and lean-c-pair")
    p.add_argument("--cc", help="also compile and call the reference bodies")
    p.add_argument("--include", type=Path, help="Lean 4.39 include folder")
    p.add_argument("--objcopy", default="objcopy")
    args = p.parse_args()
    if bool(args.cc) != bool(args.include):
        p.error("specify --cc and --include together")
    main(args)
