#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Cross-format tests for lean-object --image and lean-assemble. Never run a sample."""
from pathlib import Path
from struct import pack
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / p) for p in ("tools", "linux", "windows")]
from elf_fixture import sample as elf
from image_fixture import reference, vector_sample
from object_fixture import sample as coff


def check(condition, message):
    if not condition:
        raise ValueError(message)


def run(*args, status=0):
    p = subprocess.run(args, capture_output=True, timeout=30, stdin=subprocess.DEVNULL)
    check(p.returncode == status, (args, p.returncode, p.stdout[:120], p.stderr[:120]))
    return p.stdout


def patch(data, offset, value):
    return data[:offset] + value + data[offset + len(value):]


def verify_vectors(reader, assembler, folder):
    raw, text = vector_sample()
    obj, src, dst = (folder / f"vector.{ext}" for ext in ("obj", "s", "out"))
    obj.write_bytes(raw)
    check(run(reader, "--image", obj, "-") == text, "vector spelling")
    src.write_bytes(text)
    run(assembler, "--check", src, obj)
    run(assembler, src, dst)
    check(dst.read_bytes() == raw, "vector bytes")
    dst.unlink()
    # Changing k6 to k5 changes only the low three bits of P2.
    src.write_bytes(text.replace(b"{k6}", b"{k5}"))
    run(assembler, src, dst)
    check(dst.read_bytes() == raw.replace(bytes.fromhex("620175c6effc"),
                                          bytes.fromhex("620175c5effc")), "mask edit")
    dst.unlink()
    invalid = [
        (b"{k6}", b"{k0}"), (b"{k6}", b"{k9}"), (b"{k6} ", b""),
        (b"{k6}", b"{k6} {k1}"), (b"{k3}, zmm31", b"{k3} {z}, zmm31"),
        (b"zmm31", b"zmm32"), (b"zmm17, zmm28", b"ymm17, zmm28"),
        (b"{evex} vpxord", b"vpxord"), (b"{load}", b"{store}"),
        (b"addr32 add\tr11, rax", b".long 0xc3014967"),  # identical bytes, wrong role
        (b"addr32 add\tr11, rax", b".asciz \"ABC\""),
        (b"addr32 add\tr11, rax", b".word 0x4967"),
        (b"addr32 add\tr11, rax", b".tfloat 0x00000000000000000000"),
        (b"{evex} vpsubq\tymm24 {k2}, ymm4, ymmword ptr [r12 + 4*r13 - 4096]",
         b".8byte 0x80ac44fb2add0162"),
    ]
    for old, new in invalid:
        check(old in text, old)
        src.write_bytes(text.replace(old, new, 1))
        run(assembler, src, dst, status=1)
        check(not dst.exists(), "invalid vector or unapproved constant accepted")
    print("COFF vectors: exact spellings, mask edit and", len(invalid), "rejections")


