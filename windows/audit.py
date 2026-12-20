#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the PE files we ship against the project's Windows 7 x64 import list.

This is a build-time check, not a substitute for testing on Windows 7.
Reads the import tables itself so failures do not depend on localized tools.
"""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
from struct import unpack_from

# Case matters for functions, not DLL names. Review any additions against the
# minimum supported client and the individual flags in Microsoft's API docs.
def reviewed_apis():
    allowed = {}
    systems = {"Windows 2000 Professional", "Windows XP", "Windows 2000 Professional, Windows XP",
               "Windows Vista", "Windows 7"}
    with Path(__file__).with_name("win7-apis.tsv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if row["minimum_client"] not in systems or not row["source"].startswith(
                    "https://learn.microsoft.com/en-us/windows/"):
                raise ValueError(f"unsupported or unreviewed import {row['symbol']}")
            names = allowed.setdefault(row["dll"], {})
            if row["symbol"] in names:
                raise ValueError("duplicate import in manifest")
            names[row["symbol"]] = row
    return allowed


ALLOWED = reviewed_apis()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inspect(data):
    def u16(off):
        return unpack_from("<H", data, off)[0]

    def u32(off):
        return unpack_from("<I", data, off)[0]

    require(data[:2] == b"MZ", "MZ signature missing")
    pe = u32(0x3c)
    require(data[pe:pe+4] == b"PE\0\0" and u16(pe+4) == 0x8664, "expected AMD64 PE")
    opt = pe + 24
    require(u16(opt) == 0x20b and u16(pe+20) >= 240, "expected PE32+")
    osver = (u16(opt+40), u16(opt+42))
    subver = (u16(opt+48), u16(opt+50))
    subsystem = u16(opt+68)
    require(subsystem in (2, 3), "unsupported subsystem")
    require(osver == subver == (6, 1), f"target must be 6.1, got {osver} / {subver}")
    require(u16(opt+70) & 0x140 == 0x140, "NX or dynamic base flag missing")
    require(u32(opt+108) == 16, "unexpected data directory count")

    def directory(index):
        return unpack_from("<II", data, opt + 112 + index * 8)

    for i in (11, 13, 14):
        require(directory(i) == (0, 0), "unexpected bound imports, delay imports or CLR")
    sections = []
    for n in range(u16(pe+6)):
        at = opt + u16(pe+20) + 40*n
        va, size, raw = unpack_from("<III", data, at+12)
        require(raw + size <= len(data), "section is out of bounds")
        sections.append((va, va+size, raw))

    def offset(rva, size=1):
        for lo, hi, raw in sections:
            if lo <= rva and rva + size <= hi:
                return raw + rva - lo
        raise ValueError(f"RVA 0x{rva:x} is outside file-backed sections")

    def name(rva):
        start = offset(rva)
        end = data.index(b"\0", start, start+256)
        offset(rva, end-start+1)
        return data[start:end].decode("ascii")

    imports = {}
    start, size = directory(1)
    require(start and size >= 40, "empty import table")
    for rva in range(start, start + size - 19, 20):
        ilt, timestamp, chain, dllname, iat = unpack_from("<5I", data, offset(rva, 20))
        if not any((ilt, timestamp, chain, dllname, iat)):
            break
        dll = name(dllname).lower()
        require(dll in ALLOWED, f"unreviewed Windows dependency: {dll}")
        symbols = imports.setdefault(dll, set())
        pos = ilt or iat
        while True:
            slot = unpack_from("<Q", data, offset(pos, 8))[0]
            if slot == 0:
                break
            require(slot < 1 << 32, f"ordinal/invalid import from {dll}")
            symbol = name(slot+2)
            require(symbol in ALLOWED[dll], f"unreviewed Windows import: {dll}!{symbol}")
            symbols.add(symbol)
            pos += 8
        require(symbols, f"no names for {dll}")
    else:
        raise ValueError("unterminated import descriptor list")
    require("ExitProcess" in imports.get("kernel32.dll", set()), "ExitProcess not found")
    return ("GUI" if subsystem == 2 else "console"), imports


def audit(folder):
    files = sorted(p for p in folder.rglob("*") if p.suffix.lower() in (".exe", ".dll"))
    require(files, "no programs found")
    lines = ["Windows 7 x64 compatibility | static PE audit",
             "Scope: all EXE/DLL files in this folder. No Windows 7 execution claimed.",
             "Required: AMD64 PE32+, OS 6.1, subsystem 6.1, NX + dynamic base flags,",
             "reviewed imports only, no bound or delay-loaded imports, no CLR.",
             "", "result\tsubsystem\timports\tsha256\tfile"]
    all_imports = {}
    for path in files:
        data = path.read_bytes()
        try:
            kind, imports = inspect(data)
        except Exception as ex:
            raise ValueError(f"{path}: {ex}") from ex
        for dll, names in imports.items():
            all_imports.setdefault(dll, set()).update(names)
        count = sum(len(v) for v in imports.values())
        lines.append(f"PASS\t{kind}\t{count}\t{sha256(data).hexdigest()}\t{path.relative_to(folder).as_posix()}")
    lines += ["", f"PASS: {len(files)} binaries, {len(all_imports)} system DLLs, "
                    f"{sum(map(len, all_imports.values()))} unique imports."]
    for dll, names in sorted(all_imports.items()):
        lines += ["", "[" + dll + "]", "function\tminimum documented client\tMicrosoft Learn"]
        for name in sorted(names):
            row = ALLOWED[dll][name]
            lines.append(f"{name}\t{row['minimum_client']}\t{row['source']}")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--report", type=Path)
    options = parser.parse_args()
    report = audit(options.folder.resolve())
    if options.report:
        options.report.write_bytes(report.replace("\n", "\r\n").encode("utf-8"))
    print(report, end="")
