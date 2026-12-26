#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Offline positive and negative controls for the assembly-only Windows Elan path."""
import io
from pathlib import Path
import struct
import sys
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "windows"))
import elan_imports as imp
from elan_bundle import inspect, symbol_table, SUMMARY
from elan_emit import anchors, prng_recipe
from preassemble import inline_source


class Format(unittest.TestCase):
    def test_short_members_and_crossed_offsets(self):
        items = [b"a", b"bc", b"xyz"]
        order = [(2, "late"), (1, "early"), (0, "first"), (1, "alias")]
        result = imp.archive(items, order)
        entries, names = imp.read_archive(result)
        self.assertEqual([b for _, _, b in entries[1:]], items)
        self.assertEqual(names, [(i+1, s) for i, s in order])
        self.assertEqual(result, imp.archive(items, order))

    def test_empty_index(self):
        entries, names = imp.read_archive(imp.archive([b"a"], []))
        self.assertEqual((entries[-1][0], names), ("m000.o", []))

    def test_long_members(self):
        names = ["advapi32_dll_h.o", "advapi32_dll_s00145.o", "advapi32_dll_t.o"]
        data = [b"h", b"object", b"name"]
        entries, table = imp.read_archive(imp.archive(data, [(1, "a")], names))
        self.assertEqual([(k, b) for k, _, b in entries[2:]], list(zip(names, data)))
        self.assertEqual(table, [(3, "a")])

    def test_bad_symbol_index(self):
        for i, label in ((1, "name"), (-1, "name"), (False, "name"), (0, "a\0b"), (0, "")):
            with self.assertRaises(ValueError):
                imp.archive([b"x"], [(i, label)])
            with self.assertRaises(ValueError):
                symbol_table(dict(members=["x"], symbols=[[i, label]]))

    def test_damaged_offsets_and_padding(self):
        raw = imp.archive([b"abc"], [(0, "x")])
        for bad in (raw[1:], raw[:-1], raw[:68]+b"\xff"*4+raw[72:],
                    raw[:72]+bytes(4)+raw[76:], raw[:-1]+b"A"):
            with self.assertRaises(ValueError):
                imp.read_archive(bad)

    def test_import_thunk(self):
        code = inline_source(imp.emit("kernel32_dll_s00013.o", "GetTickCount"), "windows")
        self.assertIn(b"jmp qword ptr [rip+__imp_GetTickCount]", code)
        self.assertEqual(code.count(b".rva .Lnm"), 2)
        self.assertIn(b".rva _head_libkernel32_dll_a", code)
        self.assertNotIn(b".incbin", code)

    def test_system_descriptor(self):
        entries, index = prng_recipe()
        self.assertEqual((len(entries), len(index)), (3, 4))
        tail, head, thunk = [imp.emit(name, sym) for name, sym in entries]
        self.assertIn(b'bcryptprimitives.dll"', tail)
        self.assertIn(b".rva __libprng_a_iname", head)
        self.assertIn(b".rva _head_libprng_a", thunk)
        self.assertIn(b"rip+__imp_ProcessPrng", thunk)

    def test_reject_assembler_syntax_in_names(self):
        for member, label in (("../a_dll_h.o", ""), ("evil.o", "foo"), ("x_dll_h.o", "a"),
                              ("x_dll_t.o", 'x"\n.text\n.dll'), ("x_dll_s00000.o", "a; nop"),
                              ("x_dll_s00000.o", "7"), ("x_dll_s0.o", "read")):
            with self.assertRaises(ValueError):
                imp.emit(member, label)

    def test_bad_member_names(self):
        for keys in (["a_dll_h.o"]*2, ["/99", "b"], ["a_dll_h.o"]):
            with self.assertRaises(ValueError):
                imp.archive([b"a", b"b"], [], keys)

    def test_symbol_anchor(self):
        def unit(name, count=0):
            header = struct.pack("<HHLLLHH", 0x8664, 0, 0, 20, 1, 0, 0)
            symbol = struct.pack("<8sLhHBB", name, 0, 0, 32, 2, count)
            return header + symbol + struct.pack("<L", 4)
        self.assertIn(b".globl main", anchors(unit(b"main")))
        for blob in (unit(b"main", 1), unit(b"a\nb"), unit(bytes(8)), unit(b"main")[:-1], b""):
            with self.assertRaises(ValueError):
                anchors(blob)

    def test_zip_names(self):
        for key in (SUMMARY.lower(), "bad/../unit.s", "Z:/outside.o"):
            stream = io.BytesIO()
            with zipfile.ZipFile(stream, "w") as z:
                z.writestr(SUMMARY, b"{}")
                z.writestr(key, b"")
            with zipfile.ZipFile(stream) as z, self.assertRaises(ValueError):
                inspect(z)


if __name__ == "__main__":
    unittest.main()
