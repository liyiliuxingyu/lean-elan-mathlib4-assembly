#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the native Elan proxy release and reject mismatched update inputs."""
from argparse import Namespace
import io
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "windows"))
import combined as c
import elan_proxies as ep
import update_complete as update
from rebuild_sdk import digest, stable


class NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tests = ep.expected_tests()
        cls.license = ep.native.IMAGES + "/LICENSES/NOTICES.json"
        cls.kit = {cls.license: digest(b"notices"), "LICENSES/LeanAsm/LICENSE": digest(b"project license")}
        cls.entries = {"bin/" + k + ".exe": cls.tests["sha256"] for k in ("lean", "lake", "elan")}
        cls.entries.update({ep.notice_path(k): v for k, v in cls.kit.items()})
        cls.entries["reports/TESTS.json"] = digest(stable(cls.tests))
        cls.entries["reports/elan-layout.json"] = digest(stable(ep.native.profile()))
        cls.entries["reports/MATCH.txt"] = digest(ep.native.report())

    def with_manifest(self, mapping):
        return {**mapping, "ELAN.json": digest(ep.inventory(mapping, self.tests))}

    def test_positive(self):
        ep.check_tests(self.tests)
        self.assertEqual(len(self.tests["tests"]), 28)
        self.assertEqual(sum(r["exit"] for r in self.tests["tests"]), 5)
        self.assertEqual(len(ep.native.products()), 179)
        ep.verify_proxies(self.with_manifest(self.entries), self.kit)

    def test_bad_commands(self):
        original = self.tests["tests"]
        for bad in (original[1:], original[::-1], original + original[:1],
                    [{"test": "version", "exit": False}] + original[1:]):
            with self.subTest(first=bad[0]), self.assertRaises(ValueError):
                ep.check_tests(dict(self.tests, tests=bad))
        for key in ("sha256", "lean", "lake", "output_sha256", "version"):
            data = dict(self.tests)
            data[key] = "abc"
            with self.subTest(key=key), self.assertRaises(ValueError):
                ep.check_tests(data)

    def test_bad_proxies(self):
        for k in self.entries:
            changed = dict(self.entries)
            changed[k] = digest(b"something else")
            with self.subTest(key=k), self.assertRaises(ValueError):
                ep.verify_proxies(self.with_manifest(changed), self.kit)
        with self.assertRaisesRegex(ValueError, "manifest"):
            ep.verify_proxies({**self.entries, "ELAN.json": "0" * 64}, self.kit)

    def test_notices(self):
        image = ep.native.IMAGES + "/"
        self.assertEqual(ep.notice_path(image + "ALL-UNITS.tsv"), "reports/ALL-UNITS.tsv")
        self.assertEqual(ep.notice_path(image + "LICENSES/MinGW/LICENSE"), "LICENSES/MinGW/LICENSE")
        for name in (image + "Images/e000.s", image + "ld.rsp", "bin/lean-assemble.exe",
                     "README.txt", "LICENSES/extra", "note/" + self.license):
            with self.subTest(name=name):
                self.assertIsNone(ep.notice_path(name))

    def test_untrusted_names(self):
        for name in ("elsewhere/a", ep.native.NAME + "/a", ep.native.NAME + "/../bad"):
            data = io.BytesIO()
            with zipfile.ZipFile(data, "w") as z:
                z.writestr(ep.native.NAME + "/A", b"")
                z.writestr(ep.native.NAME + "/" + ep.native.LIST, "0" * 64 + "  ../bad\n")
                z.writestr(name, b"")
            with self.subTest(name=name), self.assertRaises(ValueError):
                ep.sources(data)

    def test_modified_base_metadata(self):
        payload = b"{}"
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as z:
            z.writestr(c.FOLDER + "plan", payload)
        with zipfile.ZipFile(data) as z:
            self.assertEqual(update.validate_member(z, {"plan": digest(payload)}, "plan"), {})
            with self.assertRaisesRegex(ValueError, "modified"):
                update.validate_member(z, {"plan": digest(b"another plan")}, "plan")

    def test_refuse_wrong_base_and_existing_output(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp).resolve()
            src = p / "tiny.zip"
            dst = p / "new.zip"
            src.write_bytes(b"not stage 85")
            args = Namespace(base=src, portable=src, lean_rebuild=src, elan_rebuild=src, elan=src,
                             archive=dst, reserve_mib=0)
            with self.assertRaisesRegex(ValueError, "original stage 85"):
                update.update(args)
            self.assertEqual(list(p.iterdir()), [src])
            dst.write_bytes(b"previous result")
            with self.assertRaisesRegex(ValueError, "new ZIP"):
                update.update(args)
            self.assertEqual(dst.read_bytes(), b"previous result")


if __name__ == "__main__":
    unittest.main()
