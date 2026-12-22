#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Portable tests for GNU archive integrity, module imports and tamper detection."""
import io
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from assembly_export import canonical, digest
from native_archive import FIELDS, TRIPLE, audit_archive, dependencies, write_member
from verify_native import verify

A, B = "m000000.o", "m000001.o"
MEMBERS = {A: digest(b"odd"), B: digest(b"even")}
INITS = {A: "initialize_A", B: "initialize_B"}
ROWS = [["A", "sdk", "lean4", A, INITS[A], MEMBERS[A], ""],
        ["B", "sdk", "lean4", B, INITS[B], MEMBERS[B], INITS[A]]]


def archive(width=4, reverse=False):
    stream = io.BytesIO(b"!<arch>\n")
    stream.seek(8)
    symbols = b"initialize_A\0initialize_B\0"
    first = 68 + 3 * width + len(symbols)
    offsets = (first, first + 64)
    if reverse:
        offsets = offsets[::-1]
    payload = b"".join(i.to_bytes(width, "big") for i in (2, *offsets)) + symbols
    write_member(stream, "" if width == 4 else "/SYM64", payload)
    write_member(stream, A, b"odd")
    write_member(stream, B, b"even")
    return stream.getvalue()


class ArchiveTest(unittest.TestCase):
    def test_round_trip(self):
        for width in (4, 8):
            audit_archive(io.BytesIO(archive(width)), MEMBERS, INITS)

    def test_corruption(self):
        data = archive()
        for bad in [data[:-1], data[8:], data + data[-64:], data.replace(b"odd", b"old"),
                    data.replace(b"odd\n", b"odd "), data.replace(b"initialize_B", b"initialize_A"),
                    data.replace(A.encode(), B.encode()), data[:56] + b"x" + data[57:],
                    data[:68] + bytes(4) + data[72:], data[:72] + bytes(4) + data[76:],
                    data[:66] + b"xx" + data[68:], archive(reverse=True)]:
            with self.assertRaises(ValueError):
                audit_archive(io.BytesIO(bad), MEMBERS, INITS)

    def test_empty_object(self):
        # A debug-only object still needs an exact byte match, but no index entry.
        out = io.BytesIO()
        out.write(b"!<arch>\n")
        symbol = b"public_name\0"
        offset = 68 + 8 + len(symbol)
        write_member(out, "", (1).to_bytes(4, "big") + offset.to_bytes(4, "big") + symbol)
        write_member(out, A, b"odd")
        write_member(out, B, b"even")
        data = out.getvalue()
        audit_archive(io.BytesIO(data), MEMBERS, unindexed={B})
        for skip in (set(), {A}, {A, B}, {"unknown.o"}):
            with self.assertRaises(ValueError):
                audit_archive(io.BytesIO(data), MEMBERS, unindexed=skip)
        for bad in (data[:-64], data[:-1] + b"X", archive()):
            with self.assertRaises(ValueError):
                audit_archive(io.BytesIO(bad), MEMBERS, unindexed={B})
        with self.assertRaises(ValueError):
            audit_archive(io.BytesIO(data), MEMBERS, INITS, unindexed={B})

    def test_imports(self):
        self.assertEqual(dependencies(ROWS, iter(["B"])), {"A", "B"})
        self.assertEqual(dependencies(ROWS, ["A"]), {"A"})
        for rows, roots in [(ROWS, ["C"]), (ROWS[1:], ["B"]), (ROWS + ROWS, ["A"]),
                            ([ROWS[0], [*ROWS[1][:4], INITS[A], *ROWS[1][5:]]], ["B"])]:
            with self.assertRaises(ValueError):
                dependencies(rows, roots)

    def test_read_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "programs").mkdir()
            (folder / "libLeanAsm.a").write_bytes(archive())
            table = "".join("\t".join(row) + "\n" for row in [FIELDS, *ROWS]).encode()
            (folder / "MODULES.tsv").write_bytes(table)
            record = dict(schema=1, platform="linux", target=TRIPLE["linux"], members=2,
                          programs={}, counts={"sdk": {"lean4": 2}}, closure={},
                          modules_sha256=digest(table), archive_sha256=digest(archive()))
            (folder / "NATIVE.json").write_bytes(canonical(record))
            self.assertEqual(verify(folder, "linux")[1], ROWS)
            with self.assertRaises(ValueError):
                verify(folder, "windows")
            (folder / "MODULES.tsv").write_bytes(table + b"\n")
            with self.assertRaises(ValueError):
                verify(folder)
            (folder / "MODULES.tsv").write_bytes(table)
            (folder / "libLeanAsm.a").write_bytes(archive(reverse=True))
            # Even replacing the digest must not hide a wrong index entry.
            record["archive_sha256"] = digest(archive(reverse=True))
            (folder / "NATIVE.json").write_bytes(canonical(record))
            with self.assertRaises(ValueError):
                verify(folder)


if __name__ == "__main__":
    unittest.main()
