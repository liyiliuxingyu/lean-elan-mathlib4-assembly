#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Offline regression tests for Elan assembly and archive transformations."""
import io
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "windows"))
from combined import Archive, ELAN_FILES, ESSENTIAL, manifest
from elan_c import members, native_coff, replace
from elan_native import fuse_rex64, rearchive, response, rust_arguments
from elan_package import read_index
from rebuild_sdk import digest, record


def ar_member(name, data):
    header = name.ljust(16) + b"0".ljust(12) + b"0     0     100644  "
    result = header + str(len(data)).encode().ljust(10) + b"\x60\n" + data
    return result + (b"\n" if len(data) & 1 else b"")


MAGIC = b"!<arch>\n"
OBJ = b"\x64\x86\x01\x00\x01" + bytes(28)
ALT = OBJ[:4] + b"\x10" + OBJ[5:]


class Transform(unittest.TestCase):
    def check_jump(self, operand, hex_bytes):
        line = b"\trex64 jmp\t" + operand.encode() + b"\n"
        fixed, count = fuse_rex64(line)
        self.assertEqual(count, 1)
        self.assertIn(line.strip(), fixed)
        emitted = bytes(int(v, 16) for v in re.findall(rb"0x[0-9a-f]+", fixed))
        self.assertEqual(emitted, bytes.fromhex(hex_bytes))
        self.assertEqual(fuse_rex64(fixed), (fixed, 0))

    def test_registers(self):
        for i in range(8, 16):
            self.check_jump("r" + str(i), "49 ff " + hex(0xe0 + i - 8)[2:])
        for line in (b"rex64 jmp rax", b"jmp r9", b"# rex64 jmp r11", b"rex64 jmp qword ptr [rsp]"):
            self.assertEqual(fuse_rex64(line), (line, 0))

    def test_memory(self):
        self.check_jump("qword ptr [r8]", "49 ff 20")
        self.check_jump("qword ptr [r13]", "49 ff 65 00")
        self.check_jump("qword ptr [r12]", "49 ff 24 24")
        self.check_jump("qword ptr [rbx + r10]", "4a ff 24 13")
        self.check_jump("qword ptr [r11 + r12 - 128]", "4b ff 64 23 80")
        self.check_jump("qword ptr [r10 + 127]", "49 ff 62 7f")
        self.check_jump("qword ptr [r10 + 128]", "49 ff a2 80 00 00 00")
        self.check_jump("qword ptr [r10 - 129]", "49 ff a2 7f ff ff ff")

    def test_unknown_jumps(self):
        for case in (b"r8 + rsp", b"r10 + 2147483648", b"r10 + missing", b"r11 + rcx*4"):
            with self.assertRaises(ValueError):
                fuse_rex64(b"rex64 jmp qword ptr [" + case + b"]")

    def test_long_name(self):
        names = b"long-rlib-member-name.o/\n"
        raw = MAGIC + ar_member(b"//", names) + ar_member(b"/0", OBJ)
        (table, obj) = list(members(raw))
        self.assertEqual(table[2], names)
        self.assertEqual(obj[0], "long-rlib-member-name.o")
        result, offset, count = rearchive(raw, OBJ, ALT)
        self.assertEqual((offset, count, len(result)), (obj[1], 2, len(raw)))
        self.assertEqual(result[:offset] + OBJ + result[offset+len(ALT):], raw)

    def test_bad_headers(self):
        sample = MAGIC + ar_member(b"code.o/", OBJ)
        for raw in (b"", MAGIC + b"x", sample[:-2], sample[:-1] + b"x",
                    MAGIC + ar_member(b"/34", OBJ),
                    MAGIC + ar_member(b"//", b"foo") + ar_member(b"/0", OBJ)):
            with self.assertRaises((ValueError, UnicodeDecodeError)):
                list(members(raw))

    def test_do_not_replace_metadata(self):
        for body in (ar_member(b"lib.rmeta/", OBJ), ar_member(b"x.o/", OBJ) * 2):
            with self.assertRaises(ValueError):
                rearchive(MAGIC + body, OBJ, ALT)
        with self.assertRaises(ValueError):
            rearchive(MAGIC + ar_member(b"x.o/", OBJ), OBJ, ALT[:-1] + b"x")

    def test_bigobj(self):
        big = bytes.fromhex("0000ffff02006486 00000000 c7a1bad1eebaa94baf20faf66aa4dcb8") + bytes(28)
        self.assertEqual(big, native_coff(big))
        self.assertEqual(native_coff(OBJ), native_coff(ALT))
        for invalid in (big[:20], big[:12] + bytes(44), b"not an object", b"\x4c\x01" + bytes(100)):
            with self.assertRaises(ValueError):
                native_coff(invalid)

    def test_mixed_contents(self):
        raw = MAGIC + ar_member(b"lib.rmeta/", b"meta") + ar_member(b"code.o/", OBJ)
        raw += ar_member(b"K32.dlls3.o/", b"stub") + ar_member(b"cc.obj/", ALT)
        pos = list(members(raw))[1][1]
        data, native, stubs = replace(raw, pos, None)
        self.assertEqual(data, raw)
        self.assertEqual(stubs, ["K32.dlls3.o"])
        self.assertEqual([r["name"] for r in native], ["cc.obj"])
        with self.assertRaises(ValueError):
            replace(raw + ar_member(b"unexpected/", OBJ), pos, None)
        with self.assertRaises(ValueError):
            replace(raw, pos, ({}, None, None, None, 0, {}))

    def test_recipe(self):
        args = ["-o", "D:\\with spaces\\a.exe", "-Wl,--no-insert-timestamp"]
        text = " ".join(map(json.dumps, ["gcc", *args]))
        self.assertEqual(rust_arguments(text), args)
        self.assertEqual([json.loads(s) for s in response(args).splitlines()], args)
        for bad in (text.replace("gcc", "ld"), text + ' "-o"', text + ' "line\\n"',
                    '"gcc" "-o" "file"', text + ' true'):
            with self.assertRaises(ValueError):
                rust_arguments(bad)

    def test_input_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)
            record(p / "index", {"files": {"a": digest(b"a")}})
            (p / "a").write_bytes(b"a")
            self.assertIn("files", read_index(p, "index"))
            (p / "a").write_bytes(b"b")
            with self.assertRaises(ValueError):
                read_index(p, "index")
            record(p / "index", {"files": {"../outside": digest(b"")}})
            with self.assertRaises(ValueError):
                read_index(p, "index")

    def test_partial_component(self):
        for keys in (ESSENTIAL, ESSENTIAL | ELAN_FILES, ESSENTIAL | {"Elan-4.2.4/ELAN.json"}):
            stream = io.BytesIO()
            with zipfile.ZipFile(stream, "w") as z:
                a = Archive(z)
                for name in sorted(keys):
                    a.add(name, io.BytesIO(b"test"))
                if len(keys) == len(ESSENTIAL) + 1:
                    with self.assertRaises(ValueError):
                        a.finish()
                    continue
                a.finish()
            with zipfile.ZipFile(stream) as z:
                self.assertEqual(len(manifest(z)), len(keys)+1)


if __name__ == "__main__":
    unittest.main()
