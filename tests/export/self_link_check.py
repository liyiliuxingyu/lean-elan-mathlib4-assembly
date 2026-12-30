#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise PE layout, COFF fixups, object order and failure paths. Test inputs never run."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import iter_unpack, pack, unpack_from
import subprocess
import tempfile


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def call(*args, ok=0):
    p = subprocess.run(args, input=b"", timeout=300, capture_output=True)
    require(p.returncode == ok, (args[:6], p.returncode, p.stdout[:150], p.stderr[:250]))
    return p.stdout, p.stderr


def change(raw, offset, data):
    require(0 <= offset <= len(raw)-len(data), offset)
    return raw[:offset] + data + raw[offset+len(data):]


def u32(b, i):
    return unpack_from("<I", b, i)[0]


def dword(n):
    return pack("<I", n)


def word(n):
    return pack("<H", n)


def object_file():
    # Two relocations in reverse offset order. They refer to one external
    # name stored in the COFF string table. The entry has a short name.
    symbol = b"ExitProcess\0"
    text = b"\xe8\0\0\0\0\xe9\0\0\0\0" + b"\x90"*6
    relocations = pack("<IIHIIH", 6, 1, 4, 1, 1, 4)
    syms = pack("<8sIhHBB", b"entry", 0, 1, 0, 2, 0) + pack("<IIIhHBB", 0, 4, 0, 0, 0, 2, 0)
    return (pack("<HHIIIHH", 0x8664, 1, 0, 96, 2, 0, 4)
            + pack("<8sIIIIIIHHI", b".text", 0, 0, 16, 60, 76, 0, 2, 0, 0x60500020)
            + text + relocations + syms + dword(4+len(symbol)) + symbol)


def verify_pe(body):
    require(body[128:132] == b"PE\0\0" and u32(body, 168) == 4096, "PE entry")
    require(body[1024:1034] == b"\xe8\x0b\0\0\0\xe9\x06\0\0\0", "two REL32 references")
    require(body[1040:1042] == b"\xff\x25" and b"ExitProcess\0" in body, "import stub")
    total = sum(v[0] for v in iter_unpack("<H", change(body, 216, dword(0))))
    while total >> 16:
        total = (total & 65535) + (total >> 16)
    require(total + len(body) == u32(body, 216), "PE checksum")


def profiles(tool, temp, obj, legacy, ld):
    """One object, two header profiles. Keep the required output hash profile-specific."""
    exe = temp / "modern.exe"
    call(tool, "--win62", "--entry", "entry", exe, obj)
    modern = exe.read_bytes()
    verify_pe(modern)
    for image, minor, flags, reserve, commit in [
            (legacy, 1, 0x140, 33554432, 4194304), (modern, 2, 0x160, 2097152, 4096)]:
        require(unpack_from("<6H", image, 192) == (6, minor, 0, 0, 6, minor), "OS or subsystem")
        require(unpack_from("<HHQQ", image, 220) == (3, flags, reserve, commit), "stack or flags")
    # The version pair, checksum, flags and stack are the only permitted differences.
    stripped = modern
    for pos, size in [(194, 2), (202, 2), (216, 4), (222, 18)]:
        stripped = change(stripped, pos, legacy[pos:pos+size])
    require(stripped == legacy, "profile touched code, imports or another header")
    if ld:
        other = temp / "gnu-modern.exe"
        call(ld, "-m", "i386pep", "--subsystem", "console:6.2", "--major-os-version", "6",
             "--minor-os-version", "2", "--no-insert-timestamp", "--dynamicbase",
             "--nxcompat", "--high-entropy-va", "-s", "-e", "entry", "-o", other, obj, "-lkernel32")
        require(other.read_bytes() == modern, "GNU ld 6.2 mismatch")

    new_hash = sha256(modern).hexdigest()
    old_hash = sha256(legacy).hexdigest()
    verified = temp / "modern verified.exe"
    call(tool, "--win62", "--expect", new_hash, "entry", verified, obj)
    require(verified.read_bytes() == modern, "expected modern image")
    rejected = temp / "no profile.exe"
    for args in [("--win62", "--expect", old_hash), ("--expect", new_hash),
                 ("--win62", "--win62", "--entry"), ("--win63", "--entry"),
                 ("--win62", "--wrong"), ("--entry", "--win62")]:
        call(tool, *args, "entry", rejected, obj, ok=1)
        require(not rejected.exists(), args)
    call(tool, "--win62", ok=1)
    call(tool, "--win62", "--entry", "entry", rejected, ok=1)
    require(not rejected.exists(), "missing object")
    print("PASS - PE profiles 6.1 and 6.2, wrong profile digests and malformed options")


