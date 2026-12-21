#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Print or check the GNU as source for the pinned 12-function export example."""
import argparse
from pathlib import Path
import re
import sys
import zipfile

from link import SELECT, load_selected
from assembly_export import digest, require

ROOT = Path(__file__).resolve().parents[2]


def body(source, symbol, ordinal):
    at = source.index("\n" + symbol + ":")
    end = source.index("# -- End function", at)
    lines = []
    for s in source[at:end].splitlines()[2:]:
        code = s.partition("#")[0].strip()
        if code.startswith(".Lfunc_end"):
            break
        if not code:
            continue
        require(not code.startswith(".") or re.fullmatch(r"\.LBB[0-9_]+:", code),
                "unexpected assembly directive: " + code)
        # Each module numbers its local branch labels independently.
        code = code.replace(".LBB", f".Lleaf{ordinal}_")
        lines.append(("" if code.endswith(":") else "    ") + code.replace("\t", " "))
    require(lines and any(s.strip() == "ret" for s in lines), f"missing return in {symbol}")
    return lines


def render(args):
    result = ["# SPDX-License-Identifier: Apache-2.0",
              "# Selected from Clang's assembly of Lean-generated C.",
              "# Regenerate with tests/export/select_leaf.py. See tools/README.md.",
              "# GNU as directives and local labels adapted, function bodies retained."]
    platform = None
    ordinal = 0
    for kind in SELECT:
        archive = getattr(args, kind)
        target, modules = load_selected(archive, kind)
        require(platform is None or platform == target, "platform mismatch")
        if platform is None:
            result += [f"# Target: {target} x86-64", ".intel_syntax noprefix", ".text"]
        platform = target
        with zipfile.ZipFile(archive) as z:
            for mod, names, src, _ in modules:
                key = mod.replace(".", "/")
                lean, c = z.read(key + ".lean"), z.read(key + ".c")
                note = lean.decode("utf-8-sig").split("-/", 1)[0].strip().splitlines()
                require(note[0] == "/-" and "Apache 2.0" in str(note) and len(note) < 10, mod)
                result += ["", f"# {mod}"] + ["# " + line.strip() for line in note[1:]]
                result += ["# Lean SHA-256 " + digest(lean), "# C SHA-256 " + digest(c)]
                asm = src.decode("utf-8").replace("\r\n", "\n")
                for name in names:
                    ordinal += 1
                    result += ["", ".p2align 4", ".globl " + name]
                    if target == "linux":
                        result.append(f".type {name}, @function")
                    result.append(name + ":")
                    result.extend(body(asm, name, ordinal))
                    if target == "linux":
                        result.append(f".size {name}, .-{name}")
    if platform == "linux":
        result += ["", '.section .note.GNU-stack,"",@progbits']
    return platform, "\n".join(result) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sdk", type=Path, required=True)
    ap.add_argument("--mathlib", type=Path, required=True)
    ap.add_argument("--check", action="store_true", help="compare with the tracked file")
    args = ap.parse_args()
    platform, expected = render(args)
    if args.check:
        path = ROOT / platform / "lean-math.s"
        require(path.read_text(encoding="utf-8") == expected, f"does not match {path}")
        print(platform, "12 selected functions match the checked-in assembly")
    else:
        sys.stdout.buffer.write(expected.encode())
