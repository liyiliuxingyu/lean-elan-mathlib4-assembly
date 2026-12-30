#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reproducible raw-ABI requests and an independent C reference for Lean216."""
import argparse
from pathlib import Path
import subprocess

from build_shelf import census, types, require, IDLE, prepare, digest
from native_oracle import selected
import check_chars
import check_closed as closed


def cases(rows):
    edge = [0, 1, 2, 3, 7, 9, 10, 13, 31, 32, 33, 36, 60, 62, 64, 123,
            125, 127, 128, 255, 256, 0xd800, 0xffff, 0x10ffff, 0x110000, 2**31,
            2**32-1, 2**63, 2**64-1]
    values = []
    for k in range(77):
        for r in rows:
            i = r["id"]
            if i in IDLE:
                continue
            args = types(r["signature"])[1]
            params = []
            for j, arg in enumerate(args):
                width = int(arg[4:-2])
                if k < len(edge):
                    v = edge[(k*(1+2*j)+j) % len(edge)]
                elif j == 0 and i in (204, 205):
                    v = 1 << ((k+17) % width)
                else:
                    v = int.from_bytes(bytes((17*k + 23*i + j*7 + h*h*k) % 256
                                             for h in range(8)), "little")
                v &= (1 << width)-1
                if j == 0 and i in (204, 205) and not v:
                    v = 1
                params.append(str(v))
            values.append(" ".join([str(i), *params]))
    require(len(values) == 16324, "vector count")
    return ("\n".join(values)+"\n").encode()


def reference(roots, out):
    rows = census(roots)
    _, deps, _ = prepare(roots)
    sign, jsx, order = closed.files(roots)
    simple = [r for r in rows if r["id"] not in {*IDLE, 68, 168, 169, 170, 171, 215}]
    # Reuse the original provider once. ID 62 supplies the second pair of calls.
    body = selected([*simple, deps[0]])
    helper = closed.definition(rows[50]["path"].read_bytes(),
                               "lp_mathlib_Mathlib_Tactic_DepRewrite_CastMode_toNat")
    body = body.replace(b"#include <lean/lean.h>\n", b"#include <lean/lean.h>\n"+helper, 1)
    body += closed.definitions(order, (closed.LT, closed.EQ))
    body += closed.definitions(sign, (closed.LE+"___boxed", closed.SIGN))
    body += closed.definitions(jsx, (closed.LOOP, closed.HAS))
    for name in (closed.FORBID, closed.JSX+"___closed__0_value", closed.JSX+"___closed__0"):
        body += next(line for line in jsx.splitlines(keepends=True)
                     if line.startswith(b"static const ") and b" "+name.encode()+b" =" in line)
    body += closed.definition(jsx, closed.JSX)
    body += check_chars.fixture(rows[168]["path"].read_bytes())
    switch = []
    for r in rows:
        if r["id"] in IDLE:
            continue
        require(body.count(r["body"].encode()) == 1, r["name"])
        args = types(r["signature"])[1]
        params = ", ".join(f"({a})v[{j}]" for j, a in enumerate(args))
        switch.append(f'        case {r["id"]}: x = {r["name"]}({params}); break;')
    main = r"""
#include <stdio.h>
int main(void) {
    unsigned id, total = 0;
    char line[256];
    init_constants();
    while (fgets(line, sizeof line, stdin)) {
        unsigned long long x, v[3] = {0};
        if (sscanf(line, "%u %llu %llu %llu", &id, &v[0], &v[1], &v[2]) < 1)
            return 1;
        if ((id == 204 || id == 205) && !v[0]) return 2;
        switch (id) {
""" + "\n".join(switch) + r"""
        default: return 3;
        }
        printf("%llu\n", x);
        ++total;
    }
    return total == 16324 ? 0 : 4;
}
"""
    out.mkdir()
    (out/"Control.c").write_bytes(body+main.encode())
    (out/"Inputs.txt").write_bytes(cases(rows))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ir", action="append", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    reference([v.resolve(strict=True) for v in a.ir], a.out.resolve())