def test(tool, temp, reference, ld):
    raw = object_file()
    obj = temp / "test input.o"
    obj.write_bytes(raw)
    pe = temp / "linked image.exe"
    require(b"Usage" in call(tool, "--help")[0], "help")
    call(tool, "--entry", "entry", pe, obj)
    original = pe.read_bytes()
    verify_pe(original)
    profiles(tool, temp, obj, original, ld)
    h = sha256(original).hexdigest()
    if ld:
        other = temp / "gnu.exe"
        call(ld, "-m", "i386pep", "--subsystem", "console:6.1", "--major-os-version", "6",
             "--minor-os-version", "1", "--stack", "33554432,4194304", "--no-insert-timestamp",
             "--dynamicbase", "--nxcompat", "--disable-high-entropy-va", "-s", "-e", "entry",
             "-o", other, obj, "-lkernel32")
        require(other.read_bytes() == original, "GNU ld mismatch")

    verified = temp / "verified.exe"
    call(tool, "--expect", h, "entry", verified, obj)
    require(verified.read_bytes() == original, "verified output")
    verified.write_bytes(b"existing")
    call(tool, "--expect", h, "entry", verified, obj, ok=1)
    require(verified.read_bytes() == b"existing", "overwrote an existing file")
    call(tool, "--entry", "entry", obj, obj, ok=1)
    require(obj.read_bytes() == raw, "overwrote the input")

    dest = temp / "unexpected.exe"

    def reject(entry, *units, option=("--entry",)):
        _, msg = call(tool, *option, entry, dest, *units, ok=1)
        require(msg and not dest.exists(), (entry, units, "unexpected output"))

    for incorrect in ("", "0"*64, h[1:], h+"a", h.upper(), chr(ord(h[0])+256)+h[1:]):
        reject("entry", obj, option=("--expect", incorrect))
    for entry in ("", "other", "ExitProcess", "e"*64, "\u0165ntry"):
        reject(entry, obj)
    reject("entry", obj, obj)
    reject("entry", "--group", "grp", obj, "--end")
    reject("entry", "--group", "grp", obj)
    reject("entry", "--end", obj)
    reject("entry", "--group", "x", "--end", obj)
    reject("entry", "--group", "x", "--group", "y", obj, "--end", "--end")
    reject("entry", "--group", "bad!", obj, "--end")
    reject("entry", "--group", "a"*16, obj, "--end")
    reject("entry", "--group", "", obj, "--end")
    reject("entry", obj, "--group", "g", obj, "--end", "--group", "g", obj, "--end")
    grouped = temp / "group.exe"
    call(tool, "--entry", "grp_entry", grouped, "--group", "grp", obj, "--end")
    require(grouped.read_bytes() == original, "grouped API lookup")
    reject("entry", temp / "absent.o")
    reject("entry", *([obj]*65))
    edited = temp / "edited.o"
    edited.write_bytes(change(raw, 70, b"\xcc"))
    reject("entry", edited, option=("--expect", h))
    edited_pe = temp / "edited.exe"
    call(tool, "--entry", "entry", edited_pe, edited)
    changed = edited_pe.read_bytes()
    require(changed[1034] == 0xcc and original[1034] == 0x90, "edited code missing")
    require(change(change(changed, 1034, b"\x90"), 216, original[216:220]) == original, "extra edit")
    verify_pe(changed)

    bad = [
        (0, word(0x14c)), (2, word(0)), (2, word(17)), (8, dword(58)),
        (8, dword(0xffffffff)), (12, dword(0)), (12, dword(16385)), (16, word(1)),
        (18, word(0x44)), (20, b".junk"), (20, b"/4\0\0\0"), (20, b"/3\0\0\0"),
        (20, b"/9999999"), (28, dword(1)), (32, dword(1)), (36, dword(0xffffffff)),
        (36, dword(15)), (40, dword(59)), (40, dword(0xffffffff)), (44, dword(75)),
        (44, dword(0xffffffff)), (48, dword(1)), (52, word(3)), (54, word(1)),
        (56, dword(0x61500020)), (76, dword(3)), (76, dword(13)),
        (76, dword(0xffffffff)), (80, dword(2)), (84, word(1)), (84, word(3)),
        (84, word(5)), (90, dword(0xffffffff)), (104, dword(16)), (108, word(2)),
        (112, b"\x03"), (113, b"\x01"), (113, b"\x02"), (118, dword(3)),
        (118, dword(0xffffffff)), (122, dword(1)), (130, b"\x06"), (132, dword(3)),
        (132, dword(0xffffffff)), (136, b"X"), (147, b"Z"),
    ]
    for pos, value in bad:
        edited.write_bytes(change(raw, pos, value))
        reject("entry", edited)
    for end in (0, 20, 59, 60, 76, 96, 132, 147):
        edited.write_bytes(raw[:end])
        reject("entry", edited)
    print(f"PASS - two out-of-order REL32 fixups, PE checksum, one code edit, "
          f"{len(bad)} malformed inputs, 8 truncations, digests and no overwrite")

    if reference:
        base = reference / "obj"
        cases = 0
        for line in (reference / "LINKS.tsv").read_text("ascii").splitlines()[1:]:
            filename, entry, units = line.split("\t")
            src = [base / n if n.endswith(".o") else n for n in units.split(" ")]
            expected = (reference / filename).read_bytes()
            output = temp / Path(filename).name
            call(tool, "--expect", sha256(expected).hexdigest(), entry, output, *src)
            require(output.read_bytes() == expected, filename)
            cases += 1
            if filename == "bin/lean.exe":
                require(src.count("--group") == 2 and len(src) == 47, "expected two lexer groups")
                reject(entry, *(o for o in src if isinstance(o, Path)))
            if filename == "test/nat-arith.exe":
                big = base / "lean4-nat-arith-test.o"
                blob = big.read_bytes()
                p = next(i for i in range(20, 20+40*unpack_from("<H", blob, 2)[0], 40)
                         if u32(blob, i+36) & 0x1000000)
                m = u32(blob, p+24)
                require(u32(blob, m) == 113006, "expected extended COFF relocation count")
                first = m+10
                for offset, value in ((m, dword(65535)), (m, dword(0xffffffff)), (m+4, dword(3)),
                                      (m+8, word(1)), (p+32, word(65534)), (first+8, word(0)),
                                      (first, dword(0xffffffff)), (first+4, dword(0xffffffff)),
                                      (first+10, blob[first:first+4])):
                    edited.write_bytes(change(blob, offset, value))
                    reject(entry, *(edited if f == big else f for f in src))
        require(cases == 38, "expected 38 reference programs")
        print("PASS - 38 full links, 2 symbol groups, 113005 ADDR64 data fixups and 9 malformed large inputs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("linker", type=Path)
    parser.add_argument("--scratch", type=Path)
    parser.add_argument("--reference", type=Path, help="full --tests --with-linker build")
    parser.add_argument("--ld", type=Path, help="optional MinGW x64 GNU ld")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="link tests ", dir=args.scratch) as tmp:
        test(args.linker.resolve(strict=True), Path(tmp), args.reference, args.ld)
