#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Positive and negative fixtures for imports between two generated C files."""
import argparse
from pathlib import Path

from check_scalar import BASE, call, require, source, unit

BOM = b"\xef\xbb\xbf"
DECL = "uint8_t lp_peer(uint8_t);\n"
LIMIT = 2**21


def use(name="lp_peer", actual="v_x_"):
    return f"uint8_t v_r_; v_r_ = {name}({actual}); return v_r_;"


def pair(body=BASE, decl=DECL, user=None):
    return (source(unit(user or use()), extra=decl),
            source(unit(body, name="lp_peer")))


def chain(n, split):
    # A chain of n distinct definitions with a single import in the middle.
    names = ["l_fn"] + [f"lp_f{i}" for i in range(1, n)]
    records = [unit(use(names[i+1]) if i+1 < n else BASE, name=name)
               for i, name in enumerate(names)]
    return (source(*records[:split], extra=f"uint8_t {names[split]}(uint8_t);\n"),
            source(*records[split:]))


def padded(raw):
    i = raw.index(b"LEAN_EXPORT ")
    return raw[:i] + b"\n"*(LIMIT-len(raw)) + raw[i:]


def invalid():
    a, b = pair()
    yield a, a
    yield b, a
    yield a, source(unit())
    yield source(unit()), b
    yield source(unit(), extra=DECL), b
    yield source(unit(use()), unit(name="lp_peer")), b
    yield source(unit(use()), unit(name="lp_peer"), extra=DECL), source(unit(name="lp_else"))
    yield a, source(unit(name="lp_peer"), unit())
    yield a, source(unit(name="lp_peer"), unit(name="lp_peer"))
    yield a, source(unit(name="lp_peer"), extra=DECL)
    for bad in ("", DECL*2, DECL.replace("lp_peer", "lp_peer1"), DECL[:-2]+"\n",
                DECL.strip()+" /* extra */\n", DECL.replace("8", "16", 1),
                DECL.replace("(uint8_t)", "(uint16_t)"), DECL.replace("(", "(uint8_t, "),
                DECL.replace("(uint8_t)", "(uint8_t v_x_)"), DECL.replace("(", " ("),
                DECL.replace("uint8_t ", "uint8_t\t"), "/* "+DECL.strip()+" */\n",
                "LEAN_EXPORT "+DECL):
        yield pair(decl=bad)
    for left, right in ((b"uint8_t v_x_", b"uint16_t v_x_"),
                        (b"(uint8_t);", b"(uint32_t);"),
                        (b"return v_x_;", b"return v_missing_;"),
                        (b"return v_x_;", b"return lp_peer(v_x_);")):
        yield a, b.replace(left, right)
    yield pair(user=use(actual="v_x_, v_x_"))
    yield pair(user=use(actual=""))
    yield pair(user=use().replace("return v_r_;", "uint8_t v_s_; v_s_ = lp_peer(v_r_); return v_s_;"))
    yield pair(body=use("l_fn"))
    yield pair(body=use("lp_peer"))
    yield pair(body=use("lp_missing"))
    yield a, source(unit(use("lp_next"), name="lp_peer"), unit(use("lp_peer"), name="lp_next"))
    # This is an acyclic call back into the root file. Only caller -> provider is allowed.
    yield source(unit(use()), unit(name="lp_back"), extra=DECL), source(unit(use("lp_back"), name="lp_peer"))
    yield source(unit(use()), unit(name="lp_back"), extra=DECL), source(
        unit(use("lp_back"), name="lp_peer"), extra="uint8_t lp_back(uint8_t);\n")
    yield chain(33, 16)
    yield chain(33, 32)
    for s, t in ((a, b), (b, a)):
        for bad in (b"", s[1:], BOM+BOM+s, s[:-9], s+b"garbage\n",
                    s.replace(b"// Module:", b"// NotModule:"),
                    s.replace(b"#include", b"#define"),
                    s.replace(b"return", b"\0return"), s[:s.index(b"_start:")]+b"uint8_t l_"):
            yield (bad, t) if s == a else (t, bad)


