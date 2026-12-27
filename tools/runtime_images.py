#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Produce checked, standalone assembly sources from the pinned runtime libraries."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tempfile

from assembly_export import require

INPUTS = Path(__file__).with_name("image-inputs.json")
LIBRARIES = {"Core": 41, "Runtime": 34, "Solver": 92}


def digest(data):
    return sha256(data).hexdigest()


def checked(root, name, expected):
    path = (root / name).resolve(strict=True)
    require(path.is_relative_to(root) and path.is_file(), "unexpected input")
    data = path.read_bytes()
    require(digest(data) == expected, f"unexpected input digest: {name}")
    return data


def members(raw, count):
    """Read GNU short-name members in order, without exporting any index bytes."""
    require(raw[:8] == b"!<arch>\n", "not a GNU archive")
    pos = 8
    seen = set()
    while pos < len(raw):
        header = raw[pos:pos + 60]
        require(len(header) == 60 and header[58:] == b"\x60\n", "archive header")
        name = header[:16].rstrip().decode("ascii")
        size = int(header[48:58])
        start = pos + 60
        end = start + size
        require(size > 0 and end <= len(raw), "member size")
        if pos == 8:
            require(name == "/", "missing GNU index")
        else:
            require(re.fullmatch(r"[su][0-9]{3}\.o/", name) and name not in seen, "member name")
            seen.add(name)
            yield name[:-1], raw[start:end]
        if size % 2:
            require(raw[end:end + 1] == b"\n", "member padding")
        pos = end + size % 2
    require(pos == len(raw) and len(seen) == count, "archive size or member count")


def sources(root, spec):
    for group, count in LIBRARIES.items():
        name, expected = spec["archives"][group]
        for key, data in members(checked(root, name, expected), count):
            yield group, key, data
    for name, expected in spec["programs"].items():
        require(re.fullmatch(r"[A-Za-z_][A-Za-z_0-9-]*\.o", name), "driver name")
        yield "Programs", name, checked(root, name, expected)


def stats(text, target):
    """Count only instructions, never directive bytes or annotations."""
    tag = b".image64 COFF" if target == "windows" else b".image64 ELF"
    lines = text.splitlines()
    require(lines and lines[0] == tag, "wrong object type")
    require(lines[-1].endswith(b"\t.end"), "missing end marker")
    code = False
    start = size = sections = count = fixups = 0
    for row in lines[1:]:
        require(len(row) > 9 and row[8] == 9, "missing offset")
        body = row[9:].partition(b"\t#")[0]
        if body.startswith(b".code "):
            require(not code, "nested section")
            code = True
            start = int(row[:8], 16)
            sections += 1
        elif body == b".endcode":
            require(code and int(row[:8], 16) > start, "section end")
            code = False
            size += int(row[:8], 16) - start
        elif code and body.startswith(b".quad "):
            require(target == "windows" and re.fullmatch(rb"\.quad 0x[0-9a-f]{16}", body)
                    and int(row[:8], 16) == start, "invalid leading binary64 data")
            start += 8
        elif code:
            require(not body.startswith(b".") or body.startswith(b".nops "), "data in code")
            count += 1
            fixups += b"\t# fixup " in row
        else:
            require(body.startswith(b".hex ") or body == b".end", "instruction outside code")
    require(not code, "unterminated section")
    return dict(code_bytes=size, sections=sections, instructions=count, code_relocations=fixups)


def run(*args):
    p = subprocess.run(args, check=True, capture_output=True, timeout=120, stdin=subprocess.DEVNULL)
    return p.stdout


def export(target, support, reader, assembler, out):
    support = support.resolve(strict=True)
    out = out.resolve()
    require(not out.exists() and not out.is_relative_to(support), "use a new, separate directory")
    out.parent.mkdir(parents=True, exist_ok=True)
    spec = json.loads(INPUTS.read_bytes())[target]
    totals = dict(objects=0, object_bytes=0, source_bytes=0, without_code=0, code_bytes=0,
                  sections=0, instructions=0, code_relocations=0)
    inventory = {group: [] for group in (*LIBRARIES, "Programs")}
    checks = {}
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        dest = Path(temp) / "sources"
        for group in inventory:
            (dest / group).mkdir(parents=True)
        for name, expected in spec["metadata"].items():
            p = dest / "Metadata" / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(checked(support, name, expected))
        unit_names = {}
        for filename, prefix in [("RUNTIME.json", "lean/" if target == "windows" else ""),
                                 ("SOLVER.json", "cadical/")]:
            if filename in spec["metadata"]:
                units = json.loads((dest / "Metadata" / filename).read_bytes())["units"]
                for key, item in units.items():
                    checksum = item["direct_sha256"] if target == "windows" else item["direct"]
                    unit_names[checksum] = prefix + key
        catalog = ["unit\tsource\tcode_bytes\tinstructions\tcode_relocations\tobject_sha256\n"]
        for group, name, raw in sources(support, spec):
            obj = Path(temp) / "unit.o"
            src = dest / group / (name[:-2] + ".s")
            obj.write_bytes(raw)
            run(reader, "--image", obj, src)
            require(obj.read_bytes() == raw, "reader modified its input")
            obj.unlink()
            # The only assembly input left for the writer is the text.
            run(assembler, src, obj)
            require(obj.read_bytes() == raw, f"object differs: {group}/{name}")
            obj.unlink()
            text = src.read_bytes()
            record = stats(text, target)
            for key, value in record.items():
                totals[key] += value
            totals["objects"] += 1
            totals["object_bytes"] += len(raw)
            totals["source_bytes"] += len(text)
            totals["without_code"] += record["instructions"] == 0
            relative = src.relative_to(dest).as_posix()
            unit = unit_names.get(digest(raw))
            require(unit or group == "Programs", f"unknown library object: {name}")
            unit = unit or "entries/" + name
            checks[relative] = dict(unit=unit, source=digest(text), object=digest(raw), **record)
            catalog.append(f"{unit}\t{relative}\t{record['code_bytes']}\t{record['instructions']}\t"
                           f"{record['code_relocations']}\t{digest(raw)}\n")
            inventory[group].append(f"{name}\t{digest(raw)}\n")
        # The member list controls order. All new archive indexes must be
        # generated from the reconstructed object symbols.
        for group, rows in inventory.items():
            (dest / group / "MEMBERS.tsv").write_bytes("".join(rows).encode("ascii"))
        (dest / "TARGET.txt").write_bytes((target + "\n").encode("ascii"))
        (dest / "UNITS.tsv").write_bytes("".join(catalog).encode("utf-8"))
        manifest = dict(schema=1, target=target, inputs=spec, totals=totals, units=checks)
        (dest / "IMAGES.json").write_bytes((json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode())
        dest.rename(out)
    print(target, json.dumps(totals, sort_keys=True))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--target", choices=["windows", "linux"], required=True)
    for arg in ("support", "reader", "assembler", "out"):
        cli.add_argument("--" + arg, type=Path, required=True)
    args = cli.parse_args()
    export(args.target, args.support, args.reader.resolve(strict=True),
           args.assembler.resolve(strict=True), args.out)


if __name__ == "__main__":
    main()
