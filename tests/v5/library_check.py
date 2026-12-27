#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise the v5 dependency graph with tiny private synthetic modules."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

from check import Part


def sample(folder, module, imports=(), proofs=()):
    # Deliberately give every file the SAME saved base, so an address or
    # hash alone cannot identify the correct imported constant.
    p = Part(0)
    empty = p.array()
    deps = p.array(*(p.put(0, (p.name(s),), b"\0\1\0") for s in imports))
    sort = p.put(3, (1,), bytes(8))
    x = p.put(0, (1,), bytes(8))
    y = p.put(0, (3,), bytes(8))
    arrow = p.put(7, (1, x, y), bytes(9))
    ty = p.put(7, (1, sort, arrow), bytes(9))       # ∀ P : Prop, P → P
    names, constants = [], []
    for key, body in proofs:
        name = p.name(key)
        if isinstance(body, str):
            proof = p.put(4, (p.name(body), 1), bytes(8))
        else:
            part = p.put(6, (1, x, x if body else y), bytes(9))
            proof = p.put(6, (1, sort, part), bytes(9))
        cv = p.put(0, (name, 1, ty))
        names.append(name)
        constants.append(p.put(2, (p.put(0, (cv, proof, 1)),)))
    root = p.put(0, (deps, p.array(*names), p.array(*constants), empty, empty, 1, 1), b"\0")
    (folder/(module+".olean")).write_bytes(p.finish(root))


