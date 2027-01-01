#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Small synthetic positive and negative tests for the stage 166 readers."""
from io import BytesIO
from pathlib import Path
from struct import pack, pack_into, unpack_from
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"tools"))
import init_archive as ar
import studio_init as studio
import observe_init as obs
import verify_image as image


FN = b"initialize_Example"


def coff(live):
    section = b".text$" + FN + b"\0"
    names = pack("<I", 4+len(section))+section
    # Share the suffix of the section name with the public function name.
    symbols = pack("<IIIhHBB", 0, 10, 0, 1, 32, 2, 0)
    first = pack("<8sIIIIIIHHI", b"/4", 0, 0, 1, 100, 0, 0, 0, 0, 0x60501020)
    second = pack("<8sIIIIIIHHI", b".data", 0, 0, 4, 101, 105, 0, int(live), 0, 0xC0300040)
    reloc = pack("<IIH", 0, 0, 3) if live else b""
    return (pack("<HHIIIHH", 0x8664, 2, 0, 105+len(reloc), 1, 0, 0) +
            first + second + b"\xc3" + bytes(4) + reloc + symbols + names)


def elf(live):
    # section 1 is the selected function. Section 4 is a surviving data section.
    name = b"\0.text."+FN+b"\0"
    reloc = pack("<QQq", 0, (1 << 32) | 1, 0) if live else b""
    sym = bytes(24)+pack("<IBBHQQ", 7, 18, 0, 1, 0, 1)
    off = 64+64*6
    def row(n,kind,flags,start,size,link=0,info=0,align=1,entsize=0):
        return pack("<IIQQQQIIQQ",n,kind,flags,0,start,size,link,info,align,entsize)
    header = bytearray(64)
    header[:7] = b"\x7fELF\x02\x01\x01"
    pack_into("<HHI", header, 16, 1, 62, 1)
    pack_into("<Q", header, 40, 64)
    pack_into("<HHHHHH", header, 52, 64, 0, 0, 64, 6, 3)
    return (bytes(header)+bytes(64)+row(1,1,6,off,1)+
            row(0,2,0,off+8,len(sym),3,1,8,24)+row(0,3,0,off+64+len(reloc),len(name))+
            row(0,1,3,off+56,8)+row(0,4,0,off+64,len(reloc),2,4,8,24)+
            b"\xc3"+bytes(7)+sym+bytes(8)+reloc+name)


class Archive(unittest.TestCase):
    def test_coff_suffix_preserved(self):
        result, names = ar.retire_coff(coff(False), {FN})
        self.assertEqual(names, {FN})
        self.assertIn(b".text$"+FN+b"\0", result)
        self.assertTrue(result.endswith(ar.HIDDEN+FN+b"\0"))
        self.assertEqual(ar.retire_coff(bytes(result), {FN})[1], set())

    def test_elf_suffix_preserved(self):
        result, names = ar.retire_elf(elf(False), {FN})
        self.assertEqual(names, {FN})
        self.assertTrue(result.endswith(ar.HIDDEN+FN+b"\0"))
        strings, size = unpack_from("<QQ", result, 64+3*64+24)
        self.assertEqual(strings+size, len(result))
        self.assertEqual(ar.strings(result, strings+1), b".text."+FN)
        self.assertEqual(ar.retire_elf(bytes(result), {FN})[1], set())

    def test_coff_live_binding_rejected(self):
        with self.assertRaisesRegex(ValueError,"live reference"):
            ar.retire_coff(coff(True), {FN})

    def test_elf_live_binding_rejected(self):
        with self.assertRaisesRegex(ValueError,"live reference"):
            ar.retire_elf(elf(True), {FN})

    def test_coff_wrong_machine(self):
        with self.assertRaisesRegex(ValueError,"AMD64"):
            ar.retire_coff(bytes(2)+coff(False)[2:], {FN})

    def test_elf_wrong_class(self):
        with self.assertRaisesRegex(ValueError,"ELF64"):
            ar.retire_elf(b"\x7fELF\x01"+elf(False)[5:], {FN})

    def test_table(self):
        x = pack(">III",2,22,42)+b"one\0two\0"
        self.assertEqual(list(ar.symbols(x)), [(b"one",22),(b"two",42)])
        with self.assertRaises(ValueError):
            list(ar.symbols(x+b"trailer"))
        with self.assertRaises(ValueError):
            list(ar.symbols(x[:-1]))

    def test_member_boundary(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)/"test.a"
            stream = BytesIO()
            stream.write(b"!<arch>\n")
            ar.write(stream, b"a.o", b"x")
            ar.write(stream, b"b.o", b"abc")
            p.write_bytes(stream.getvalue())
            self.assertEqual(list(ar.members(p)), [(8,b"a.o",b"x"),(70,b"b.o",b"abc")])
            bad = Path(temp)/"incomplete.a"
            bad.write_bytes(stream.getvalue()[:-1])
            with self.assertRaises(ValueError):
                list(ar.members(bad))

    def test_batches(self):
        for fn in (ar.frames, image.chunks):
            self.assertEqual(list(fn(pack("<I",1)+b"x")), [b"x"])
            for payload in (bytes(4),pack("<I",2)+b"x"):
                with self.assertRaises(ValueError):
                    list(fn(payload))

    def test_preserve_results(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)/"original"
            ar.save(p,b"x")
            with self.assertRaises(FileExistsError):
                image.save(p,b"y")
            self.assertEqual(p.read_bytes(),b"x")

    def test_manifests(self):
        a = studio.lines({"A":"1"*64})
        self.assertEqual(studio.parse(a), {"A":"1"*64})
        for bad in (a+a, b"abc  file\n"):
            with self.assertRaises(ValueError):
                studio.parse(bad)

    def test_truncated_observation(self):
        with tempfile.TemporaryDirectory() as temp:
            d = Path(temp)
            (d/"Verified.tsv").write_bytes(b"2\tinitialize_Init\t123\t789\n")
            with self.assertRaisesRegex(ValueError,"keys"):
                obs.generate(d,d/"Entries.inc")
            self.assertFalse((d/"Entries.inc").exists())

    def test_map_rejects_retired_label(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)/"Test.map"
            p.write_bytes(b"  1000 __retired_leanasm_initialize_Example\n")
            for linux in (True,False):
                with self.assertRaisesRegex(ValueError,"retired symbol"):
                    image.resolve_map(p,linux)


if __name__ == "__main__":
    unittest.main(verbosity=2)