def verify_x87(reader, assembler, folder):
    # A COFF source file with two binary64 constants in front of a single
    # x87 function. The first eight bytes could otherwise decode as ADDs.
    code = b"\xdd\x05\xea\xff\xff\xff\xdd\xd8\xc3"
    payload = pack("<dd", 1.0, 0.125) + code
    header = pack("<HHIIIHH", 0x8664, 1, 0, 60 + len(payload), 5, 0, 5)
    section = pack("<8sIIIIIIHHI", b".text", 0, 0, len(payload), 60, 0, 0, 0, 0, 0x60500020)

    def symbol(name, pos, kind, typ=0):
        return pack("<8sIhHBB", name, pos, 1, typ, kind, 0)

    symbols = pack("<8sIhHBB18s", b".file", 0, -2, 0, 103, 1, b"decimal.S")
    symbols += symbol(b"initial", 0, 6) + symbol(b"bound", 8, 6) + symbol(b"calc", 16, 2, 0x20)
    raw = header + section + payload + symbols + pack("<I", 4)
    obj, src, dst = (folder / name for name in ("fp.o", "fp.s", "edit.o"))
    obj.write_bytes(raw)
    text = run(reader, "--image", obj, "-")
    check(b"\t.quad 0x3ff0000000000000\n" in text and
          b"\t.quad 0x3fc0000000000000\n" in text and
          b"\tfld\tqword ptr [rip - 22]\n" in text and b"\tfstp\tst(0)\n" in text, "pool")
    src.write_bytes(text)
    run(assembler, "--check", src, obj)
    src.write_bytes(text.replace(b"3fc0000000000000", b"3fd0000000000000"))
    run(assembler, src, dst)
    check(dst.read_bytes() == patch(raw, 68, pack("<d", 0.25)), "constant edit")
    for old, new in [(b".quad 0x3ff", b".quad 0xgff"), (b".quad 0x3ff", b".quad 0x3f"),
                     (b"rip - 22", b"rip - 21"), (b".quad 0x3fc0000000000000", b".nops 8"),
                     (b".quad 0x3ff0000000000000", b".nops 8"),
                     (b"\tfstp\tst(0)", b"\t.quad 0x0000000000000000")]:
        check(old in text, old)
        src.write_bytes(text.replace(old, new, 1))
        run(assembler, src, folder / "unexpected.o", status=1)
        check(not (folder / "unexpected.o").exists(), "invalid pool accepted")
    print("COFF binary64 constants, x87 code, exact edit and six rejections")