def verify(exe, work, deep, budget, sdk):
    folder = work/"模块 graphs"
    folder.mkdir()
    env = dict(os.environ, LEAN_PATH=str(folder), PATH="", HOME=str(work), ELAN_HOME=str(work/"off"))
    n = 0

    def check(args, code, expect=b"", data=b"", environment=env):
        nonlocal n
        p = subprocess.run([exe, *args], input=data, cwd=work, env=environment,
                           capture_output=True, timeout=360)
        n += 1
        if p.returncode != code or p.stdout != expect or bool(p.stderr) != (code == 2):
            raise AssertionError((n, args, code, p.returncode, p.stdout[:250], expect[:250], p.stderr[:200]))

    def unit(i, name, key=None, state="checked"):
        path = "-" if not name else name+".olean"
        outcome = ""
        stats = [0, 0, 0, 0]
        if key:
            stats[0] = stats[("checked", "unsupported", "rejected").index(state)+1] = 1
            outcome = state+"\t"+key+"\n"
        return (f"unit\t{i}\t{path}\n"+outcome+"module"+"".join("\t"+str(x) for x in stats)+"\n").encode()

    def request(*names):
        return b"".join(k.encode()+b"\0" for k in names)

    def closure(name):
        return [folder/(name+".olean"), "--closure", "--lean-path"]

    cli = ["--library", "--lean-path"]
    sample(folder, "Source", proofs=[("identity", True)])
    if budget:
        check(cli, 1, unit(0, "Source", "identity", "unsupported"), request("Source"))
        check(closure("Source"), 1, unit(0, "", "identity", "unsupported"))
        print("Visit limit classified as unsupported in both modes")
        return
    sample(folder, "Left", ["Source"])
    sample(folder, "Right", ["Source"])
    sample(folder, "Top", ["Left", "Right"], [("direct", "identity")])
    sample(folder, "Alone", proofs=[("alone", "identity")])
    sample(folder, "Extra", proofs=[("identity", False)])
    sample(folder, "Both", ["Extra", "Source"], [("ambiguous", "identity")])
    sample(folder, "FromBad", ["Extra"], [("badDep", "identity")])
    sample(folder, "Hidden", ["Left"], [("hidden", "sibling")])
    sample(folder, "Sibling", proofs=[("sibling", True)])
    sample(folder, "Outer", ["Hidden", "Sibling"], [("outer", "hidden")])
    check(closure("Top"), 0, unit(0, "", "direct")+unit(1, "Left")+unit(2, "Right")+
          unit(3, "Source", "identity"))
    check(cli, 0, unit(0, "Top", "direct"), request("Top"))
    check(cli, 0, unit(0, "Source", "identity")+unit(1, "Top", "direct"), request("Source", "Top"))
    check(cli, 1, unit(0, "Extra", "identity", "rejected")+unit(1, "Top", "direct")+
          unit(2, "Alone", "alone", "unsupported")+unit(3, "Both", "ambiguous", "unsupported")+
          unit(4, "FromBad", "badDep", "unsupported")+unit(5, "Source", "identity"),
          request("Extra", "Top", "Alone", "Both", "FromBad", "Source"))
    # Hidden cannot see its caller's second import. Its own caller can see
    # both, but may not use an unchecked dependency.
    check(cli, 1, unit(0, "Outer", "outer", "unsupported")+unit(1, "Hidden", "hidden", "unsupported")+
          unit(2, "Sibling", "sibling"), request("Outer", "Hidden", "Sibling"))
    check(cli, 1, unit(0, "Left"), request("Left"))
    check([folder/"Top.olean", "--all", "--lean-path"], 0, b"checked\tdirect\nmodule\t1\t1\t0\t0\n")
    check([folder/"Top.olean", "--all"], 1, b"unsupported\tdirect\nmodule\t1\t0\t1\t0\n")

    sample(folder, "Quoted", proofs=[("x.y", True)])
    sample(folder, "Use", ["Quoted"], [("quoted", "x.y")])
    sample(folder, "Spelled", proofs=[(r"\x5c", True)])
    sample(folder, "Escape", ["Spelled"], [("literal", "\\")])
    check(cli, 0, unit(0, "Use", "quoted"), request("Use"))
    check(cli, 1, unit(0, "Escape", "literal", "unsupported"), request("Escape"))
    check([folder/"Escape.olean", "--all", "--lean-path"], 1, b"unsupported\tliteral\nmodule\t1\t0\t1\t0\n")

    sample(folder, "Self", ["Self"])
    sample(folder, "A", ["B"])
    sample(folder, "B", ["A"])
    sample(folder, "Missing", ["NoFile"])
    for name in ("Self", "A", "Missing"):
        check(closure(name), 2)
        check(cli, 2, data=request("Source", name))
    for data in (b"", b"\0", b"Source", b"Source\0\0", request("Source", "Source"),
                 request(".Source"), request("Source."), request("a..b"), request("A=B"),
                 request("x/y"), request("x\\y"), request("x:y"), request("Source.olean"),
                 request("a"*249), request("B"*9000), request("Source", "NotFound")):
        check(cli, 2, data=data)
    check(["--library"], 2, data=request("Source"))
    check(["--library", "--all"], 2, data=request("Source"))
    check([folder/"Top.olean", "--closure"], 2)
    check(cli, 2, data=request("Source"), environment=dict(env, LEAN_PATH=""))

    if deep:
        # Span the stdin buffer and exceed the historical 1024-module cap.
        names = ["M"+str(i).zfill(4)+"x"*60 for i in range(1050)]
        for i, name in enumerate(names):
            sample(folder, name, names[i+1:i+2], [("last", True)] if i == len(names)-1 else [])
        expected = b"".join(unit(i, name, "last" if i == len(names)-1 else None)
                            for i, name in enumerate(names))
        check(cli, 0, expected, request(*names))
        check(closure(names[0]), 0, expected.replace((names[0]+".olean").encode(), b"-", 1))
        sample(folder, names[-1], [names[0]])
        check(cli, 2, data=request(names[0]))
    if sdk:
        path = sdk/"Init/Data/Option/Lemmas.olean"
        check([path, "Option.pbind_map", "--lean-path"], 0, environment=dict(env, LEAN_PATH=str(sdk)))
    print("v5 import graph:", n, "checks passed")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checker", type=Path)
    p.add_argument("--scratch", type=Path)
    p.add_argument("--sdk-lib", type=Path)
    p.add_argument("--deep", action="store_true")
    p.add_argument("--budget", action="store_true", help="use with CACHE_CHECK_VISITS=1")
    opts = p.parse_args()
    with tempfile.TemporaryDirectory(dir=opts.scratch) as d:
        verify(opts.checker.resolve(strict=True), Path(d).resolve(), opts.deep, opts.budget,
               opts.sdk_lib.resolve(strict=True) if opts.sdk_lib else None)
