#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise recovery from interrupted Windows kit installs with tiny ZIPs."""
from argparse import Namespace
import hashlib
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "windows"))
import combined as c


class Restore(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.dest = self.root / "空间 临时"
        self.archive = self.root / "input.zip"
        self.names = sorted(c.ESSENTIAL | {"B/目录.txt", "Z.bin"})
        self.expected = self.make(self.archive)

    def make(self, path, suffix=b""):
        with zipfile.ZipFile(path, "x") as z:
            out = c.Archive(z)
            for name in self.names:
                out.add(name, io.BytesIO(name.encode() + suffix))
            out.finish()
            return out.sums

    def test_optional_rebuild_is_independent(self):
        required = c.components(self.names + [c.REBUILD + "Build-Elan.cmd"])
        self.assertTrue(c.REBUILD_FILES <= required)
        self.assertFalse(c.ELAN_FILES & required)
        self.assertTrue(c.REBUILD_SRC + "Images/e784.s" in required)
        self.assertTrue(c.REBUILD_FILES | c.ELAN_FILES <= c.components(required | c.ELAN_FILES))
        self.names.append("elan-rebuild/partial")
        with self.assertRaises(ValueError):
            self.make(self.root / "incomplete.zip")

    def test_lean_rebuild_is_independent(self):
        required = c.components(self.names + [c.LEAN_REBUILD + "Build-Lean.cmd"])
        self.assertTrue(c.LEAN_REBUILD_FILES <= required)
        self.assertFalse((c.REBUILD_FILES | c.ELAN_FILES) & required)
        self.assertTrue(c.REBUILD_FILES | c.LEAN_REBUILD_FILES <=
                        c.components(required | c.REBUILD_FILES))
        self.names.append("lean-rebuild/partial")
        with self.assertRaises(ValueError):
            self.make(self.root / "partial-lean.zip")
        self.names = sorted(required)
        path = self.root / "missing-assemblies.zip"
        self.make(path)
        with self.assertRaisesRegex(ValueError, "incomplete Lean-Rebuild"):
            c.check(path)

    def test_native_elan_profile(self):
        import elan_rebuild as elan
        names = c.ESSENTIAL | c.NATIVE_ELAN
        required = c.components(names)
        self.assertTrue(c.REBUILD_COMMON | c.NATIVE_ELAN <= required)
        self.assertNotIn(c.REBUILD + "bin/ld.exe", required)
        for marker in c.NATIVE_ELAN:
            self.assertTrue(c.NATIVE_ELAN <= c.components([marker.swapcase()]))
        with self.assertRaisesRegex(ValueError, "mixed Elan"):
            c.components(required | c.REBUILD_FILES)
        fake = {key: "1" * 64 for key in required}
        with self.assertRaisesRegex(ValueError, "incomplete Elan"):
            c.native_inventories(fake)
        contents = {k[len(c.REBUILD):]: h for k, h in fake.items()
                    if k.startswith(c.REBUILD) and k != c.REBUILD + c.LIST}
        fake[c.REBUILD + c.LIST] = hashlib.sha256(elan.inventory_bytes(contents)).hexdigest()
        with self.assertRaisesRegex(ValueError, "assembly sources"):
            c.native_inventories(fake)

    def test_native_lean_profiles(self):
        layouts = c.LEAN_REBUILD + "Plan/lean.layout"
        bare = c.components([layouts])
        self.assertTrue(c.LEAN_REBUILD_COMMON <= bare)
        self.assertEqual(sum(k.endswith(".layout") for k in bare), 9)
        self.assertEqual(sum(k.startswith(c.LEAN_REBUILD + "Link/lib/") for k in bare), 32)
        self.assertFalse(any(k.endswith(".rsp") for k in bare))
        sources = c.components([c.LEAN_REBUILD + "Link-Sources/partial.s"])
        self.assertIn(layouts, sources)
        self.assertEqual(sum(k.startswith(c.LEAN_REBUILD + "Link-Sources/") for k in sources), 32)
        self.assertFalse(any(k.startswith(c.LEAN_REBUILD + "Link/") for k in sources))
        with self.assertRaisesRegex(ValueError, "mixed Lean"):
            c.components(sources | c.LEAN_REBUILD_FILES)
        with self.assertRaisesRegex(ValueError, "kit changed"):
            c.native_inventories({k: "2" * 64 for k in sources})

    def member(self, n):
        return self.dest / c.FOLDER / self.names[n]

    def stop_during_extract(self, n):
        real = c.transfer

        def cut(stream, dst=None, reserve_mib=0):
            if (isinstance(stream, zipfile.ZipExtFile) and dst is not None
                    and stream.name == c.FOLDER + self.names[n]):
                dst.write(stream.read(2))
                raise MemoryError("simulated low memory")
            return real(stream, dst, reserve_mib)

        return patch.object(c, "transfer", cut)

    def interrupt(self):
        with self.stop_during_extract(3), self.assertRaises(MemoryError):
            c.check(self.archive, extract=self.dest)
        self.assertTrue(self.member(2).is_file())
        self.assertFalse(self.member(3).exists())
        self.assertFalse(list(self.dest.rglob("entry-*")))

    def test_resume_keeps_good_files(self):
        self.interrupt()
        first = self.member(0)
        os.utime(first, (1_700_000_000, 1_700_000_000))
        before = first.stat().st_mtime_ns
        with self.assertRaises(ValueError):
            c.check(self.archive, extract=self.dest)
        digest = c.check(self.archive, self.expected, self.dest, resume=True)
        self.assertEqual(digest, c.sha(self.archive))
        self.assertEqual(first.stat().st_mtime_ns, before)
        for name, value in self.expected.items():
            self.assertEqual(c.sha(self.dest / c.FOLDER / name), value)
        self.assertFalse(list(self.dest.glob(".leanasm-*")))

    def test_existing_changes_are_not_overwritten(self):
        self.interrupt()
        self.member(1).write_bytes(b"local edit")
        with self.assertRaisesRegex(ValueError, "existing file differs"):
            c.check(self.archive, extract=self.dest, resume=True)
        self.assertEqual(self.member(1).read_bytes(), b"local edit")
        self.assertFalse(self.member(3).exists())

    def test_unrelated_or_mixed_destination(self):
        self.interrupt()
        other = self.root / "other.zip"
        self.make(other, b"other")
        with self.assertRaisesRegex(ValueError, "no interrupted"):
            c.check(other, extract=self.dest, resume=True)
        with self.assertRaisesRegex(ValueError, "no interrupted"):
            c.check(self.archive, extract=self.root, resume=True)
        with self.assertRaisesRegex(ValueError, "needs --extract"):
            c.check(self.archive, resume=True)

    def test_do_not_skip_reused_zip_entries(self):
        self.interrupt()
        other = self.root / "other.zip"
        with zipfile.ZipFile(self.archive) as z, zipfile.ZipFile(other, "x") as bad:
            for key in z.namelist():
                bad.writestr(key, b"different" if key == c.FOLDER + self.names[0] else z.read(key))
        with self.assertRaisesRegex(ValueError, "bad entry"):
            c.check(other, extract=self.dest, resume=True)

    def test_block_a_late_conflict(self):
        marker = self.root / "tmp"
        marker.mkdir()
        target = self.root / "out"
        real = c.transfer

        def conflict(*a):
            result = real(*a)
            target.write_bytes(b"keep this")
            return result

        with patch.object(c, "transfer", conflict), self.assertRaises(FileExistsError):
            c.install(io.BytesIO(b"new"), target, hashlib.sha256(b"new").hexdigest(), marker, 0)
        self.assertEqual(target.read_bytes(), b"keep this")
        self.assertFalse(list(marker.iterdir()))

    def test_builder_keeps_its_valid_zip(self):
        options = Namespace(archive=self.root / "new.zip", extract=self.dest, addon=None,
                            kit=self.archive, builder=self.archive, replay=self.archive,
                            elan=None, modules=None)

        def sample(args, dest, addon):
            return self.make(dest)

        with patch.object(c, "addon"), patch.object(c, "package", sample), \
                self.stop_during_extract(3), self.assertRaises(MemoryError):
            c.build(options)
        self.assertEqual(c.check(options.archive), c.sha(options.archive))
        c.check(options.archive, extract=self.dest, resume=True)
        self.assertTrue(self.member(3).exists())

    def test_pacing_multiple_blocks(self):
        content = b"a" * 800000
        with patch.object(c, "headroom") as gate:
            self.assertEqual(c.transfer(io.BytesIO(content), reserve_mib=2048),
                             hashlib.sha256(content).hexdigest())
            self.assertGreater(gate.call_count, 3)
            gate.assert_called_with(2048)


if __name__ == "__main__":
    unittest.main()
