#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Small, generated COFF and ELF objects for the assembly function reader."""
from pathlib import Path
from struct import pack
import subprocess
import sys
import tempfile

CODE = bytes.fromhex("64482b142528000000c3")
NAME = "demo"
EXPECTED = [b"\tsub\trdx, qword ptr fs:[40]", b"\tret"]


def check(ok, key):
    if not ok:
        raise RuntimeError(key)


def coff(end=len(CODE), kind=3, first=0, second=0, third=1, start=0,
         xsize=4, extra=False, name=b"demo", other=False, offset=0, size=12):
    # Three sections and three IMAGE_REL_AMD64_ADDR32NB relocations.
    code = CODE
    pdata = pack("<III", start, end, 0)
    xdata = b"\1" + bytes(xsize - 1)
    refs = b"".join(pack("<IIH", i * 4, sym, kind)
                    for i, sym in enumerate([first, second, third]))

    def symbol(s, value, sec, tp, cls, aux=0):
        return pack("<8sIhHBB", s, value, sec, tp, cls, aux)

    symbols = (symbol(b".text", 0, 1, 0, 3) + symbol(b".xdata", 0, 3, 0, 3) +
               symbol(name, offset, 1, 0x20, 2, 1 if other else 0))
    if extra:
        symbols += symbol(name, offset, 1, 0x20, 2)
    data = code + pdata + xdata + refs
    header = pack("<HHIIIHH", 0x8664, 3, 0, 140 + len(data), len(symbols) // 18, 0, 4)

    def section(k, length, base, flags, rel=0, count=0):
        return pack("<8sIIIIIIHHI", k, 0, 0, length, base, rel, 0, count, 0, flags)

    return (header + section(b".text", len(code), 140, 0x60500020) +
            section(b".pdata", size, 140 + len(code), 0x40300040,
                    140 + len(data) - len(refs), 3) +
            section(b".xdata", xsize, 140 + len(code) + 12, 0x40300040) +
            data + symbols + pack("<I", 4))


def elf(size=len(CODE), section=1, offset=0, duplicate=False, kind=0x12, fixup=None):
    names = b"\0.text\0.symtab\0.strtab\0.rela.text\0demo\0"
    fn = pack("<IBBHQQ", names.index(b"demo"), kind, 0, section, offset, size)
    table = bytes(24) + fn * (2 if duplicate else 1)
    code = CODE + bytes(6)
    rel = b"" if fixup is None else pack("<QQq", fixup, (1 << 32) | 2, -4)
    contents = code + table + rel + names
    start = 64 + len(contents)
    pad = -start % 8
    head = pack("<16sHHIQQQIHHHHHH", b"\x7fELF\x02\x01\x01", 1, 62, 1, 0, 0, start + pad,
                0, 64, 0, 0, 64, 5, 3)

    def sh(k, typ, flags, pos, length, link, info, align, unit):
        return pack("<IIQQQQIIQQ", names.index(k), typ, flags, 0, pos, length,
                    link, info, align, unit)

    return (head + contents + bytes(pad + 64) +
            sh(b".text", 1, 6, 64, len(code), 0, 0, 16, 0) +
            sh(b".symtab", 2, 0, 80, len(table), 3, 1, 8, 24) +
            sh(b".strtab", 3, 0, 80 + len(table) + len(rel), len(names), 0, 0, 1, 0) +
            sh(b".rela.text", 4, 0, 80 + len(table), len(rel), 2, 1, 8, 24))


def exact(data, start):
    text = b"".join(f"{off:08x}".encode() + row + b"\n"
                    for off, row in zip([start, start + 9], EXPECTED))
    check(data == text, (start, data))


def exercise(tool, d):
    def run(*args, rc=0):
        p = subprocess.run([tool, *args], cwd=d, capture_output=True, timeout=60)
        check(p.returncode == rc, (args, p.returncode, p.stdout[:120], p.stderr[:120]))
        return p.stdout + p.stderr

    src = d / "test.o"
    check(b"Usage" in run("--help"), "help")
    for n, (body, address) in enumerate([(elf(), 64), (coff(), 140), (elf(fixup=10), 64)]):
        src.write_bytes(body)
        output = f"result {n}.inc"
        run(src.name, NAME, output)
        exact((d / output).read_bytes(), address)
        run(src.name, NAME, output, rc=1)
        exact((d / output).read_bytes(), address)
        listing = f"rebased {n}.inc"
        run(src.name, NAME, listing, "0000ABcD")
        exact((d / listing).read_bytes(), 0xabcd)
    cases = [
        elf(size=0), elf(size=17), elf(size=4), elf(offset=1 << 32),
        elf(size=1 << 32), elf(section=0), elf(section=3), elf(duplicate=True),
        elf(kind=0x11), elf(fixup=5), elf(fixup=9), elf()[:-1],
        coff(end=0), coff(end=11), coff(start=1), coff(kind=4), coff(first=1),
        coff(second=1), coff(third=0), coff(first=88), coff(xsize=3), coff(offset=2),
        coff(extra=True), coff(other=True), coff(name=b"demo2"), coff(size=8), coff()[:-1],
    ]
    for i, body in enumerate(cases):
        src.write_bytes(body)
        msg = run(src.name, NAME, "reject", rc=1)
        check(not (d / "reject").exists(), i)
        if i in (9, 10):
            check(b"relocation" in msg, msg)
    src.write_bytes(elf())
    run(src.name, "Demo", "reject", rc=1)
    run(src.name, NAME, "reject", "fffffff8", rc=1)
    for arg in ["0", "0x000000", "0000xyz0", "000000000", ""]:
        run(src.name, NAME, "reject", arg, rc=2)
    run(src.name, NAME, rc=2)
    run(src.name, "", "reject", rc=2)
    check(not (d / "reject").exists() and src.read_bytes() == elf(), "changed file")
    print("PASS - six slices, three occupied paths and", len(cases)+9, "other refusals")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        exercise(Path(sys.argv[1]).resolve(strict=True), Path(folder))
