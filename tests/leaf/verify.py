#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently check two ABIs, the raw object layout, instruction bytes and both round trips."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import struct
import subprocess
from cases import digest, frame, parse, unpack, save

LEAF = "9dfec5bc6ef2634056b28ee7e92c2f6600fd4b26a1dcb1d9f3f70037d9918039"


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def machine(plan, elf):
    _, argc, arg, box, fields, ref = plan
    if box >= 0:
        return b"\xb8" + struct.pack("<I", box * 2 + 1) + b"\xc3"
    require(0 <= arg < argc, plan)
    regs = ["4889f8", "4889f0", "4889d0", "4889c8", "4c89c0", "4c89c8"] if elf else ["4889c8", "4889d0", "4c89c0", "4c89c8"]
    def load(base, disp):
        return (bytes([72, 139, (64 if disp < 128 else 128) + base]) +
                (b"\x24" if base == 4 else b"") + struct.pack("<b" if disp < 128 else "<i", disp))
    code = bytes.fromhex(regs[arg]) if arg < len(regs) else load(4, 8 * (arg - 5 if elf else arg + 1))
    for which in fields:
        code += load(0, 8 + 8 * which)
    if ref:
        # rc positive: add 1. rc unsigned > 0x90000000: atomic subtract 1.
        cold = bytes.fromhex("81 f9 00000090 76 04 f0 83 28 01")
        body = bytes.fromhex("8b 08 85 c9 7e 04 83 00 01 c3") + cold
        if ref == 1:
            code += b"\xa8\x01\x75" + bytes([len(body)])
        code += body
    return code + b"\xc3"


def inspect_object(blob, plan, elf):
    name = plan[0].encode()
    code = machine(plan, elf)
    n = len(code)
    if elf:
        hdr = struct.unpack_from("<16sHHIQQQIHHHHHH", blob)
        require(hdr == (b"\x7fELF\x02\x01\x01" + bytes(9), 1, 62, 1, 0, 0, 64, 0, 64, 0, 0, 64, 6, 4), hdr)
        sh = [struct.unpack_from("<IIQQQQIIQQ", blob, 64 + i*64) for i in range(6)]
        strings = b"\0.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0"
        require(sh == [(0,)*10, (1, 1, 6, 0, 560, n, 0, 0, 16, 0),
                       (7, 2, 0, 0, 448, 48, 3, 1, 8, 24),
                       (15, 3, 0, 0, 560+n, len(name)+2, 0, 0, 1, 0),
                       (23, 3, 0, 0, 496, len(strings), 0, 0, 1, 0),
                       (33, 1, 0, 0, 560, 0, 0, 0, 1, 0)], sh)
        require(blob[448:472] == bytes(24) and struct.unpack_from("<IBBHQQ", blob, 472) == (1, 18, 0, 1, 0, n), name)
        require(blob[496:560] == strings.ljust(64, b"\0"), name)
        require(blob[560+n:] == b"\0" + name + b"\0", name)
        start = 560
    else:
        hdr = struct.unpack_from("<HHIIIHH", blob)
        sec = struct.unpack_from("<8sIIIIIIHHI", blob, 20)
        require(hdr == (0x8664, 1, 0, 60+n, 1, 0, 0), hdr)
        require(sec == (b".text\0\0\0", 0, 0, n, 60, 0, 0, 0, 0, 0x60500020), sec)
        raw = name.ljust(8, b"\0") if len(name) <= 8 else struct.pack("<II", 0, 4)
        symbol = struct.unpack_from("<8sIhHBB", blob, 60+n)
        require(symbol == (raw, 0, 1, 32, 2, 0), symbol)
        strings = b"" if len(name) <= 8 else name+b"\0"
        require(blob[78+n:] == struct.pack("<I", 4+len(strings)) + strings, name)
        start = 60
    require(blob[start:start+n] == code, (name, blob[start:start+n].hex(), code.hex()))
    return code


def verify(tool, inputs, out):
    tool = tool.resolve(strict=True)
    inputs = inputs.resolve(strict=True)
    out = out.resolve()
    out.mkdir(parents=True)
    report = json.loads((inputs / "Counts.json").read_bytes())
    require(digest((inputs / "Leaf.tsv").read_bytes()) == report["leaf_sha256"] == LEAF, "index hash")
    hashes = {}
    stats = Counter()
    with (inputs / "Leaf.tsv").open(encoding="utf8", newline="") as f:
        rows = csv.DictReader(f, delimiter="\t")
        for key, count, size, pin in report["batches"]:
            number = stats["batches"]
            require(key == f"C{number:03d}.batch", key)
            src = inputs / key
            data = src.read_bytes()
            require(len(data) == size and digest(data) == pin, key)
            plans = []
            for body in unpack(data):
                row = next(rows)
                plan = parse(body)
                require(plan and digest(body) == row["c_sha256"] and plan[0] == row["symbol"], row)
                name, n, arg, box, fields, ref = plan
                require([row[k] for k in ["arity", "argument", "box", "fields", "ref"]] ==
                        [str(n), str(arg), str(box), ",".join(map(str, fields)), str(ref)], row)
                plans.append(plan)
                stats["parameters"] += n
                stats["field_loads"] += len(fields)
                stats["max_depth"] = max(stats["max_depth"], len(fields))
                stats["max_arity"] = max(stats["max_arity"], n)
            require(len(plans) == count, key)
            for target in ("coff", "elf"):
                elf = target == "elf"
                stem = f"{target}{number:03d}"
                def produce(option, origin, suffix):
                    path = out / (stem + suffix)
                    p = subprocess.run([tool, "--batch-"+option, origin, path], cwd=out,
                                       stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
                    require((p.returncode, p.stdout, p.stderr) == (0, b"", b""), (key, option, p))
                    return path
                obj = produce(target, src, ".obj")
                asm = produce("recover", obj, ".asm")
                back = produce("assemble", asm, ".back")
                direct = produce("asm-"+target, src, ".direct")
                require(obj.read_bytes() == back.read_bytes() and asm.read_bytes() == direct.read_bytes(), stem)
                for filename in (obj, asm):
                    hashes[filename.name] = digest(filename.read_bytes())
                for plan, b, a in zip(plans, unpack(obj.read_bytes()), unpack(asm.read_bytes()), strict=True):
                    code = inspect_object(b, plan, elf)
                    require(a.count(b"\n"+plan[0].encode()+b":\n") == 1, plan[0])
                    stats[target + "_functions"] += 1
                    stats[target + "_bytes"] += len(b)
                    stats[target + "_code"] += len(code)
                    stats[target + "_text"] += len(a)
                    stats[target + "_stack_arguments"] += int(plan[2] >= (6 if elf else 4))
            stats["batches"] += 1
            print("PASS", key, count, stats["coff_functions"], flush=True)
        require(next(rows, None) is None and stats["coff_functions"] == stats["elf_functions"] == 17556, stats)
    save(out / "Results.json", (json.dumps(dict(counts=stats, hashes=hashes), sort_keys=True, indent=2)+"\n").encode())
    print("PASS", dict(stats), digest((out/"Results.json").read_bytes()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", type=Path)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("out", type=Path)
    verify(**vars(parser.parse_args()))
