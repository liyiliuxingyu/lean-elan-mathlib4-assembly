#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Link the original Windows code sections to an independent assembly adapter."""
import argparse
from pathlib import Path
from struct import unpack_from
import sys

from check_link import GROUPS, vectors
from check_scalar import call, require

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]/"windows"))
from build_scalar_link import example, gnu_link


def sections(path):
    b = path.read_bytes()
    machine, n, _, syms, count, extra, _ = unpack_from("<HHIIIHH", b)
    require(machine == 0x8664 and not extra, path)
    table = syms+18*count
    result = {}
    for i in range(n):
        name, _, _, size, pos, _, _, relocs, _, _ = unpack_from("<8sIIIIIIHHI", b, 20+i*40)
        if name.startswith(b"/"):
            start = table+int(name[1:].rstrip(b"\0"))
            name = b[start:b.index(b"\0", start)]
        name = name.rstrip(b"\0").decode()
        if name.startswith(".text$"):
            require(name not in result and pos+size <= len(b), name)
            result[name] = (b[pos:pos+size], relocs)
    return result


def verify(args):
    loc = args.out.absolute()
    loc.mkdir()
    if args.adder:
        from adder.adder_page import answers
        from build_add8 import example as symbol, NAMES as exports
        origin = HERE/"adder"
    else:
        origin = HERE
        answers, symbol, exports = vectors, example, GROUPS
    names = [".text$"+symbol(k) for k in exports]
    full = args.module.resolve(strict=True)
    head = args.driver.resolve(strict=True)
    raw = sections(full)
    require(all(raw[k][0] and raw[k][1] == 0 for k in names), "unexpected relocation")
    obj = loc/"Original.o"
    call(args.objcopy, *("--only-section="+name for name in names),
         "--strip-unneeded", full, obj, cwd=loc)
    extracted = sections(obj)
    require(set(extracted) == set(names), set(extracted))
    for k in names:
        code, n = extracted[k]
        before = raw[k][0]
        padding = code[len(before):]
        # GNU objcopy may add zero alignment bytes. LLVM normally adds none.
        require(n == 0 and code.startswith(before) and len(padding) < 16 and not any(padding), k)
        print(k, len(before), "bytes,", len(padding), "padding")
    adapter = loc/"Reference.o"
    call("as", "--64", "--defsym", "WIN64=1", "-o", adapter, origin/"Reference.s", cwd=loc)
    exe = loc/"FromModule.exe"
    gnu_link(loc, "", exe, head, adapter, obj)
    actual = call(exe, *(["--all"] if args.adder else []), cwd=loc)
    require(actual == b"".join(answers()) == args.expected.read_bytes(), "different results")
    (loc/"Actual.txt").write_bytes(actual)
    print("PASS - original module vs.", len(actual.splitlines()) if args.adder else 1536, "Lean results")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ["module", "driver", "expected", "out"]:
        p.add_argument("--"+key, type=Path, required=True)
    p.add_argument("--objcopy", default="objcopy")
    p.add_argument("--adder", action="store_true", help="use the two Bool exports")
    verify(p.parse_args())
