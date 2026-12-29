#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test x86-64 recovery and COFF relocation count overflow without executing input code."""
import argparse
import hashlib
from pathlib import Path
from struct import pack
import subprocess
import tempfile


def require(ok, info):
    if not ok:
        raise ValueError(info)


def call(*args, rc=0, data=b""):
    p = subprocess.run(args, input=data, capture_output=True, timeout=300)
    require(p.returncode == rc, (args, p.returncode, p.stdout[:175], p.stderr[:225]))
    return p.stdout


def instructions():
    yield "c9", "leave"
    for size, pre in (("b", ""), ("w", "66"), ("d", ""), ("q", "48")):
        for base, opcode in (("stos", 0xaa), ("lods", 0xac), ("scas", 0xae), ("cmps", 0xa6)):
            op = f"{opcode + int(size != 'b'):02x}"
            yield pre + op, base + size
            if base in ("cmps", "scas"):
                for repeat, code in (("repe", "f3"), ("repne", "f2")):
                    prefix = pre + code if size == "w" else code + pre
                    yield prefix + op, repeat + "\t\t" + base + size
    yield "8f00", "pop\tqword ptr [rax]"
    yield "8f0424", "pop\tqword ptr [rsp]"
    yield "418f4510", "pop\tqword ptr [r13 + 16]"
    yield "8f0510000000", "pop\tqword ptr [rip + 16]"
    yield "8fc878c2cd1b", "vprotd\txmm1, xmm13, 27"
    yield "81c312000000", "{noimm8s} add\tebx, 18"
    yield "81f90a000000", "{noimm8s} cmp\tecx, 10"
    yield "81e17e000000", "{noimm8s} and\tecx, 126"
    yield "4181c312000000", "{noimm8s} add\tr11d, 18"
    yield "4181fa7e000000", "{noimm8s} cmp\tr10d, 126"
    yield "6681c30100", "{noimm8s} add\tbx, 1"
    yield "664181c30100", "{noimm8s} add\tr11w, 1"
    yield "4881eb01000000", "{noimm8s} sub\trbx, 1"
    yield "4981eb01000000", "{noimm8s} sub\tr11, 1"
    yield "c3", "ret"


def image(code):
    end = 60 + len(code)
    return (pack("<HHIIIHH", 0x8664, 1, 0, end, 1, 0, 0)
            + pack("<8sIIIIIIHHI", b".text", 0, 0, len(code), 60, 0, 0, 0, 0, 0x60500020)
            + code + pack("<8sIhHBBI", b"probe", 0, 1, 0x20, 2, 0, 4))


def edits(data, pos, value):
    return data[:pos] + value + data[pos + len(value):]


def sample(count, copies):
    # count excludes the marker. Each fixup owns a separate eight-byte
    # field and references symbol 0 or 2. Symbol 1 is auxiliary.
    head = 20 + 40 * (1 + copies)
    parts = [pack("<8sIIIIIIHHI", b".text", 0, 0, 1, head, 0, 0, 0, 0, 0x60500020)]
    rel = pack("<IIH", count+1, 0, 0) + b"".join(pack("<IIH", 8*i, 2*(i % 2), 1)
                                                 for i in range(count))
    block = bytes(count*8) + rel
    start = head+1
    for i in range(copies):
        parts.append(pack("<8sIIIIIIHHI", b".data", 0, 0, count*8, start,
                          start+count*8, 0, 0xffff, 0, 0xc1500040))
        start += len(block)
    syms = (pack("<8sIhHBB", b".text", 0, 1, 0, 3, 1)
            + pack("<IHHIIH", 1, 0, 0, 0, 0, 0)
            + pack("<8sIhHBBI", b"datum", 0, 2, 0, 2, 0, 4))
    return (pack("<HHIIIHH", 0x8664, 1+copies, 0, start, 3, 0, 4)
            + b"".join(parts) + b"\xc3" + block*copies + syms)