def verify(reader, assembler, folder, windows):
    raw = coff() if windows else elf()
    text = reference(raw, windows)
    start = 220 if windows else 64
    obj, src, dst = (folder / n for n in ("输入 例子.o", "恢复 文件.s", "写回 例子.o"))
    obj.write_bytes(raw)
    run(reader, "--image", obj, src)
    check(src.read_bytes() == text == run(reader, "--image", obj, "-"), "wrong instruction text")
    run(reader, "--image", obj, src, status=1)
    run(reader, "--image", obj, obj, status=1)
    check(src.read_bytes() == text and obj.read_bytes() == raw, "reader replaced an input")
    for n, data in enumerate([text, b"\xef\xbb\xbf" + text.replace(b"\n", b"\r\n"),
                              text.replace(b" worker\n", b" comment\n")]):
        src.write_bytes(data)
        check(b"MATCH:" in run(assembler, "--check", src, obj), "check")
        target = folder / f"{n}.o"
        run(assembler, src, target)
        run(assembler, src, target, status=1)
        check(target.read_bytes() == raw, "not identical")
    if windows:
        verify_x87(reader, assembler, folder)
        verify_vectors(reader, assembler, folder)
        # GNU as may emit records in a different order from the code.
        # Check the order of both the comments and the actual data bytes.
        reversed_rows = patch(raw, 247, raw[257:267] + raw[247:257])
        obj.write_bytes(reversed_rows)
        lines = run(reader, "--image", obj, "-")
        check(lines == reference(reversed_rows, True), "reordered COFF fixups")
        src.write_bytes(lines)
        run(assembler, "--check", src, obj)
        flagged = patch(raw, 18, b"\x04\0")
        obj.write_bytes(flagged)
        src.write_bytes(run(reader, "--image", obj, "-"))
        run(assembler, "--check", src, obj)
        changed = patch(raw, 4, b"\x11\x22\x33\x44")
        obj.write_bytes(changed)
        run(assembler, "--check", src, obj, status=1)
        src.write_bytes(run(reader, "--image", obj, "-"))
        run(assembler, "--check", src, obj)
        obj.write_bytes(raw)

    # UD2 is now supported. Test its actual round trip, with padding so
    # that the next branch retains both its offset and its target.
    obj.write_bytes(patch(raw, start, b"\x0f\x0b\x90"))
    decoded = run(reader, "--image", obj, "-")
    check(b"\tud2\n" in decoded and b"\t.nops 1\n" in decoded, "UD2 and padding")
    src.write_bytes(decoded)
    run(assembler, "--check", src, obj)
    obj.write_bytes(raw)

    # Only the conditional jump opcode should change. The input object is
    # absent at assembly time. No reference file can supply hidden bytes.
    src.write_bytes(text.replace(b"\tje\t", b"\tjne\t"))
    run(assembler, "--check", src, obj, status=1)
    obj.unlink()
    edited = folder / "同长修改.o"
    run(assembler, src, edited)
    check(edited.read_bytes() == patch(raw, start + 3, b"\x75"), "edit changed other bytes")
    check(run(reader, "--image", edited, "-") == src.read_bytes(), "edit not preserved")

    first = f"{start:08x}\t".encode()
    code = text[text.index(first):text.index(f"{start+27:08x}\t.endcode\n".encode())]
    through = code + f"{start+27:08x}\t.endcode\n".encode()
    fake = first + b".hex " + raw[start:start+27].hex().encode() + b"\n"
    bad = [text[:9], text[:-1], text + b"\n", text + b"x", text.replace(b"64 ", b"63 "),
           text.replace(b"00000000\t", b"00000001\t", 1), text.replace(b".hex ", b".hex z", 1),
           text[:17] + b"\0" + text[18:],
           text.replace(b".code 0000000", b".code 0000001"),
           text.replace(through, fake), text.replace(b"\tret\n", b"\t.hex c3\n"),
           text.replace(b"\tret\n", b"\txor eax, eax\n"),
           text.replace(b"\tret\n", b"\tcall worker\n"),
           text.replace(b"\tret\n", b"\t.nops 0\n"),
           text.replace(b"\t.endcode\n", b""), text.replace(b".end\n", b".endcode\n"),
           text.replace(b".end\n", b".endjunk\n"), text.replace(b".end\n", b".hex 00\n"),
           text.replace(b".hex ", b".hex 0", 1), text.replace(b"\tret\n", b"\tret\0\n"),
           text.replace(b"\t{disp32} jmp", b"\tjmp"),
           text.replace(b"COFF" if windows else b"ELF", b"ELF" if windows else b"COFF")]
    for data in bad:
        check(data != text, "unused mutation")
        src.write_bytes(data)
        run(assembler, src, dst, status=1)
        check(not dst.exists(), "invalid source produced output")

    broken = [raw[:1], raw[:20], raw[:start], raw[:-1], raw+b"x", patch(raw, 0, bytes(4)),
              patch(raw, start, b"\x62")]
    if windows:
        broken.extend([patch(raw, 16, b"\x01\0"), patch(raw, 18, b"\x05\0"),
                       patch(raw, 18, b"\x02\0"), patch(raw, 2, b"\xff\xff"), patch(raw, 8, b"\xff"*4),
                       patch(raw, 12, b"\xff"*4), patch(raw, 156, b"\xff"*4),
                       patch(raw, 160, pack("<I", 20)), patch(raw, 164, pack("<I", 220)),
                       patch(raw, 176, b"\x20\0\0\0"), patch(raw, 247, pack("<I", 25)),
                       patch(raw, 247, pack("<I", 18)), patch(raw, 247, pack("<I", 19)),
                       patch(raw, 251, b"\xff"*4), patch(raw, 255, b"\xff\xff")])
    else:
        broken.extend([patch(raw, 40, b"\xff"*8), patch(raw, 60, b"\xff"*2),
                       patch(raw, 62, b"\xff"*2), patch(raw, 248, pack("<Q", 25)),
                       patch(raw, 256, b"\xff"*4), patch(raw, 260, b"\xff"*4),
                       patch(raw, 400 + 64*3 + 24, pack("<Q", 48)),
                       patch(raw, 400 + 64*3 + 32, b"\xff"*8),
                       patch(raw, 400 + 64*4 + 44, pack("<I", 9)),
                       patch(raw, 400 + 64*8 + 56, pack("<Q", 0))])
    for data in broken:
        obj.write_bytes(data)
        run(reader, "--image", obj, dst, status=1)
        check(not dst.exists(), "malformed object produced source")
    print("COFF" if windows else "ELF", "image and one-byte edit OK,",
          len(bad), "invalid sources and", len(broken), "invalid objects rejected")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("image_check.py LEAN-OBJECT LEAN-ASSEMBLE")
    for is_coff in (True, False):
        with tempfile.TemporaryDirectory(prefix="image 文件 ") as temp:
            verify(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(temp), is_coff)
