#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Portable regression checks for the Windows C++ assembly normalizer."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "windows"))
from cpp_archive import round_trip_assembly, sources


class RuntimeTest(unittest.TestCase):
    def test_handler(self):
        section = b'\t.section\t.text$A,"xr",one_only,A,unique,4\n'
        lead = b"\t.seh_handlerdata\n"
        end = b"\t.seh_endproc\n"
        extra = b'\t.section\t.xdata$A,"dr"\n\t.linkonce\tdiscard\n'
        table = b"\t.p2align\t2, 0x0\nGCC_except_table4:\n\t.byte\t255\n"
        original = lead + section + end + extra + table + section
        fixed = lead + table + section + end
        self.assertEqual(round_trip_assembly(original * 2), (fixed * 2, 2, 0))
        self.assertEqual(round_trip_assembly(fixed), (fixed, 0, 0))
        with self.assertRaises(ValueError):
            round_trip_assembly(original.replace(b"GCC_except_table4", b"unknown"))

    def test_jump_registers(self):
        keep = b"\trex64 jmp\trax\n\tjmp\tr8\n\trex64 jmp\tr10_other\n"
        self.assertEqual(round_trip_assembly(keep), (keep, 0, 0))
        for i in range(8, 16):
            result, h, n = round_trip_assembly(f"\trex64 jmp\tr{i}\r\n".encode())
            self.assertEqual((h, n), (0, 1))
            data = result.partition(b"#")[0].split(b"\t")[2].strip()
            self.assertEqual(bytes(int(b, 16) for b in data.split(b",")), bytes([0x49, 0xff, 0xe0 + i - 8]))
            self.assertEqual(round_trip_assembly(result), (result, 0, 0))

    def test_sources(self):
        files = sources()
        for role, count in [("core", 41), ("rt", 34), ("shell", 2)]:
            self.assertEqual(sum(entry[0] == role for entry in files.values()), count)


if __name__ == "__main__":
    unittest.main()
