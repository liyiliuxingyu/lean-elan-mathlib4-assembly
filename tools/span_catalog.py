#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Pair generated C, the two compiler listings and native per-function byte ranges.

Inputs are the trusted LeanAsm 4.39 module exports. Object code is read as
data, never linked into this program. A symbol only counts when its complete
disassembly reproduces all code bytes in the indicated object file range.
"""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
import re
import subprocess

TARGETS = ("Windows", "Linux")
GROUPS = ("LeanSDK", "Packages", "Mathlib")
TABLE = b"format\tsymbol\tsection\tsymbol_index\tfile_offset\tcode_bytes\trelocations\tsha256"
EXT = {".c": "c", ".lean": "lean", ".o": "object", ".s": "assembly", ".disasm.txt": "disassembly"}
HEADER = ("module", "symbol", "c_line", "c_offset", "c_length")
COLUMNS = ("section", "symbol_index", "file_offset", "code_bytes", "relocations", "sha256",
           "instructions", "assembly_offset", "assembly_length", "disassembly_offset", "disassembly_length")
FIELDS = HEADER + tuple(t.lower()+"_"+k for t in TARGETS for k in COLUMNS)
START = re.compile(rb"^(?:LEAN_EXPORT [A-Za-z0-9_*]+ +(\w+)|(lean_object\* run_main|int main))"
                   rb"\([^(){}\r\n]*\) *\{[ \t]*\r?$", re.M)
TOKEN = re.compile(rb"""//[^\r\n]*|/\*.*?\*/|"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|[{}]""", re.S)
END = b"# -- End function"