def test(compiler, driver, work):
    work.mkdir()
    def run(*args, **kw):
        return call(*args, cwd=work, **kw)
    require(b"lean-c-pair" in run(compiler, "--help"), "help")
    caller, dep = work/"Caller.c", work/"Provider.c"
    def inputs(a, b):
        caller.write_bytes(a)
        dep.write_bytes(b)
    def build(mode, *extra, entry="l_fn", rc=0, stdin=None):
        return run(compiler, mode, entry, caller if stdin is None else "-", dep, *extra,
                   rc=rc, data=stdin or b"")

    a, b = pair()
    inputs(a, b)
    code = build("--asm")
    require(code == build("--asm", stdin=a), "stdin")
    for x, y in ((BOM+a, b), (a, BOM+b), (BOM+a.replace(b"\n", b"\r\n"), BOM+b.replace(b"\n", b"\r\n")),
                 (padded(a), padded(b))):
        inputs(x, y)
        require(build("--asm") == code, "line endings and length", len(x), len(y))
    for n, (x, y) in enumerate(invalid(), 1):
        inputs(x, y)
        try:
            for mode in ("--object", "--program") if n % 4 == 1 else ("--object",):
                build(mode, "Rejected", rc=1)
                require(not (work/"Rejected").exists(), "partial output", n)
        except ValueError as err:
            raise ValueError("invalid pair", n, x[462:700], y[462:700]) from err
    for data in ((padded(a)+b"\n", b), (a, padded(b)+b"\n")):
        inputs(*data)
        build("--object", "Rejected", rc=1)
        require(not (work/"Rejected").exists(), "large input")
    inputs(a, b)
    for name in ("lp_peer", "lp_unknown", "l_fn1"):
        build("--asm", entry=name, rc=1)
    run(compiler, "--asm", "l_fn", caller, "-", rc=2)
    run(compiler, "--asm", "l_fn", caller, rc=2)
    run(compiler, "--asm", "l_fn", caller, "NoProvider.c", rc=2)
    for path in (caller, dep):
        for mode in ("--object", "--program"):
            build(mode, path, rc=2)
            require(caller.read_bytes() == a and dep.read_bytes() == b, "overwrite", mode)
    print(f"PASS - {n} invalid pairs, both size limits, root scope, stdin, BOM, CRLF and no overwrite", flush=True)
    vectors = [((a, b), 255), (pair(use("lean_uint8_neg")), 1),
               (chain(32, 1), 255), (chain(32, 16), 255), (chain(32, 31), 255)]
    twice = "uint8_t v_s_; " + use().replace("return v_r_;", " v_s_ = lp_peer(v_r_); return v_s_;")
    vectors.append((pair(use("lean_uint8_neg"), user=twice), 255))
    results = []
    for i, ((x, y), want) in enumerate(vectors):
        inputs(x, y)
        folder = work/f"run{i}"
        folder.mkdir()
        obj, exe = folder/"Direct.o", folder/"Program.exe"
        asm = build("--asm")
        (folder/"Code.s").write_bytes(asm)
        build("--object", obj)
        build("--program", exe, stdin=x)
        run(driver, "--assemble-u64", folder/"Code.s", folder/"Again.o")
        require((folder/"Again.o").read_bytes() == obj.read_bytes(), "round trip", i)
        require(run(exe, "511") == f"{want}\n".encode(), "result", i, want)
        results.append(obj.read_bytes())
    require(results[0] != results[1], "provider body must affect the code")
    print(f"PASS - {len(results)} programs, body mutation, repeated imports and 32 definitions")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("compiler", type=Path)
    p.add_argument("lean", type=Path)
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    test(args.compiler.resolve(strict=True), args.lean.resolve(strict=True), args.out.absolute())
