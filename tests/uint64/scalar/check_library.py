#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run both object paths on reviewed scalar functions in complete C modules."""
import argparse
import csv
from hashlib import sha256
import io
import os
from pathlib import Path
import re
import subprocess

from native_oracle import coff_text, counts, elf_text, harness, require, selected, types

HERE = Path(__file__).resolve().parent
PIN = "cbc4f66d84267ca2f136da7979a5bf167b1314ab95fc8c8b527ca88d97afcee1"


def digest(data):
    return sha256(data).hexdigest()


FLOW = {
    "lp_mathlib_Mathlib_CrossRef_stacksTagFn___lam__0": "0",
    "lp_mathlib_Mathlib_CrossRef_lmfdbIdFn___lam__0": "0",
    "lp_mathlib_instDecidableXor___redArg": "0",
    "lp_mathlib_Bool_xor3": "3",
    "lp_mathlib_Bool_carry": "2",
    "lp_batteries_Char_beqCaseInsensitiveAsciiOnly": "0",
    "lp_batteries_Char_cmpCaseInsensitiveAsciiOnly": "2",
}


def inventory(flow=False):
    data = (HERE/"LIBRARY.tsv").read_bytes().replace(b"\r\n", b"\n")
    require(digest(data) == PIN, "different test manifest")
    rows = list(csv.DictReader(io.StringIO(data.decode("ascii")), delimiter="\t"))
    if flow:
        found = set()
        for row in rows:
            name = row["name"]
            if name in FLOW:
                require(name not in found and row["status"] == "unsupported", name)
                row.update(status="checked", example_output=FLOW[name])
                found.add(name)
        require(found == set(FLOW), "missing joins")
    return rows


def source(row, roots, cache):
    module = row["module"]
    require(re.fullmatch(r"\w+(?:\.\w+)*", module), "invalid module")
    if module not in cache:
        path = Path(*module.split(".")).with_suffix(".c")
        choices = {root/path for root in roots if (root/path).is_file()}
        require(len(choices) == 1, module, choices)
        file, = choices
        raw = file.read_bytes()
        require(raw.startswith(b"// Lean compiler output\n// Module: "+module.encode()+b"\n"), file)
        cache[module] = file, raw, digest(raw)
    file, raw, h = cache[module]
    require(h == row["file_sha256"], module, "wrong C file")
    ret, params = types(row["signature"])
    prefix = "LEAN_EXPORT " + ret + " " + row["name"] + "("
    pattern = rb"^"+re.escape(prefix.encode())+rb"([^)\n]*)\)\{\n"
    hits = list(re.finditer(pattern, raw, flags=re.M))
    require(len(hits) == 1, row["name"])
    match, = hits
    args = [a.split()[0].decode() for a in match[1].split(b",") if a.strip()]
    require(args == params, "wrong function signature", args, params)
    depth = 1
    for j in range(match.end(), len(raw)):
        depth += (raw[j] == 123) - (raw[j] == 125)
        if not depth:
            body = raw[match.start():j+1]
            require(digest(body) == row["body_sha256"], row["name"], "changed body")
            row["body"] = body.decode("ascii")
            return file
    raise ValueError(row["name"])


def run(path, args, code=0, **kwargs):
    p = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True,
                       timeout=600, cwd=path, **kwargs)
    require(p.returncode == code and bool(p.stderr) == bool(code),
            args[:5], p.returncode, p.stdout[:120], p.stderr[:300])
    return p.stdout


def compile_one(row, src, work, tool, driver, provider=None):
    extra = [provider] if provider is not None else []
    name = row["name"]
    calls = [["--asm"], ["--object", "Direct.o"], ["--program", "Native.exe"]]
    for mode, *output in calls:
        accepted = row["status"] == "checked"
        data = run(work, [tool, mode, name, src, *extra, *output], code=0 if accepted else 1)
        if not accepted:
            require(not data and not list(work.iterdir()), name, "failed input left an output")
        elif mode == "--asm":
            require(data.startswith(b".intel_syntax noprefix\n"), name)
            (work/"Record.s").write_bytes(data)
        else:
            require(not data, name)
    if not accepted:
        return False
    obj = work/"Direct.o"
    asm = run(work, [driver, "--disassemble-u64-o", obj])
    require(asm == (work/"Record.s").read_bytes(), name, "changed assembly")
    run(work, [driver, "--assemble-u64", "Record.s", "Second.o"])
    require(obj.read_bytes() == (work/"Second.o").read_bytes(), name, "changed object")
    run(work, [driver, "--link-u64-o", "Second.o", "Linked.exe"])
    require((work/"Native.exe").read_bytes() == (work/"Linked.exe").read_bytes(), name, "changed image")
    _, params = types(row["signature"])
    example = list(map(str, [7, 2, 3, 4, 5, 6][:len(params)]))
    require(run(work, [work/"Linked.exe", *example]).strip() == row["example_output"].encode(), name)
    row["object"] = obj
    return True