def require(ok, *why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def bodies(data):
    """Read only the fixed generated-C grammar. Store half-open byte ranges."""
    result = {}
    prev, line, last = 0, 1, 0
    for m in START.finditer(data):
        name = m[1] or m[2].split()[1]
        pos = m.start()
        require(name not in result and pos >= last, "duplicated or nested", name)
        line += data.count(b"\n", prev, pos)
        prev = pos
        depth = 1
        for token in TOKEN.finditer(data, m.end()):
            ch = data[token.start()]
            if ch == 123:
                depth += 1
            elif ch == 125:
                depth -= 1
                if depth == 0:
                    last = token.end()
                    result[name] = (line, pos, last-pos)
                    break
        require(depth == 0, "unterminated function", name)
    return result


def labels(path):
    result = {}
    with path.open("rb") as f:
        require(f.readline().split() == [b"module", b"symbol", b"assembly_byte_offset",
                                         b"disassembly_byte_offset"], path)
        for line in f:
            mod, sym, start, listing = line.split()
            named = result.setdefault(mod.decode("ascii"), {})
            require(sym not in named, "duplicate label", sym)
            named[sym] = int(start), int(listing)
    return result


def machine_ranges(table, target):
    rows = table.splitlines()
    require(rows and rows[0] == TABLE, "unexpected lean-span header")
    result = {}
    for row in rows[1:]:
        fmt, sym, sec, index, offset, size, count, h = row.split(b"\t")
        require(fmt == (b"COFF" if target == "Windows" else b"ELF64"), fmt, target)
        require(sym not in result and re.fullmatch(rb"[A-Za-z_]\w*", sym), "duplicate or bad name", sym)
        result[sym] = (int(sec), int(index), int(offset), int(size), int(count), h.decode("ascii"))
    return result


def match_bytes(body, listing, begin, end, relocations):
    """Read LLVM's raw byte column. A relocation row has no instruction bytes."""
    cursor = instructions = seen = 0
    for line in listing[begin:end].splitlines():
        # LLVM puts a second annotation, for example a RIP target, on
        # a separate comment line after a vector lane description.
        if not line or line.startswith(b" "*72 + b"# "):
            continue
        if line.startswith(b"\t\t"):
            offset = int(line[2:18], 16)
            require(line[18:19] == b":" and 0 <= offset < len(body), "relocation offset", line[:80])
            seen += 1
            continue
        prefix, tab, instruction = line.partition(b"\t")
        address, colon, raw = prefix.partition(b":")
        require(tab and colon and instruction and int(address, 16) == cursor, "instruction address", line[:80])
        data = bytes.fromhex(raw.decode("ascii"))
        require(1 <= len(data) <= 15 and body.startswith(data, cursor), "instruction bytes", line[:80])
        cursor += len(data)
        instructions += 1
    require(cursor == len(body) and seen == relocations, "incomplete listing", cursor, len(body), seen, relocations)
    return instructions


def collect_target(target, table, anchors, objects, assembly, listing):
    native = machine_ranges(table, target)
    require(native.keys() == anchors.keys(), "label set", target)
    result = {}
    for name, entry in native.items():
        section, index, off, size, reloc, h = entry
        require(section > 0 and index > 0 and off > 0 and size > 0 and off+size <= len(objects), name)
        body = objects[off:off+size]
        require(h == digest(body), "machine code digest", name)
        a, d = anchors[name]
        require(assembly.startswith(name+b":", a), "assembly label", name)
        require(listing.startswith(b"0000000000000000 <"+name+b">:", d), "listing label", name)
        asm_end = assembly.index(END, a)+len(END)
        begin = listing.index(b"\n", d)+1
        end = listing.find(b"\n\nDisassembly of section ", begin)
        end = len(listing) if end < 0 else end
        try:
            number = match_bytes(body, listing, begin, end, reloc)
        except Exception as exc:
            raise ValueError(target, name, exc) from exc
        result[name] = (*entry, number, a, asm_end-a, d, end-d)
    return result


def combine(module, c, win, linux):
    definitions = bodies(c)
    require(win.keys() == linux.keys() == definitions.keys(), module, "C and object function sets")
    for sym, loc in definitions.items():
        yield (module, sym.decode("ascii"), *loc, *win[sym], *linux[sym])


def tsv(rows):
    return "".join("\t".join(map(str, row))+"\n" for row in rows).encode("ascii")


INDEX_HASHES = {
    "Windows/LeanSDK": "d31c040d04488cf101d4f9aa2d98ef67d819d25fe6d090219c3e3431fd7fd463",
    "Windows/Packages": "6fd0b4ca113886150778e8a7fe95f6acaad0d10308ab60eae214c4568bbc0c15",
    "Windows/Mathlib": "00c3f8fd69ac83f4c6e23be8d85b64364463d34c492be32217d49320caf0142e",
    "Linux/LeanSDK": "89bac4fe7bb7e1631fdf3e179f8875a36bbe698dea29d2cf067f50c8b9c0f712",
    "Linux/Packages": "e44c6cc7734e2e1023a79d5f4678239185e5539e6a8416874b34c77939c99914",
    "Linux/Mathlib": "ced31111ef6a4bcbbcfce804dd93a516ab014044c0b52a64c6ea341a1cee5cfd"
}
LABEL_HASHES = {
    "Windows/LeanSDK": "2223bff2b0beb57755a0b952e195fe0432394985248a0ab10a4d2fcda64e7042",
    "Windows/Packages": "58cdb97ebd8c3934408bcbefb26a9194865be46de28c777c8b6825f071810876",
    "Windows/Mathlib": "a72f5c08b2dbd86eaf109b032d58caad4bc5ef2e38162c1ab13ebd7622383305",
    "Linux/LeanSDK": "3f7e886e4d874e14d7822e2f1f8adab06873bb16ca0ff948420b795e0b24c847",
    "Linux/Packages": "5aedfbe6df576c51ba65acacdabe8ab46332411cbb6175f3768740aa4bcbba8a",
    "Linux/Mathlib": "28f890570e834ee0e33d97d2521644959a9029907694cd37612169560459b428"
}


def check_exports(base, group):
    roots, indexes, symbols = [], [], []
    for target in TARGETS:
        path = base / target / (group+"-index")
        key = target+"/"+group
        tsv_name = path/"INDEX.tsv"
        require(digest(tsv_name.read_bytes()) == INDEX_HASHES[key], key, "wrong module table")
        with tsv_name.open(encoding="ascii", newline="") as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
        by_name = path/"SYMBOLS.tsv"
        require(digest(by_name.read_bytes()) == LABEL_HASHES[key], key, "wrong symbol table")
        roots.append(path)
        indexes.append(rows)
        symbols.append(labels(by_name))
    return roots, indexes, symbols


def read_export(root, meta, suffix):
    path = root / (meta["module"].replace(".", "/")+suffix)
    data = path.read_bytes()
    prefix = EXT[suffix]
    require(len(data) == int(meta[prefix+"_bytes"]) and digest(data) == meta[prefix+"_sha256"], path)
    return data


def reconstruct(base, tool, groups, module, output):
    count, modules = 0, 0
    with output.open("xb") as f:
        f.write(tsv([FIELDS]))
        for group in groups:
            roots, indexes, symbols = check_exports(base, group)
            for first, second in zip(*indexes, strict=True):
                name = first["module"]
                if module and name != module:
                    continue
                for k in ("module", "public_functions", "c_sha256", "lean_sha256"):
                    require(first[k] == second[k], name, k)
                variants = []
                for target, folder, info, by_name in zip(TARGETS, roots, (first, second), symbols, strict=True):
                    require(info["direct_sha256"] == info["object_sha256"], target, name)
                    binary = folder / (name.replace(".", "/")+".o")
                    data = {k: read_export(folder, info, k) for k in EXT}
                    p = subprocess.run([tool, "--table", binary], capture_output=True,
                                       stdin=subprocess.DEVNULL, timeout=300)
                    require(not p.returncode and not p.stderr, binary, p.returncode, p.stderr)
                    variants.append(collect_target(target, p.stdout, by_name[name],
                                                   data[".o"], data[".s"], data[".disasm.txt"]))
                rows = list(combine(name, data[".c"], *variants))
                require(len(rows) == int(first["public_functions"]), name, len(rows))
                f.write(tsv(rows))
                modules += 1
                count += len(rows)
                if modules % 500 == 0:
                    print(modules, count, flush=True)
    require(modules and count, "no modules matched")
    if not module and groups == GROUPS:
        require((modules, count) == (12120, 517741), modules, count)
    print("PASS -", modules, "modules,", count, "paired functions")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path, help="contains Windows/ and Linux/ exports")
    parser.add_argument("--tool", required=True, type=Path, help="host lean-span executable")
    parser.add_argument("--out", required=True, type=Path, help="new TSV file")
    parser.add_argument("--group", choices=GROUPS)
    parser.add_argument("--module", help="restrict to one exact module name")
    args = parser.parse_args()
    reconstruct(args.root.resolve(strict=True), args.tool.resolve(strict=True),
                (args.group,) if args.group else GROUPS, args.module, args.out)
