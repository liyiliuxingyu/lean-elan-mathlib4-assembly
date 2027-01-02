#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Extract global accessor definitions from the pinned Lean-generated C release."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import struct
import sys


def require(ok, name):
    if not ok:
        raise ValueError(name)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def save(p, b):
    with p.open("xb") as f:
        f.write(b)


def frame(b):
    return struct.pack("<I", len(b)) + b


def unpack(b):
    i = 0
    while i < len(b):
        n, = struct.unpack_from("<I", b, i)
        i += 4
        require(0 < n <= len(b) - i, "bad length")
        yield b[i:i+n]
        i += n


SYM = rb"lp?_[a-zA-Z_0-9]+"
LOCAL = rb"v_[a-zA-Z_0-9]+"
SHAPE = re.compile(
    rb"LEAN_EXPORT lean_object\* ("+SYM+rb")\(((?:lean_object\* "+LOCAL+rb"(?:, )?)*)\)\{\s*"
    rb"_start:\s*\{\s*lean_object\* ("+LOCAL+rb");\s*\3 = ([^;{}]+);\s*return \3;\s*\}\s*\}")
CAST = re.compile(rb"\(\(lean_object\*\)\(("+SYM+rb")\)\)")
ONCE = re.compile(rb"lean_obj_once\(&("+SYM+rb"), &\1_once, _init_\1\)")
PLAIN = re.compile(SYM)
KIND = {"load": 79, "value": 7265, "once": 7667}
GROUP = {"LeanSDK": 2737, "Packages": 252, "Mathlib": 12022}
CAPTURE = "b06ec42cde3270f507c08e160510bc533ebc5b1c203a68616c70ee2d72f4ad11"


def decl(x):
    return b"static const lean_object* "+x+b" = (const lean_object*)&"+x+b"_value;"


def refs(kind, x):
    prefix = "__leanasm_cell_"
    if kind == "load":
        return [x]
    if kind == "value":
        return [prefix+x+"_value"]
    require(kind == "once", "kind")
    return [prefix+x, prefix+x+"_once", prefix+"_init_"+x, "lean_obj_once_cold"]


def match(raw):
    m = SHAPE.fullmatch(raw.strip())
    if m:
        for key, pat in (("cast", CAST), ("once", ONCE), ("plain", PLAIN)):
            r = pat.fullmatch(m[4])
            if r:
                args = re.findall(LOCAL, m[2])
                require(len(args) <= 64 and len(set(args+[m[3]])) == 1+len(args), "arguments")
                return m[1], key, r[0 if key == "plain" else 1], len(args)


def qualify(form, x, lines):
    if form == "once":
        required = {b"static lean_object* "+x+b";",
                    b"static lean_once_cell_t "+x+b"_once = LEAN_ONCE_CELL_INITIALIZER;",
                    b"static lean_object* _init_"+x+b"(void){"}
        require(required <= lines, x)
        return "once"
    if form == "cast":
        if decl(x) in lines:
            return "value"
        start = b"LEAN_EXPORT const lean_object* "+x+b" = (const lean_object*)&"
        require(any(k.startswith(start) and k.endswith(b"_value;") for k in lines), x)
    else:
        require(any(a+b" lean_object* "+x+b";" in lines for a in (b"extern", b"LEAN_EXPORT")), x)
    return "load"


def extract(ir, index):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"call"))
    from cases_call import walk
    captured, previous = bytearray(), None
    total = 0
    for mod, group, name, raw in walk(ir, index):
        total += 1
        plan = match(raw)
        if not plan:
            continue
        if mod != previous:
            src = (ir/(group+"-index")/(mod.replace(".", "/")+".c")).read_bytes()
            lines = set(src.splitlines())
            previous = mod
        symbol, form, x, _ = plan
        require(name == symbol, mod)
        kind = qualify(form, x, lines)
        blob = (decl(x)+b"\n" if kind == "value" else b"")+raw
        captured += frame(b"\0".join((mod.encode(), group.encode(), kind.encode(), name, raw, blob)))
    require(total == 517741, total)
    return bytes(captured)


def records(data):
    require(digest(data) == CAPTURE, "input pin")
    names, mods, private, public = set(), set(), {}, set()
    kinds, groups = Counter(), Counter()
    for i, b in enumerate(unpack(data)):
        m, g, k, f, raw, blob = b.split(b"\0")
        kind, group, mod, name = (a.decode() for a in (k, g, m, f))
        fn, form, x, argc = match(raw)
        require(fn == f and name not in names and len(f) <= 2047 and len(x) <= 1023, name)
        require(kind in {"cast": ("load", "value"), "plain": ("load",), "once": ("once",)}[form], name)
        require(blob == (decl(x)+b"\n" if kind == "value" else b"")+raw and len(blob) <= 65536, name)
        names.add(name)
        mods.add(mod)
        kinds[kind] += 1
        groups[group] += 1
        base = x.decode()
        if kind == "load":
            public.add(base)
        else:
            for target in refs(kind, base):
                if target != "lean_obj_once_cold":
                    require(private.setdefault(target, mod) == mod, "alias collision")
        yield i, mod, group, name, kind, base, argc, raw, blob
    require(kinds == KIND and groups == GROUP, (kinds, groups))
    require((len(names), len(mods), len(private), len(public)) == (15011, 2093, 19523, 29), "totals")
    require(not names.intersection(public), "shadowed global")


def materialize(data, out):
    rows = list(records(data))
    out.mkdir(parents=True)
    save(out/"Capture.bin", data)
    with (out/"Global.tsv").open("x", encoding="utf8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow("number module group name kind base argc c_sha256 input_sha256".split())
        for *info, raw, blob in rows:
            w.writerow(info+[digest(raw), digest(blob)])
    batches = []
    for i in range(0, len(rows), 512):
        block = rows[i:i+512]
        b = b"".join(frame(row[-1]) for row in block)
        require(len(b) <= 4194304, i)
        name = "C%03d.bin" % len(batches)
        save(out/name, b)
        batches.append([name, len(block), len(b), digest(b)])
    info = {"version": 1, "definitions": len(rows), "modules": 2093, "kinds": KIND, "groups": GROUP,
            "capture": CAPTURE, "table": digest((out/"Global.tsv").read_bytes()), "batches": batches}
    save(out/"Inputs.json", (json.dumps(info, indent=2, sort_keys=True)+"\n").encode())
    print("PASS", len(rows), info["table"], len(batches), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("ir", type=Path)
    p.add_argument("index", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    materialize(extract(a.ir, a.index), a.out)
