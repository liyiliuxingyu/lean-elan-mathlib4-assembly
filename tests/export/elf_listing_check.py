#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the Intel listing against ELF section bytes, symbols, RELA and ordinary recovery."""
from pathlib import Path
import argparse
import struct
import subprocess
import sys
import tempfile

TYPES = {1: b"R_X86_64_64", 2: b"R_X86_64_PC32", 4: b"R_X86_64_PLT32",
         42: b"R_X86_64_REX_GOTPCRELX"}
TITLE = (b"LeanAsm  elf-x86-64   Intel   |   listing only\n"
         b"Offsets and bytes in hex. RELA addends are signed decimal, before RIP adjustment.\n"
         b"Use ordinary lean-object output for reassembly.\n\n")
CODE = b"Disassembly of section "
RELA = b"Relocations of section "
COLUMNS = b"offset    file      machine bytes                                       instruction"
FIELDS = b"offset    file      type                    symbol index, addend and target"


def require(ok, *detail):
    if not ok:
        raise ValueError(detail)


def tables(raw):
    """A second reader for the ELF subset used in these tests."""
    require(raw[:7] == b"\x7fELF\x02\x01\x01" and raw[16:20] == b"\x01\0>\0", "ELF64 ET_REL")
    start = struct.unpack_from("<Q", raw, 40)[0]
    size, count, strtab = struct.unpack_from("<HHH", raw, 58)
    require(size == 64 and start+size*count == len(raw) and 0 < strtab < count, "headers")
    sections = list(struct.iter_unpack("<IIQQQQIIQQ", raw[start:]))

    def data(i):
        at, n = sections[i][4:6]
        require(at+n <= len(raw), "section bounds", i)
        return raw[at:at+n]

    def string(buf, i):
        return buf[i:buf.index(0, i)]

    strings = data(strtab)
    names = [string(strings, row[0]) for row in sections]
    code = {}
    refs = {}
    for i, (_, kind, flags, _, at, n, link, target, _, stride) in enumerate(sections):
        if flags & 4 and n:
            require(kind == 1 and at+n <= len(raw), "text", i)
            code[i] = (at, n)
        if kind != 4 or not n:
            continue
        require(stride == 24 and target not in refs and sections[link][1] == 2, "RELA", i)
        sym = list(struct.iter_unpack("<IBBHQQ", data(link)))
        strings = data(sections[link][6])
        # The recovery writer names a local section by its first symbol at
        # offset zero when possible, otherwise by its .LsecN assembly label.
        first = {}
        for x in sym:
            if x[3] and x[0] and x[1] & 15 not in (3, 4):
                first.setdefault(x[3], x)
        fields = []
        src, length = sections[target][4:6]
        for off, tag, addend in struct.iter_unpack("<QQq", data(i)):
            typ, num = tag & 0xffffffff, tag >> 32
            require(typ in TYPES and off+(8 if typ == 1 else 4) <= length, "field", i, off)
            index, info, _, sec, _, _ = sym[num]
            if info == 3:
                f = first.get(sec)
                name = (string(strings, f[0]) if f and f[4] == 0 and f[1] < 16
                        else b".Lsec%d" % sec)
            else:
                name = string(strings, index)+{4: b"@PLT", 42: b"@GOTPCREL"}.get(typ, b"")
            fields.append(b"%08x  %08x  %-24s%d  %d  %s" %
                          (off, src+off, TYPES[typ], num, addend, name))
        refs[target] = fields
    return names, code, refs


def inspect_listing(raw, source, listing):
    names, sections, refs = tables(raw)
    require(listing.startswith(TITLE) and listing.endswith(b"\n"), "heading or terminator")
    rows = iter(listing[len(TITLE):].split(b"\n"))
    original = iter(source.split(b"\n"))
    instructions = relocations = off = 0
    at = end = None
    for row in rows:
        if row.startswith(CODE):
            require(at is None, "unfinished section")
            sec = int(row.split()[3])
            require(sec in sections and next(rows, None) == COLUMNS, "code heading", sec)
            at, end = sections.pop(sec)
            require(row == CODE+b"%d  %s   bytes %d" % (sec, names[sec], end), "code name", sec)
            off = 0
            continue
        if row.startswith(RELA):
            sec = int(row.split()[3])
            require(at is None and sec in refs and row == RELA+b"%d  %s" % (sec, names[sec])
                    and next(rows, None) == FIELDS, "RELA heading", sec)
            for target in refs.pop(sec):
                actual = next(rows, None)
                require(actual == target, "RELA", sec, actual, target)
                relocations += 1
            continue
        if at is not None and not row.startswith(b".Lbranch"):
            require(row[:20] == b"%08x  %08x  " % (off, at+off) and row[64:65] == b"\t",
                    "offsets", at, off, row[:68])
            text = row[20:64].rstrip(b" ")
            n = (len(text)+1)//3
            require(1 <= n <= 15 and off+n <= end and
                    raw[at+off:at+off+n].hex(" ").encode() == text, "machine bytes", at, off)
            row = row[64:]
            instructions += 1
            off += n
            if off == end:
                at = None
        require(next(original, None) == row, "instruction or directive", row[:125])
    require(not sections and not refs and at is None and next(original, None) is None, "coverage")
    return instructions, relocations


