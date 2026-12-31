#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Examples and refusal tests for the relocation record reader and writer."""
import argparse
from pathlib import Path
from struct import pack
import subprocess
import tempfile

from verify import require, verify

CODE = b"\xe8\0\0\0\0\xe8\0\0\0\0\xc3"


def coff(code=((6, 2, 4), (1, 3, 4)), data=None, overflow=0, aux=1):
    # The first symbol is a section symbol with an auxiliary record.
    def symbol(name, sect, kind, extra=0):
        return pack("<8sIhHBB", name, 0, sect, 0, kind, extra)

    syms = (symbol(b".text", 1, 3, aux) + bytes(18) +
            symbol(b"alpha", 0, 2) + symbol(b"beta", 0, 2))
    if data is None:
        data = [(16, 3, 3), (0, 0, 1), (8, 2, 4), (12, 3, 11)]
    if overflow:
        data = [(overflow+1, 0, 0)] + [(i*8, 2, 1) for i in range(overflow)]
    start = 100 + len(CODE)
    raw = bytes(8*overflow if overflow else 24)
    pos = start + len(raw)
    relocations = b"".join(pack("<IIH", *r) for r in [*code, *data])
    header = pack("<HHIIIHH", 0x8664, 2, 0, pos+len(relocations), 4, 0, 4)

    def section(name, size, address, offset, number, flags):
        return pack("<8sIIIIIIHHI", name, 0, 0, size, address, offset, 0, number, 0, flags)

    return (header + section(b".text", len(CODE), 100, pos, len(code), 0x60500020) +
            section(b".rdata", len(raw), start, pos+len(code)*10, 65535 if overflow else len(data),
                    0x40300040 | (0x01000000 if overflow else 0)) +
            CODE + raw + relocations + syms + pack("<I", 4))


def elf(code=None, data=None):
    names = b"\0.text\0.rodata\0.symtab\0.strtab\0.rela.text\0.rela.rodata\0alpha\0beta\0"
    sym = (bytes(24) + pack("<IBBHQQ", 0, 3, 0, 1, 0, 0) +
           b"".join(pack("<IBBHQQ", names.index(k), 0x10, 0, 0, 0, 0)
                    for k in [b"alpha", b"beta"]))
    if code is None:
        code = [(6, 3, 4, -4), (1, 2, 4, -4)]
    if data is None:
        data = [(12, 1, 2, -7), (0, 2, 1, -2**63), (16, 3, 1, 2**63-1)]

    def records(rows):
        return b"".join(pack("<QQq", pos, (index << 32) | kind, value)
                        for pos, index, kind, value in rows)

    payload = bytearray(64)
    headers = [bytes(64)]

    def section(k, ty, flags, blob, link=0, info=0, align=8, unit=0):
        payload.extend(bytes(-len(payload) % align))
        headers.append(pack("<IIQQQQIIQQ", names.index(k), ty, flags, 0, len(payload),
                            len(blob), link, info, align, unit))
        payload.extend(blob)

    section(b".text", 1, 6, CODE)
    section(b".rodata", 1, 2, bytes(24))
    section(b".symtab", 2, 0, sym, 4, 2, 8, 24)
    section(b".strtab", 3, 0, names, align=1)
    section(b".rela.text", 4, 0, records(code), 3, 1, 8, 24)
    section(b".rela.rodata", 4, 0, records(data), 3, 2, 8, 24)
    payload[:64] = pack("<16sHHIQQQIHHHHHH", b"\x7fELF\x02\x01\x01", 1, 62, 1, 0, 0,
                        len(payload), 0, 64, 0, 0, 64, len(headers), 4)
    return bytes(payload) + b"".join(headers)


