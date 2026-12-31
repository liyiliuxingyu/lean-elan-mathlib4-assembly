#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Make a standalone, data-backed view of Mathlib.Data.Bool.Basic prologues."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from stack_frames import assess, require
from field_export import PROGRAMS

TEST = Path(__file__).resolve().parents[1]/"tests/payload"
OBJECT = "d340a77157a120e62540116615d275c8a62b924072b7873532d4ea5703597b4c"
SOURCE = "887bed8a7798f67d9704c9da0c36d66758604707cbc4ee46f90edcaeddac6310"


def demo(program, source, scratch):
    listing = source.read_bytes()
    require(sha256(listing).hexdigest() == SOURCE, "Mathlib.Data.Bool.Basic for Windows")
    require(sha256(program.read_bytes()).hexdigest() in PROGRAMS.values(), "assembler")
    old = b"000005ea\t.uwop 04 ALLOC_SMALL 04\n"
    new = b"000005ea\t.uwop 04 ALLOC_SMALL 05\n"
    require(listing.count(old) == 1 and old != new, "allocation record")

    def trial(folder, name, body):
        asm, obj = folder/(name+".s"), folder/(name+".o")
        asm.write_bytes(body)
        for args in [("build", asm, obj), ("check", obj, asm)]:
            subprocess.run([program, *args], cwd=folder, check=True, stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, timeout=120)
        raw = obj.read_bytes()
        frames = []
        totals = assess(raw, body, frames.append)
        return raw, totals, frames

    with TemporaryDirectory(dir=scratch) as td:
        folder = Path(td)
        data, count, frames = trial(folder, "Original", listing)
        # This deliberately inconsistent object is never linked or executed.
        other, negative, changed = trial(folder, "Fixture", listing.replace(old, new))
        require(sha256(data).hexdigest() == OBJECT, "object")
        require(count["ranges"] == 5 and count["direct"] == count["operations"] == 9, count)
        diff = [[i, a, b] for i, (a, b) in enumerate(zip(data, other, strict=True)) if a != b]
        require(diff == [[0x5eb, 0x42, 0x52]], diff)
        require(negative["mismatch"] == 1 and negative["direct"] == 8, negative)
        require(changed[0]["ops"][0]["check"] == "mismatch" and changed[1:] == frames[1:], "scope")
    for f in frames:
        start, stop = f["start"], f["end"]
        require(data[start:stop] == other[start:stop], "code changed")
        require(all(op["op"] in ("ALLOC_SMALL", "PUSH_NONVOL") for op in f["ops"]), f)
        require(len(f["rows"]) == len(f["ops"]), "non-stack prologue instruction")
        require([o["line"] for o in f["ops"]] == list(range(len(f["rows"])-1, -1, -1)), f)
        offset = f["table"]
        token = b"%08x\t.pdata " % offset
        at = listing.index(token)
        f["record"] = listing[at:listing.index(b"\n", at)].decode("ascii")
        f["refs"] = []
        for i in (0, 4, 8):
            mark = b"\t.reloc %08x %08x " % (f["section"], i)
            p = listing.index(mark)
            f["refs"].append(listing[p-8:listing.index(b"\n", p)].decode("ascii"))
        f["bytes"] = data[start:start+f["prolog"]].hex()
    return dict(frames=frames, source=SOURCE, original=OBJECT, altered=sha256(other).hexdigest(),
                change=diff[0], example=changed[0]["ops"][0])


def make(app, source, dest):
    result = demo(app.resolve(strict=True), source, dest.resolve().parent)
    src = (TEST/"Frames.html").read_text("utf-8")
    require(src.count("@@FRAMES@@") == 1, "template")
    payload = json.dumps(result, ensure_ascii=True, sort_keys=True,
                         separators=(",", ":")).replace("<", r"\u003c")
    page = src.replace("@@FRAMES@@", payload).encode("utf-8")
    with dest.open("xb") as f:
        f.write(page)
    print("PASS five ranges, nine operations, one negative control", sha256(page).hexdigest())


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("program", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    a = parser.parse_args()
    make(a.program, a.source, a.output)
