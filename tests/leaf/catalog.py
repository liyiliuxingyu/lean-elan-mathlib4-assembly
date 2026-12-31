#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Make a self-contained function browser from the verified, emitted files."""
import argparse
from base64 import b64encode
import csv
import json
from pathlib import Path
import struct
from cases import parse, unpack, frame, save, digest
from verify import inspect_object, require, LEAF

SLOT = "~"


def pieces(plan, data, assembly, elf):
    name, _, arg, box, fields, ref = plan
    text = assembly.decode("ascii")
    key = name.encode()
    code = inspect_object(data, plan, elf)
    sizes = []
    if box >= 0:
        sizes.append(5)
    else:
        disp = 8 * (arg - 5 if elf else arg + 1)
        sizes.append(3 if arg < (6 if elf else 4) else 5 if disp < 128 else 8)
        sizes.extend(4 if slot < 15 else 7 for slot in fields)
    if ref == 1:
        sizes += [2, 2]
    if ref:
        sizes += [2, 2, 2, 3, 1, 6, 2, 4]
    sizes.append(1)
    instructions = text.split("\n"+name+":\n")[1].split("\n.size ")[0].strip().splitlines()
    require(len(sizes) == len([x for x in instructions if x.strip() != "2:"]) and sum(sizes) == len(code), name)
    offset = 560 if elf else 60
    # Factor out the name and the single dependent string-table length
    # from the bytes actually emitted. All other bytes are stored verbatim.
    if elf or len(key) > 8:
        pos = len(data)-len(key)-1
        patch, bias = (288, 2) if elf else (pos-4, 5)
        prefix = data[:patch] + bytes(4) + data[patch+4:pos]
    else:
        pos = len(data)-22
        patch = bias = 0
        prefix = data[:pos]
    suffix = data[pos+len(key):]
    back = prefix
    if patch:
        back = back[:patch] + struct.pack("<I", len(key)+bias) + back[patch+4:]
    require(back+key+suffix == data and data[offset:offset+len(code)] == code, name)
    require(SLOT not in text and text.replace(name, SLOT).replace(SLOT, name) == text, name)
    return (text.replace(name, SLOT), b64encode(prefix).decode(), b64encode(suffix).decode(),
            patch, bias, offset, tuple(sizes))


def catalog(inputs, out):
    require(digest((inputs/"Leaf.tsv").read_bytes()) == LEAF, "function index")
    report = json.loads((out/"Results.json").read_bytes())
    require(digest((out/"Results.json").read_bytes()) == "3ae9c5e70a823874c3a99d8e12fcfce753d3aa986efae3cf2a33252d61c33bce", "results")
    modules, programs, rows = {}, {}, []
    with (inputs/"Leaf.tsv").open(encoding="utf-8", newline="") as f:
        entries = csv.DictReader(f, delimiter="\t")
        for n in range(35):
            code = (inputs/f"C{n:03d}.batch").read_bytes()
            def load(key):
                data = (out/key).read_bytes()
                require(digest(data) == report["hashes"][key], key)
                return unpack(data)
            for original, win, gas, elf, src in zip(unpack(code), load(f"coff{n:03d}.obj"), load(f"coff{n:03d}.asm"),
                                                    load(f"elf{n:03d}.obj"), load(f"elf{n:03d}.asm"), strict=True):
                meta = next(entries)
                plan = parse(original)
                name, argc, arg, box, fields, ref = plan
                require(int(meta["number"]) == len(rows) and name == meta["symbol"] and digest(original) == meta["c_sha256"], name)
                mod = modules.setdefault((meta["group"], meta["module"]), len(modules))
                pairs = [programs.setdefault(pieces(plan, b, a, t), len(programs))
                         for b, a, t in ((win, gas, False), (elf, src, True))]
                s = original.decode("ascii")
                require(SLOT not in s and s.count(name) == 1, name)
                rows.append([mod, name, argc, arg, box, fields, ref, s.replace(name, SLOT), *pairs])
        require(next(entries, None) is None and len(rows) == 17556, "incomplete catalog")
    return dict(modules=list(modules), programs=list(programs), rows=rows)


def make(inputs, outputs, template, destination):
    data = catalog(inputs, outputs)
    html = template.read_text("utf-8")
    require(html.count("@CATALOG@") == 1, "template")
    body = json.dumps(data, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
    save(destination, html.replace("@CATALOG@", body).encode())
    print("PASS", len(data["rows"]), len(data["modules"]), len(data["programs"]), len(body), digest(destination.read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("inputs", "outputs", "template", "destination"):
        p.add_argument(k, type=Path)
    make(**vars(p.parse_args()))
