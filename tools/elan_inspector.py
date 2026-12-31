#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build an offline Chinese link inspector from a completed kit and its rebuilt ELF."""
import argparse
import csv
import json
from pathlib import Path
import re
from struct import unpack_from

from elan_elf import require, sha, write
from elan_layout import ELAN, sections, symbols

TEMPLATE = Path(__file__).resolve().parents[1]/"tests/elanelf/Inspector.html"
CASES = [
    ("0000", 0x6d, "main", "REX_GOTPCRELX", "lea rdi, [rip + disp32]"),
    ("0047", 0x19b, "memcpy", "GOTPCREL", "call qword ptr [rip + disp32]"),
    ("0000", 0x74, "__libc_start_main", "PLT32", "jmp rel32"),
    ("0000", 0x46, "_DYNAMIC", "PC32", "lea rsi, [rip + disp32]"),
]


def table(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def generate(kit, built, output, relative=""):
    require(re.fullmatch(r"(?:[A-Za-z0-9_-]+/)*", relative), "relative path to kit")
    image = (built/"elan").read_bytes()
    require(sha(image) == ELAN, "Elan ELF")
    mapping = table(kit/"Layout/Sections.tsv")
    catalog = table(kit/"Objects.tsv")
    live = {r["object"] for r in mapping}
    require(len(catalog) == 929 and len(live) == 109, "object inventory")
    rows = []
    for r in catalog:
        key = r["ID"]
        rows.append([key, r["Group"], r["Library"], r["Member"], int(r["Bytes"]),
                     int(r["Assembly"]), int(r["InstructionsWithPadding"]), int(r["RELA"]),
                     r["SHA256"], int(key in live)])
    out = {s[0]: s for s in sections(image)}
    markers = {k: v for k, _, _, _, v, _ in symbols(image, out[".symtab"], out[".strtab"])}
    dynsym = list(symbols(image, out[".dynsym"], out[".dynstr"]))
    examples = []
    for key, pos, name, kind, after in CASES:
        body = (built/"Objects"/(key+".o")).read_bytes()
        require(sha(body) == rows[int(key)][8], "object identity")
        source = (kit/"Assembly"/(key+".s")).read_text(encoding="ascii").splitlines()
        line, = [r for r in source if r.startswith(f"{pos:08x}\t")]
        require(line.endswith(kind+" "+name), line)
        src = " ".join(line.split("\t")[1:-1])
        i, = [i for i, s in enumerate(sections(body)) if s[2] & 4 and s[4] <= pos < s[4]+s[5]]
        owner, = [v for v in mapping if v["object"] == key and int(v["index"]) == i]
        addr = int(owner["va"], 16)+pos-sections(body)[i][4]
        offset = int(line.split("# fixup ")[1].split()[0], 16)-pos
        n = offset+4
        a, b = body[pos:pos+n], image[addr:addr+n]
        require(len(a) == len(b) == n and a[-4:] == bytes(4), "unlinked operand")
        disp, = unpack_from("<i", b, n-4)
        target = addr+n+disp
        if name == "memcpy":
            table_ = out[".rela.dyn"]
            indices = [unpack_from("<QQq", image, p) for p in range(table_[4], table_[4]+table_[5], 24)]
            info, = [info for va, info, add in indices if va == target]
            require(info & 0xffffffff == 6 and dynsym[info >> 32][0] == name, "GOT symbol")
        elif name == "__libc_start_main":
            index = (target-out[".plt"][3])//16-1
            info, = unpack_from("<Q", image, out[".rela.plt"][4]+24*index+8)
            require(info & 0xffffffff == 7 and dynsym[info >> 32][0] == name, "PLT symbol")
        else:
            require(target == markers[name], "static symbol")
        examples.append(dict(id=key, pos=pos, address=addr, size=n, name=name, kind=kind, before=src,
                             after=after, raw=list(a), linked=list(b), target=target))
    page = TEMPLATE.read_text(encoding="utf-8")
    for k, v in (("CASES", examples), ("OBJECTS", rows), ("PREFIX", relative)):
        require(page.count("@"+k+"@") == 1, k)
        page = page.replace("@"+k+"@", json.dumps(v, separators=(",", ":")).replace("<", "\\u003c"))
    write(output, page.encode())
    print("PASS", len(rows), "objects", len(examples), "independently checked references", sha(page.encode()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("kit", type=Path, help="full extracted kit")
    p.add_argument("built", type=Path, help="successful Elan-* output")
    p.add_argument("output", type=Path, help="new HTML file in the kit or its ancestor")
    p.add_argument("--relative", default="", help="kit path relative to HTML, with trailing slash")
    generate(**vars(p.parse_args()))
