#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Export the pinned Windows link dependencies as checked x64 instruction sources."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from struct import unpack_from
import subprocess
import tempfile

from lean_layout import members
from lean_rebuild import profile
from link_assembly import require


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dependencies(root):
    tools = profile()["tools"]
    names = sorted(key for key in tools if key.startswith("lib/"))
    require(len(names) == 32, "wrong toolchain input count")
    for key in names:
        data = (root / key).read_bytes()
        require(sha(data) == tools[key], "unrecognized input " + key)
        yield key, data


def contents(key, data):
    """Use real member offsets. Short imports have no COFF section table."""
    for name, offset in members(key, data):
        size = int(data[offset-12:offset-2]) if offset else len(data)
        obj = data[offset:offset+size]
        require(len(obj) == size >= 20, "short member")
        code = []
        if obj.startswith(b"\0\0\xff\xff"):
            version, machine, _, length = unpack_from("<HHII", obj, 4)
            require(version == 0 and machine == 0x8664 and length == size-20, "bad import")
            kind = "import"
        else:
            machine, count, _, _, _, opt, _ = unpack_from("<HHIIIHH", obj)
            require(machine == 0x8664 and not opt and count and 20+40*count <= size,
                    "not a regular x64 object")
            for j in range(count):
                length, start, flags = unpack_from("<II12xI", obj, 36+40*j)
                if length and flags & (0x20 | 0x20000000):
                    require(flags & 0x20 and start and start + length <= size, "invalid code")
                    code.append((start, start+length))
            kind = "code" if code else "data"
        yield name.decode("ascii"), offset, obj, kind, sorted(code)


def run(*args, status=0):
    p = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
    require(p.returncode == status, f"{Path(args[0]).name} returned {p.returncode}: "
            f"{p.stdout[:100]!r} {p.stderr[:100]!r}")


def inspect(text, spans, result):
    lines = text.splitlines()
    require(lines[0] == b".image64 COFF", "not an x64 object image")
    active = False
    ranges = []
    typed = (b".asciz ", b".long ", b".8byte ", b".tfloat ", b".word ")
    first = None
    for line in lines[1:]:
        col, body = line.split(b"\t", 1)
        if body.startswith(b".code "):
            require(not active, "nested code")
            start, active = int(col, 16), True
        elif body == b".endcode":
            require(active, "unexpected endcode")
            ranges.append((start, int(col, 16)))
            active = False
        elif active:
            require(not body.startswith(b".hex"), "raw code")
            if body.startswith(typed):
                if not first:
                    first = line
                result["typed_rows"] += 1
            elif body.startswith(b".quad "):
                result["quad_rows"] += 1
            else:
                result["instruction_rows"] += 1
                if b"{evex} " in body:
                    result["evex"] += 1
    require(not active and ranges == spans, "text and COFF code intervals disagree")
    return first


def export(root, reader, assembler, dest):
    dest.mkdir(parents=True, exist_ok=False)
    table = ["file\toffset\tmember\tobject_sha256\tsource\tsource_sha256"]
    result = Counter()
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        original, rebuilt, changed = (Path(tmp) / n for n in ("orig.obj", "actual.obj", "bad.s"))
        for key, data in dependencies(root):
            result["files"] += 1
            result["input_bytes"] += len(data)
            for name, pos, raw, kind, spans in contents(key, data):
                number = result["members"]
                result["members"] += 1
                result[kind] += 1
                if kind != "code":
                    continue
                result["code_bytes"] += sum(b-a for a, b in spans)
                result["code_sections"] += len(spans)
                result["object_bytes"] += len(raw)
                original.write_bytes(raw)
                path = dest / f"u{number:05d}.s"
                run(reader, "--image", original, path)
                text = path.read_bytes()
                first = inspect(text, spans, result)
                result["text_bytes"] += len(text)
                run(assembler, path, rebuilt)
                require(rebuilt.read_bytes() == raw, f"different bytes in {key}/{name} at {pos}")
                rebuilt.unlink()
                if first:
                    # Change a data value, preserving the type and total length.
                    at = text.index(first) + len(first) - (2 if b".asciz " in first else 1)
                    ch = b"0" if text[at] != 48 else b"1"
                    changed.write_bytes(text[:at]+ch+text[at+1:])
                    run(assembler, changed, rebuilt, status=1)
                    require(not rebuilt.exists(), "modified inline pool accepted")
                    result["inline_rejections"] += 1
                table.append("\t".join([key, str(pos), name, sha(raw), path.name, sha(text)]))
            print(key, result["code"], flush=True)
    index = ("\n".join(table)+"\n").encode("ascii")
    require(result["members"] == 14001 and result["code"] == 3041 and result["data"] == 589
            and result["import"] == 10371 and result["code_bytes"] == 9311852
            and result["inline_rejections"] == 14, "unexpected coverage")
    report = dict(result, schema=1, index_sha256=sha(index))
    (dest / "CODE.tsv").write_bytes(index)
    (dest / "CODE.json").write_bytes((json.dumps(report, indent=2, sort_keys=True)+"\n").encode())
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("toolchain", type=Path, help="directory containing the pinned lib/ tree")
    p.add_argument("reader", type=Path)
    p.add_argument("assembler", type=Path)
    p.add_argument("dest", type=Path, help="new directory")
    a = p.parse_args()
    print(export(a.toolchain, a.reader.resolve(), a.assembler.resolve(), a.dest))
