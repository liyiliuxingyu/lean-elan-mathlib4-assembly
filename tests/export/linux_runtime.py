#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Positive and negative controls for the Linux runtime and release formats."""
import argparse
import gzip
import io
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "linux"))
import runtime_inputs as inputs
import runtime_link as link
import package_full as package


class LinuxRuntime(unittest.TestCase):
    def test_reference_resources(self):
        code, header = b"expected C", b"expected header"
        sha = package.digest
        spec = {"schema": 1, "files": {}}
        meta = {"archive_sha256": "native", "headers": {"lean.h": sha(header)}}
        link = {"archive_sha256": "native", "files": {"Everything.c": sha(code)}}
        data = {"RUNTIME.json": json.dumps(spec), "sources/sdk/lean/lean.h": header,
                "example/LINK.json": json.dumps(link), "example/Everything.c": code,
                "example/Everything.o": b"ignored binary", "../bad": b"not extracted"}
        with TemporaryDirectory() as tmp, patch.object(package, "EVERYTHING_C", sha(code)):
            path = Path(tmp) / "reference.zip"

            def unpack(items):
                with zipfile.ZipFile(path, "w") as z:
                    for name, content in items.items():
                        z.writestr(name, content)
                return package.resources(path, spec, meta)

            self.assertEqual(package.resources(None, spec, meta), {})
            self.assertEqual(unpack(data), {"lean.h": header, "Everything.c": code})
            for key in ("sources/sdk/lean/lean.h", "example/Everything.c", "RUNTIME.json",
                        "example/LINK.json"):
                with self.assertRaises(ValueError):
                    unpack({k: v for k, v in data.items() if k != key})
            for key, bad in [("sources/sdk/lean/lean.h", b"changed"),
                             ("example/Everything.c", b"changed"), ("RUNTIME.json", b"{}"),
                             ("example/LINK.json", json.dumps(dict(link, archive_sha256="other"))),
                             ("example/LINK.json", json.dumps(dict(link, files={"Everything.c": "x"})))]:
                with self.assertRaises(ValueError):
                    unpack({**data, key: bad})
            unpack(data)
            with self.assertWarns(UserWarning), zipfile.ZipFile(path, "a") as z:
                z.writestr("example/Everything.c", code)
            with self.assertRaises(ValueError):
                package.resources(path, spec, meta)

    def test_input_versions(self):
        self.assertEqual(len(inputs.packages()), 18)
        with TemporaryDirectory() as tmp:
            src = Path(tmp)
            other = dict(schema=1, packages=inputs.packages(), cadical=inputs.CADICAL_SHA256, files={})
            (src / "INPUTS.json").write_bytes(inputs.canonical(other))
            with self.assertRaisesRegex(ValueError, "input manifest"):
                inputs.verify(src)

    def test_apk_boundaries(self):
        parts = [gzip.compress(x) for x in (b"signature", b"metadata", b"payload")]
        blob = b"".join(parts)
        self.assertEqual(inputs.payload(blob), b"payload")
        for bad in (blob[:-1], blob + b"!", blob + parts[-1], b"".join(parts[1:])):
            with self.subTest(data=bad), self.assertRaises(ValueError):
                inputs.payload(bad)

    def test_paths(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            self.assertEqual(inputs.path_under(root, "lib/x"), root / "lib/x")
            for name in ("", ".", "/bin", "../s", "a/../b", "x//y", "x/.", r"x\y", "C:drive", "a\tx"):
                for fn in (package.safe, lambda x: inputs.path_under(root, x)):
                    with self.subTest(path=name), self.assertRaises(ValueError):
                        fn(name)

    def test_dynamic_dependencies(self):
        libc = b"(NEEDED) Shared library: [" + link.LIBC.encode() + b"]\n"
        uv = b"(NEEDED) Shared library: [libuv.so.1]\n"
        self.assertEqual(link.needed(libc + uv), sorted([link.LIBC, "libuv.so.1"]))
        for bad in (b"", uv, libc * 2, libc + b"(NEEDED) [libextra.so]",
                    libc + b"(RPATH)", libc + b"(RUNPATH)", libc + b"(TEXTREL)"):
            with self.subTest(tags=bad), self.assertRaises(ValueError):
                link.needed(bad)

    def test_example_inputs(self):
        for prog in ("Everything", "lean", "LakeMain"):
            for i in range(8):
                bits = (i & 1, i & 2, i & 4)
                if i in ((3, 4) if prog == "Everything" else (0,)):
                    link.example_mode(prog, *bits)
                else:
                    with self.subTest(program=prog, bits=bits), self.assertRaises(ValueError):
                        link.example_mode(prog, *bits)

    def test_program_suite(self):
        root = Path("programs")
        for example in ((None, None, "runtime.zip"), ("Everything.c", "sdk", None)):
            args = argparse.Namespace(program="all", out=root, driver_c=example[0],
                                      toolchain=example[1], example_zip=example[2])
            cases = list(link.suite_args(args))
            self.assertEqual(len(cases), len(package.PROGRAMS))
            self.assertEqual({x.program for x in cases}, {"lean", "Everything", *link.PROGRAMS})
            for c in cases:
                name = "lake" if c.program == "LakeMain" else c.program.lower()
                self.assertEqual(package.PROGRAMS[c.out.name], name)
                self.assertEqual(c.out.parent, root)
                link.example_mode(c.program, c.driver_c, c.toolchain, c.example_zip)
                if c.program == "Everything":
                    self.assertEqual((c.driver_c, c.toolchain, c.example_zip), example)
            self.assertEqual(args.program, "all")
        args.example_zip = "conflict.zip"
        with self.assertRaises(ValueError):
            list(link.suite_args(args))

    def test_wrong_manifest(self):
        files = {"bin/lean": inputs.digest(b"example")}
        meta = dict(schema=1, target=link.TARGET, modules=12120, programs=package.PROGRAMS,
                    files=dict(files))
        files["OFFLINE.json"] = inputs.digest(inputs.canonical(meta))
        sums = package.checksums(files)
        with self.assertRaisesRegex(ValueError, "checksum list"):
            package.compare_manifest(files, meta, sums[:-1])
        with self.assertRaisesRegex(ValueError, "changed Linux payload"):
            package.compare_manifest({**files, "extra": "0"*64}, meta, sums)
        with self.assertRaisesRegex(ValueError, "wrong programs"):
            package.compare_manifest(files, meta, sums)

    def test_tar_structure(self):
        def entry(name, mode=0o644):
            t = tarfile.TarInfo(package.PREFIX + "/" + name)
            t.mode = mode
            return t

        link_entry = entry("examples/bad")
        link_entry.type, link_entry.linkname = tarfile.SYMTYPE, "other"
        cases = [[entry("bin/lean")], [entry("Test-All.sh")], [entry("../x")], [link_entry],
                 [entry("README.txt")] * 2, [entry(package.LIST)] * 2, [entry("bin/lean", 0o755)]]
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.tar.gz"
            for items in cases:
                with tarfile.open(path, "w:gz") as t:
                    for item in items:
                        t.addfile(item, io.BytesIO())
                with self.subTest(entries=items), self.assertRaises(ValueError):
                    package.check_archive(path)


if __name__ == "__main__":
    unittest.main()
