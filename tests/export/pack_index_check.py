#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Index audit rejection controls on both object formats."""
from io import BytesIO
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from check_exports import audit_exports
from pack_fixture import fixture


class IndexTest(unittest.TestCase):
    def test_both_formats(self):
        for platform in ("windows", "linux"):
            for n in (1, 2):
                with self.subTest(platform=platform, members=n):
                    _, data = fixture(platform, n)
                    result = audit_exports(BytesIO(data), platform)
                    self.assertEqual((result["members"], result["exports"]), (n, n))
                    other = "linux" if platform == "windows" else "windows"
                    with self.assertRaises(ValueError):
                        audit_exports(BytesIO(data), other)
                    for end in (0, 8, 64, 72, len(data)-1):
                        with self.assertRaises(ValueError):
                            audit_exports(BytesIO(data[:end]), platform)
                    for at in (0, 8, 70, 75, 72 + 4*n, 68 + result["index_bytes"]):
                        changed = bytearray(data)
                        changed[at] ^= 1
                        with self.assertRaises(ValueError):
                            audit_exports(BytesIO(changed), platform)
                    if n == 1:
                        padded = bytearray(data)
                        padded[68 + result["index_bytes"]-1] = 1
                        with self.assertRaises(ValueError):
                            audit_exports(BytesIO(padded), platform)
                    else:
                        # Both offsets remain valid, but point to the opposite object.
                        swapped = data[:72] + data[76:80] + data[72:76] + data[80:]
                        with self.assertRaisesRegex(ValueError, "member offset"):
                            audit_exports(BytesIO(swapped), platform)
                        names = data[:80] + data[85:90] + data[80:85] + data[90:]
                        with self.assertRaisesRegex(ValueError, "wrong symbol"):
                            audit_exports(BytesIO(names), platform)


if __name__ == "__main__":
    unittest.main()
