#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independent grammar and corpus builder for lean-c-leaf. No toolchain needed."""
import argparse
import csv
import hashlib
from pathlib import Path
import re
import struct
from collections import Counter
import json

FUNCTIONS = "51ad06aea3902a7a042211c145706167851fa585fa1a524acdcf250e09aa61b1"
MODULES = "03a2e8c929bcb912b52457eb0088e216c412d9c262e4275a8b184a47c4f56e07"
V = r"v_\w{1,766}"
HEADER = re.compile(
    r"LEAN_EXPORT\s+lean_object\s*\*\s*(l(?:p)?_\w+)\s*\(([^()]*)\)\s*"
    r"\{\s*_start\s*:\s*\{\s*([^{}]+)\s*\}\s*\}\s*", re.ASCII)
DECL = re.compile(r"lean_object\s*\*\s*("+V+r")", re.ASCII)
RET = re.compile(r"return\s+("+V+r")", re.ASCII)
REF = re.compile(r"lean_inc(_ref)?\s*\(\s*("+V+r")\s*\)", re.ASCII)
FIELD = re.compile(r"("+V+r")\s*=\s*lean_ctor_get\s*\(\s*("+V+r")\s*,\s*(0|[1-9]\d{0,2})\s*\)", re.ASCII)
BOX = re.compile(r"("+V+r")\s*=\s*lean_box\s*\(\s*(0|[1-9]\d{0,9})\s*\)", re.ASCII)


def parse(data):
    if not 1 <= len(data) <= 65536 or not data.isascii() or b"\0" in data:
        return
    match = HEADER.fullmatch(data.decode().strip(" \r\n\t"))
    if not match or len(match[1]) > 2047:
        return
    args = []
    if match[2].strip():
        for param in match[2].split(","):
            m = DECL.fullmatch(param.strip())
            if not m or m[1] in args or len(args) >= 64:
                return
            args.append(m[1])
    lines = [s.strip() for s in match[3].split(";")]
    if len(lines) < 2 or lines.pop():
        return
    ret = RET.fullmatch(lines.pop())
    if not ret:
        return
    locals_ = []
    while lines and (decl := DECL.fullmatch(lines[0])):
        name = decl[1]
        if name in args or name in locals_ or len(locals_) >= 32:
            return
        locals_.append(name)
        lines.pop(0)
    ref = 0
    if lines and (inc := REF.fullmatch(lines[-1])):
        if inc[2] != ret[1]:
            return
        ref = 2 if inc[1] else 1
        lines.pop()
    if len(lines) != len(locals_):
        return
    box = -1
    arg = -1
    fields = []
    if len(lines) == 1 and (constant := BOX.fullmatch(lines[0])):
        box = int(constant[2])
        if locals_ != [constant[1]] or ret[1] != constant[1] or ref or box > 0x7fffffff:
            return
    elif lines:
        if not ref or ret[1] != locals_[-1]:
            return
        for i, line in enumerate(lines):
            m = FIELD.fullmatch(line)
            if not m or m[1] != locals_[i] or int(m[3]) > 254:
                return
            if i:
                if m[2] != locals_[i-1]:
                    return
            elif m[2] in args:
                arg = args.index(m[2])
            else:
                return
            fields.append(int(m[3]))
    elif ret[1] in args:
        arg = args.index(ret[1])
    else:
        return
    return (match[1], len(args), arg, box, tuple(fields), ref)


def digest(value):
    return hashlib.sha256(value).hexdigest()


def frame(data):
    return struct.pack("<I", len(data)) + data


def unpack(data):
    pos = 0
    while pos < len(data):
        n, = struct.unpack_from("<I", data, pos)
        pos += 4
        if n == 0 or pos+n > len(data):
            raise ValueError("incomplete record")
        yield data[pos:pos+n]
        pos += n


def save(path, data):
    with path.open("xb") as f:
        f.write(data)


def extract(ir, index, out):
    """Use exact spans from the indexed source release and verify all module hashes."""
    for file, pin in (("Functions.tsv", FUNCTIONS), ("Modules.tsv", MODULES)):
        if digest((index / file).read_bytes()) != pin:
            raise ValueError(file)
    out.mkdir(parents=True)
    hits = Counter()
    groups = Counter()
    names = set()
    modules = set()
    code = []
    batches = []
    seen = 0
    selected = 0
    nbytes = 0

    def flush():
        if code:
            part = b"".join(code)
            name = "C%03d.batch" % len(batches)
            save(out / name, part)
            batches.append([name, len(code), len(part), digest(part)])
            code.clear()

    with (index / "Functions.tsv").open("rb") as f, (index / "Modules.tsv").open(encoding="utf-8", newline="") as g, (out / "Leaf.tsv").open("x", encoding="utf-8", newline="") as h:
        rows = csv.writer(h, delimiter="\t", lineterminator="\n")
        rows.writerow("number group module symbol arity argument box fields ref c_sha256".split())
        f.readline()
        for m in csv.DictReader(g, delimiter="\t"):
            module, group = m["module"], m["group"]
            if f.tell() != int(m["index_offset"]) or not re.fullmatch(r"[\w.]+", module):
                raise ValueError(module)
            base = ir / (group+"-index")
            c = (base / (module.replace(".", "/") + ".c")).read_bytes()
            if digest(c) != m["c_sha256"]:
                raise ValueError(module)
            block = f.read(int(m["index_bytes"])).splitlines()
            if len(block) != int(m["functions"]):
                raise ValueError(module)
            for row in block:
                mod, symbol, _, offset, count, _ = row.split(b"\t", 5)
                data = c[int(offset):int(offset)+int(count)]
                seen += 1
                nbytes += len(data)
                if mod != module.encode() or len(data) != int(count) or symbol not in data.split(b"{", 1)[0]:
                    raise ValueError((mod, symbol))
                plan = parse(data)
                if not plan:
                    continue
                name, argc, arg, box, fields, ref = plan
                if name.encode() != symbol:
                    raise ValueError(symbol)
                kind = "box" if box >= 0 else "field" if fields else ["return", "inc", "inc_ref"][ref]
                hits[kind] += 1
                groups[group] += 1
                names.add(name)
                modules.add(module)
                rows.writerow((selected, group, module, name, argc, arg, box, ",".join(map(str, fields)), ref, digest(data)))
                selected += 1
                code.append(frame(data))
                if len(code) == 512:
                    flush()
        if f.read() or seen != 517741:
            raise ValueError(seen)
        flush()
    report = dict(candidates=seen, candidate_bytes=nbytes, selected=selected, symbols=len(names),
                  modules=len(modules), forms=hits, groups=groups, batches=batches,
                  leaf_sha256=digest((out / "Leaf.tsv").read_bytes()))
    save(out / "Counts.json", (json.dumps(report, indent=2, sort_keys=True)+"\n").encode())
    print({k: v for k, v in report.items() if k != "batches"})


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("ir", type=Path, help="Windows index root containing LeanSDK-index, Packages-index and Mathlib-index")
    p.add_argument("index", type=Path, help="directory with pinned Modules.tsv and Functions.tsv")
    p.add_argument("out", type=Path, help="new output directory")
    a = p.parse_args()
    extract(a.ir, a.index, a.out)
