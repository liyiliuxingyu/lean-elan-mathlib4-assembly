#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Turn the fixed Windows toolchain's 32 link inputs into text for link-inputs.s.

Developer step only. No archive headers, symbol directories, import object
headers or raw executable sections are copied into the distribution.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from struct import unpack_from

from lean_inputs import contents, dependencies, sha
from link_assembly import HERE, hash_path, require


def code_table(folder):
    manifest = json.loads((HERE.parent / "tests/export/LINK-CODE.json").read_bytes())
    index = (folder / "CODE.tsv").read_bytes()
    require(sha(index) == manifest["index_sha256"], "unrecognized code manifest")
    table = {}
    for row in index.decode("ascii").splitlines()[1:]:
        key, pos, name, digest, src, expected = row.split("\t")
        require(re.fullmatch(r"u[0-9]{5}\.s", src), "invalid member path")
        table[key, int(pos)] = (name, digest, folder / src, expected)
    require(len(table) == manifest["code"], "incomplete source table")
    return table


def short_import(data):
    version, machine, stamp, count, hint, flags = unpack_from("<HHIIHH", data, 4)
    require((version, machine, stamp, count) == (0, 0x8664, 0, len(data)-20) and
            flags in (4, 5, 17), "unsupported import type")
    fields = data[20:].split(b"\0")
    require(not fields.pop() and len(fields) == (3 if flags == 17 else 2) and
            all(re.fullmatch(rb"[!-~]+", part) for part in fields), "non-ASCII import")
    return f".import {hint:04x} {flags:04x} ".encode("ascii") + b"\t".join(fields) + b"\n"


def data_text(data):
    # Only for zero-length or non-executable sections. Both the generator
    # and the native reader independently check the section headers.
    text = bytearray(b".data64 COFF\n")
    for start in range(0, len(data), 32):
        text.extend(b"\t.hex ")
        text.extend(data[start:start+32].hex().encode("ascii"))
        text.append(10)
    text.extend(b"\t.end\n")
    return text


def library_kind(key, data):
    if key.endswith(".o"):
        return "UNIT"
    require(data[:8] == b"!<arch>\n" and data[8:24].strip() == b"/", "invalid library")
    size = int(data[56:66])
    off = 68 + size + (size & 1)
    return "COFF" if data[off:off+16].strip() == b"/" else "GNU "


def export(root, code, dest):
    sources = code_table(code)
    dest.mkdir(parents=True, exist_ok=False)
    report = {}
    totals = Counter()
    for key, data in dependencies(root):
        form = library_kind(key, data)
        file = dest / (Path(key).name + ".s")
        counts = Counter()
        with file.open("xb") as out:
            for name, pos, obj, kind, spans in contents(key, data):
                require(re.fullmatch(r"[!-~]{1,63}", name) and "/" not in name and "\\" not in name,
                        "member name")
                if not counts:
                    prefix = pos-60 if pos else 0
                    out.write(f".library {form} {prefix:08x}\n".encode("ascii"))
                if kind == "code":
                    expected_name, digest, src, expected = sources.pop((key, pos))
                    text = src.read_bytes()
                    require((name, sha(obj), sha(text)) == (expected_name, digest, expected),
                            "different code or member " + name)
                elif kind == "data":
                    require(not spans, "executable data")
                    text = data_text(obj)
                else:
                    text = short_import(obj)
                out.write(f".member {len(obj):08x} {len(text):08x} {name}\n".encode("ascii"))
                out.write(text)
                counts[kind] += 1
            out.write(b".end\n")
        require(counts, "empty archive")
        totals.update(counts)
        report[key] = dict(source=file.name, source_sha256=hash_path(file),
                           source_bytes=file.stat().st_size, size=len(data),
                           variant=form.strip(), members=dict(counts))
        print(key, len(data), sum(counts.values()), flush=True)
    require(not sources and totals == Counter({"code": 3041, "data": 589, "import": 10371}),
            "link coverage changed")
    return dict(schema=1, inputs=report)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("toolchain", type=Path, help="root with lib/ and pinned LLVM libraries")
    p.add_argument("code", type=Path, help="output from lean_inputs.py")
    p.add_argument("dest", type=Path, help="new directory")
    args = p.parse_args()
    report = export(args.toolchain, args.code, args.dest)
    text = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode("ascii")
    expected = HERE / "link-sources.json"
    if expected.exists():
        require(text == expected.read_bytes(), "assembly inputs differ from the checked profile")
    with (args.dest / "link-sources.json").open("xb") as f:
        f.write(text)
    print("Verified", len(report["inputs"]), "assembly inputs")


if __name__ == "__main__":
    main()