def exercise(tool, root):
    counts = {"accepted": 0, "bad_object": 0, "bad_text": 0, "occupied": 0, "other": 0}

    def run(*args, rc=0):
        result = subprocess.run([tool, *args], cwd=root, capture_output=True,
                                stdin=subprocess.DEVNULL, timeout=120)
        require(result.returncode == rc, (args, result.returncode, result.stderr[-350:]))
        return result

    def refuse(data, key):
        src = root / "bad input"
        src.write_bytes(data)
        mode = "build" if key == "bad_text" else "dump"
        run(mode, src.name, "reject", rc=1)
        require(not (root / "reject").exists() and src.read_bytes() == data, key)
        counts[key] += 1

    def good(i, obj):
        p = root / f"input {i}.o"
        text = root / f"output {i}.s"
        recovered = root / f"again {i}.o"
        p.write_bytes(obj)
        run("dump", p.name, text.name)
        listing = text.read_bytes()
        stats = verify(obj, listing)
        run("build", text.name, recovered.name)
        require(recovered.read_bytes() == obj, i)
        run("check", p.name, text.name)
        for cmd, src, dst in [("dump", p, text), ("build", text, recovered)]:
            run(cmd, src.name, dst.name, rc=1)
            counts["occupied"] += 1
        require(p.read_bytes() == recovered.read_bytes() == obj and listing == text.read_bytes(), i)
        counts["accepted"] += 1
        return listing, stats

    run("--help")
    first, c = good(0, coff())
    second, e = good(1, elf())
    require(c["code"] == e["code"] == 2 and c["data"] == 4 and e["data"] == 3, "tables")
    require(c["non_increasing"] == e["non_increasing"] == 2, "original order")
    _, overflow = good(2, coff(overflow=65536))
    require(overflow["overflow"] == 1 and overflow["data"] == 65536, "large COFF")
    for i, o in enumerate([
        coff(code=(), data=[]), elf(code=[], data=[]), coff(data=[(20, 3, 2)]),
        elf(data=[(20, 3, 10, 77)]), elf(code=[(1, 2, 2, -4)], data=[]),
    ], 3):
        good(i, o)
    for obj in [
        coff()[:-1], coff(aux=4), coff(code=[(1, 1, 4)]), coff(code=[(1, 4, 4)]),
        coff(code=[(1, 2, 9)]), coff(code=[(4, 2, 4)]), coff(data=[(0, 1, 1)]),
        coff(data=[(17, 2, 1)]), coff(data=[(21, 2, 3)]), coff(data=[(0, 3, 9)]),
        coff(data=[(0, 2, 1), (7, 3, 3)]), coff(data=[(0, 3, 1), (0, 2, 1)]),
        coff(data=[(16, 500, 3)]), coff(overflow=9),
        elf()[:-1], elf(code=[(6, 2, 1, 0)]), elf(code=[(3, 2, 2, -4)]),
        elf(data=[(0, 0, 1, 0)]), elf(data=[(0, 4, 1, 0)]),
        elf(data=[(1 << 32, 3, 2, 0)]), elf(data=[(17, 1, 1, 0)]),
        elf(data=[(21, 2, 10, 0)]), elf(data=[(0, 2, 254, 1)]),
        elf(data=[(7, 2, 1, 0), (0, 2, 1, 0)]), b"", b"\x7fELF", b"MZ" + bytes(70)
    ]:
        refuse(obj, "bad_object")
    for source, obj in [(first, coff()), (second, elf())]:
        rows = [r for r in source.splitlines(True) if b"\t.reloc " in r]
        record = rows[0]
        addr = int(record[:8], 16)
        size = 10 if source.startswith(b".reloc64 COFF") else 24
        hidden = record[:8] + b"\t.hex " + obj[addr:addr+size].hex().encode() + b"\n"
        for replacement in [
            b"", record + record, hidden, record.replace(b".reloc", b".count"),
            record.replace(b".reloc", b".broken"), record[:-1], record[:23] + b"\n",
            record.replace(b".reloc ", b".reloc  "), record.replace(b"00000001 ", b"00000002 ", 1),
            record.replace(b"00000006 ", b"zzzzzzzz ", 1), record[:-2] + b"X\n",
            record.replace(b"32\t#", b"30\t#"), record.split(b"\t#")[0]+b"\n"
        ]:
            require(replacement != record, replacement)
            refuse(source.replace(record, replacement, 1), "bad_text")
        for data in [source[:-1], source+b"\n", source.replace(b".reloc64", b".image64"),
                     source.replace(b"# fixup", b"# dummy", 1), source.replace(b"\n", b"\r\n")]:
            refuse(data, "bad_text")
    run("check", "input 0.o", "output 1.s", rc=1)
    run("check", "input 1.o", "missing", rc=1)
    run("dump", "missing", "reject", rc=1)
    for args in [[], ["help"], ["dump", "x"], ["unknown", "x", "y"], ["build", "x", "y", "z"]]:
        run(*args, rc=2)
    counts["other"] += 8
    require(not (root / "reject").exists(), "partial output")
    print("PASS", counts)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tool", type=Path)
    a = p.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        exercise(a.tool.resolve(strict=True), Path(folder))