def exercise(reader, writer, folder, real=()):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "linux"))
    from elf_fixture import SOURCE, sample
    same_tool = reader == writer
    recover = ["--recover"] if same_tool else []
    calls = 0

    def run(exe, *args, status=0):
        nonlocal calls
        p = subprocess.run([exe, *args], capture_output=True,
                           stdin=subprocess.DEVNULL, timeout=600)
        calls += 1
        require(p.returncode == status and (status or not p.stderr), args, p.returncode, p.stderr[:150])
        return p.stdout

    def compare(obj, expected=None):
        raw = obj.read_bytes()
        code = folder / ("source %d.s" % calls)
        report = folder / ("report %d.txt" % calls)
        new = folder / ("rebuilt %d.o" % calls)
        run(reader, *recover, obj, code)
        run(reader, "--listing", obj, report)
        src, text = code.read_bytes(), report.read_bytes()
        if expected is not None:
            require(src == expected, "fixture changed")
        total = inspect_listing(raw, src, text)
        run(writer, code, new)
        require(new.read_bytes() == raw, "ELF reconstruction")
        run(writer, "--check", code, obj)
        run(reader, "--listing", obj, report, status=1)
        run(reader, "--listing", obj, obj, status=1)
        require(report.read_bytes() == text and obj.read_bytes() == raw, "overwrite")
        if not same_tool:
            require(run(reader, "--listing", obj, "-") == text, "stdout")
        return text, total

    require(b"--listing" in run(reader, "--help"), "missing option")
    obj = folder / "带 空格 & 数据.o"
    obj.write_bytes(sample())
    text, total = compare(obj, SOURCE)
    require(total == (7, 2) and b"item@GOTPCREL" in text and b"worker@PLT" in text, total)
    alterations = [(b"00000040", b"00000041"), (b"48 85 ff", b"48 85 00"),
                   (b"00000012  00000052", b"00000013  00000053"),
                   (b"  5  -4  worker@PLT", b"  6  -4  worker@PLT"),
                   (b"  4  -4  item@", b"  4  -1  item@"),
                   (b"R_X86_64_PLT32", b"R_X86_64_FOO32"), (b"\ttest\t", b"\tcmp\t")]
    for before, after in alterations:
        require(before in text, before)
        try:
            inspect_listing(sample(), SOURCE, text.replace(before, after, 1))
        except ValueError:
            pass
        else:
            raise AssertionError(("accepted an altered listing", before))
    # The data references need their own .rela section before .note.GNU-stack.
    src = SOURCE.replace(b".Lsec6:", b".Lsec7:").replace(b".size note,9", b".size note,12").replace(
        b'.asciz "Lean ELF"', b".quad item+31\n\t.long worker-12 - .")
    extra = folder / "data.s"
    extra.write_bytes(src)
    second = folder / "data.o"
    run(writer, extra, second)
    fields, counts = compare(second, src)
    require(counts == (7, 4) and b"R_X86_64_64 " in fields and b"R_X86_64_PC32 " in fields, counts)
    require(b"  31  item\n" in fields and b"  -12  worker\n" in fields, "data addends")
    listing = folder / "listing.txt"
    listing.write_bytes(text)
    bad = folder / "must-not-exist"
    run(writer, listing, bad, status=1)
    require(not bad.exists(), "listing accepted as input")
    for k in ("--list", "--listingX", "--Listing"):
        run(reader, k, obj, bad, status=1)
        require(not bad.exists(), "unexpected output")
    for raw in (b"", sample()[:150], b"x"+sample()[1:], sample()[:256]+b"\xff"+sample()[257:],
                sample()[:68]+b"\x01"+sample()[69:]):
        obj.write_bytes(raw)
        run(reader, "--listing", obj, bad, status=1)
        require(obj.read_bytes() == raw and not bad.exists(), "output on bad file")
    for path in real:
        _, pair = compare(path)
        print("ELF object", path.name, *pair)
    print("ELF listing:", calls, "commands, 4 relocation types, 7 altered listings rejected")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reader", type=Path)
    p.add_argument("writer", type=Path, nargs="?", help="omit for Windows lean-elf.exe")
    p.add_argument("--object", type=Path, action="append", default=[])
    p.add_argument("--scratch", type=Path)
    a = p.parse_args()
    with tempfile.TemporaryDirectory(dir=a.scratch) as tmp:
        exercise(a.reader.resolve(strict=True), (a.writer or a.reader).resolve(strict=True),
                 Path(tmp), [v.resolve(strict=True) for v in a.object])


if __name__ == "__main__":
    main()