def test(reader, assembler, temp, gas, expect):
    obj, src = temp / "probe.o", temp / "probe.s"
    def recover(raw):
        obj.write_bytes(raw)
        text = call(reader, "--image", obj, "-")
        src.write_bytes(text)
        require(b"MATCH:" in call(assembler, "--check", src, obj), "check failed")
        return text

    def reject_raw(bad):
        obj.write_bytes(bad)
        dest = temp / "unexpected.s"
        call(reader, "--image", obj, dest, rc=1)
        require(not dest.exists(), "bad input left a file")

    rows = list(instructions())
    code = b"".join(bytes.fromhex(h) for h, _ in rows)
    if gas:
        inp = ".intel_syntax noprefix\n.text\n" + "\n".join(k for _, k in rows) + "\n"
        gas_obj = temp / "gas.o"
        call(gas, "--64", "-o", gas_obj, "-", data=inp.encode("ascii"))
        require(gas_obj.read_bytes().count(code) == 1, "unexpected GAS bytes")
    text = recover(image(code))
    pos = 60
    for op, k in rows:
        require(f"{pos:08x}\t{k}\n".encode() in text, (pos, k))
        pos += len(op)//2
    cases = [
        (b"leave", b"{noimm8s} .nops 1"), (b"leave", b"{noimm8s} leave"),
        (b"leave", b".byte 0xc9"), (b"leave", b".byte 0xe9"),
        (b"pop\tqword ptr [rax]", b"pop\tdword ptr [rax]"),
        (b"{noimm8s} cmp\tecx, 10", b"{noimm8s} cmp\tcl, 10"),
        (b"{noimm8s} cmp\tecx, 10", b"{noimm8s} mov\tecx, 10"),
        (b"scasb", b"scasb\tal"), (b"lodsw", b"repne\t\tlodsw"),
    ]
    for old, new in cases:
        require(old in text, old)
        src.write_bytes(text.replace(old, new, 1))
        dest = temp / "unexpected.o"
        call(assembler, src, dest, rc=1)
        require(not dest.exists(), new)
    first = b"{noimm8s} add\tebx, 18"
    src.write_bytes(text.replace(first, first[:-2] + b"19"))
    dest = temp / "edited.o"
    call(assembler, src, dest)
    require(dest.read_bytes() == image(code.replace(bytes.fromhex("81c312000000"),
                                                   bytes.fromhex("81c313000000"), 1)), "edit")
    if expect:
        expected = hashlib.sha256(image(code)).hexdigest()
        created = temp / "verified object.o"
        # The changed instruction is valid. A digest mismatch must block publication.
        call(assembler, "--expect", expected, src, created, rc=1)
        require(not created.exists(), "unexpected output from a changed source")
        src.write_bytes(text)
        invalid = (
            "", expected[:-1], expected + "0", expected.upper(), "z" + expected[1:],
            chr(ord(expected[0]) + 256) + expected[1:], "0"*64, expected[:-1] + " ",
        )
        for value in invalid:
            call(assembler, "--expect", value, src, created, rc=1)
            require(not created.exists(), "bad digest left a file")
        call(assembler, "--expect", expected, src, created)
        require(created.read_bytes() == image(code), "incorrect digest-checked output")
        created.write_bytes(b"keep")
        call(assembler, "--expect", expected, src, created, rc=1)
        require(created.read_bytes() == b"keep", "overwrote an existing output")
        print(f"PASS - SHA-256 before creation, changed source, {len(invalid)} invalid or "
              "mismatched digests and existing output")
    truncated = ("8f", "8f05", "8f20", "8fc0", "8fc8", "668f00", "f28f00", "0f85", "e9")
    for op in truncated:
        reject_raw(image(bytes.fromhex(op)))

    recover(sample(65535, 1))
    recover(sample(65536, 2))
    raw = sample(65536, 1)
    recover(raw)
    # The second section header begins at 60. Its relocation area starts
    # after the section table, ret instruction and 65536 pointer fields.
    marker = 101+8*65536
    first = marker+10
    u32 = lambda x: pack("<I", x)
    u16 = lambda x: pack("<H", x)
    bad = [
        (60+32, u16(0xfffe)), (60+36, u32(0xe1500020)), (60+36, u32(0xc1500080)),
        (60+24, u32(len(raw)-9)), (60+24, u32(100)), (60+24, u32(0xffffffff)),
        (60+20, u32(0)), (60+20, u32(100)), (60+16, u32(8*65536-1)),
        (marker, u32(65535)), (marker, u32(0)), (marker, u32(0xffffffff)),
        (marker, u32(65538)), (marker+4, u32(1)), (marker+8, u16(1)),
        (first+4, u32(3)), (first+4, u32(1)), (first+8, u16(4)),
        (first+10, u32(7)), (first+20, u32(0)), (first, u32(0xffffffff)),
        (first+65535*10, u32(65536*8)), (first+65535*10+8, u16(0)),
        (first+65536*10+17, b"\xff"), (first+65536*10+53, b"\x01"),
    ]
    for pos, val in bad:
        reject_raw(edits(raw, pos, val))
    print(f"PASS - {len(rows)} instructions, immediate edit, 3 overflow fixtures, "
          f"{len(bad)} malformed tables, {len(truncated)} bad opcodes, {len(cases)} bad sources")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reader", type=Path)
    parser.add_argument("assembler", type=Path)
    parser.add_argument("--gas", help="optional GNU as with support for {noimm8s}")
    parser.add_argument("--expect", action="store_true", help="test Windows --expect")
    parser.add_argument("--scratch", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="native image ", dir=args.scratch) as tmp:
        test(args.reader.resolve(strict=True), args.assembler.resolve(strict=True),
             Path(tmp), args.gas, args.expect)