def validate(work, tool, driver, roots, flow=False):
    rows = inventory(flow)
    cache = {}
    checked = []
    for i, row in enumerate(rows):
        folder = work/f"m{i:03}"
        folder.mkdir()
        src = source(row, roots, cache)
        if compile_one(row, src, folder, tool, driver):
            checked.append(row)
        if (i+1) % 32 == 0:
            print(i+1, "of", len(rows), flush=True)
    modules = {r["module"] for r in checked}
    mathlib = [r for r in checked if r["module"].startswith("Mathlib.")]
    limits = (200, 79, 153, 60, 106515995) if flow else (193, 78, 148, 59, 72633883)
    n, m, math, total, comparisons = limits
    require(len(rows) == 216 and len(cache) == 86 and len(checked) == n and len(modules) == m,
            "wrong census")
    require(len(mathlib) == math and len({v["module"] for v in mathlib}) == total, "wrong Mathlib census")
    require(counts(checked) == f"{n}\n{comparisons}\n".encode(), "incorrect number of comparisons")
    print(f"PASS - {n} of 216 scalar exports, {m} modules, {216-n} unsupported, both round trips")
    print(f"Mathlib namespace: {math} exports in {total} modules")
    (work/"Selected.c").write_bytes(selected(checked))
    (work/"Harness.c").write_bytes(harness(checked))
    return checked


def rename(work, complete, objcopy):
    aliases = []
    for i, row in enumerate(complete):
        original = row["object"]
        name = f"a{i}.o"
        run(work, [objcopy, "--redefine-sym", f"lean_u64_eval=asm_{i}", original, name])
        text = coff_text if os.name == "nt" else elf_text
        require(text(original.read_bytes()) == text((work/name).read_bytes()), row["name"], ".text changed")
        aliases.append(name)
    print("PASS - original code bytes retained after disambiguating exports")
    return aliases


def main(a):
    work = a.out.resolve()
    work.mkdir()
    rows = validate(work, a.tool.resolve(strict=True), a.lean.resolve(strict=True),
                    [p.resolve(strict=True) for p in a.ir], a.flow)
    if a.cc:
        flags = [a.cc, "-O2", "-fno-ident", "-I", a.include.resolve(strict=True)]
        run(work, [*flags, "-c", "Selected.c", "-o", "Selected.o"])
        run(work, [*flags, "-c", "Harness.c", "-o", "Harness.o"])
        aliases = rename(work, rows, a.objcopy)
        run(work, [a.cc, "Harness.o", "Selected.o", *aliases, "-o", "Compare.exe"])
        result = run(work, [work/"Compare.exe"]).replace(b"\r\n", b"\n")
        require(result == counts(rows), result)
        print("PASS -", int(result.splitlines()[1]), "comparisons with compiled C bodies")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tool", type=Path, help="lean-c-scalar or lean-c-flow")
    p.add_argument("--flow", action="store_true", help="require the seven additional local-join functions")
    p.add_argument("lean", type=Path, help="assembly driver")
    p.add_argument("--ir", type=Path, action="append", required=True, help="one or more trusted Lake build/ir roots")
    p.add_argument("--out", type=Path, required=True, help="new directory for all object files")
    p.add_argument("--cc", help="also compile and run the ABI comparison using this native C compiler")
    p.add_argument("--include", type=Path, help="Lean 4.39 include folder")
    p.add_argument("--objcopy", default="objcopy", help="objcopy or llvm-objcopy")
    args = p.parse_args()
    if bool(args.cc) != bool(args.include):
        p.error("specify --cc and --include together")
    main(args)
