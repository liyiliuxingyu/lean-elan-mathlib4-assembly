#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise the batch frontend, reference checks and Windows resource handling."""
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "windows"))
import batch_objects as batch
import rebuild_objects as rebuild
import private_check
from assembly_export import TRIPLE, Builder, ToolError
from rebuild_sdk import compile_lean, resource_failure


class Batches(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.root = Path(root.name).resolve()
        self.cc = self.root / "compiler path" / "clang.exe"
        self.cc.parent.mkdir()
        self.cc.touch()

    def test_frontend(self):
        for platform, triple in TRIPLE.items():
            argv = [str(self.cc), "-cc1", "-triple", triple, "-S", "-I", "a b", "-o", "code.s",
                    "-x", "c", "input.c"]

            def parse(arguments):
                line = " ".join(json.dumps(arg) for arg in arguments).encode()
                return batch.frontend_options(b"clang version\n " + line, self.cc, "-S", "code.s", platform)

            self.assertEqual(parse(argv), argv[1:7] + ["-x", "c"])
            for index in (1, 3, 4, 7, 8, 9, 10, 11):
                bad = argv.copy()
                bad[index] = "not-an-argument"
                with self.subTest(index=index, platform=platform), self.assertRaises(ValueError):
                    parse(bad)
            with self.assertRaises(ValueError):
                parse(argv + ["-o", "extra"])

    def test_target_header(self):
        dst = self.root / "target.h"
        for platform, flags in [("windows", []), ("linux", ["-include", "target.h"])]:
            batch.setup(self.root, SimpleNamespace(flags=flags, triple=TRIPLE[platform]))
            self.assertEqual(dst.exists(), platform == "linux")
        self.assertTrue(dst.read_bytes().endswith(b'#define LEAN_PLATFORM_TARGET "x86_64-unknown-linux-gnu"\n'))

    def test_disassembly(self):
        names = ["u000/code.o", "u001/code.o"]
        for platform, fmt in [("windows", "coff"), ("linux", "elf64")]:
            suffix = ":\tfile format " + fmt + "-x86-64\n"
            blocks = [("\n" + n + suffix + str(i) + "\n").encode() for i, n in enumerate(names)]
            result = list(batch.listings(b"".join(blocks), names, platform))
            self.assertEqual(result, [b.replace(n.encode(), b"code.o", 1) for b, n in zip(blocks, names)])
            for text in (blocks[0], blocks[1] + blocks[0], b"unexpected", b""):
                with self.assertRaises(ValueError):
                    list(batch.listings(text, names, platform))

    def test_limits_and_resume(self):
        for name, size in zip("abcdef", [1024, 8 << 20, 19, 9 << 20, 10, 8]):
            with (self.root / name).open("wb") as f:
                f.truncate(size)
        builder = SimpleNamespace(keys=list("abcdef"), c_file=lambda k: self.root / k,
                                  lookup=lambda k: self.root / (k + ".zip"))
        builder.lookup("b").touch()
        self.assertEqual(list(batch.groups(builder, 8)), [["a", "c"], ["d"], ["e", "f"]])
        self.assertEqual(list(batch.groups(builder, 1)), [[k] for k in "acdef"])

    def test_cache_payloads_even_if_nothing_compiled(self):
        expected = {"module": "A.B"}
        builder = SimpleNamespace(keys=["A/B"], inputs=Mock(return_value=(b"", expected)),
                                  read_cache=Mock(side_effect=ValueError("bad cached output")))
        with self.assertRaisesRegex(ValueError, "bad cached output"):
            rebuild.check_products(builder, {"A.B": {}})
        builder.read_cache.assert_called_once_with("A/B", expected)

    def test_private_input(self):
        name = "Mathlib/Example.olean.private"
        good = dict(other_differences=[name], files=2, counts={".olean.private": 2},
                    raw_identical={".olean.private": 1}, only_version_or_commit={})
        self.assertEqual(private_check.selected(good), [name])
        for path in ("../Outside.olean.private", "Foo.olean", "/Root.olean.private", "a\\b.olean.private"):
            with self.assertRaises(ValueError):
                private_check.selected(dict(good, other_differences=[path]))
        for change in (dict(files=3), dict(other_differences=[name, name]), dict(only_version_or_commit={"x": 1})):
            with self.assertRaises(ValueError):
                private_check.selected(dict(good, **change))

    def test_structural_comparison(self):
        ok = b"10 constants 8 theorems 0 different 0 types 0 values 0 rules\r\n"
        self.assertEqual(private_check.parse(ok), {"constants": 10, "theorems": 8})
        for key in (b"different", b"types", b"values", b"rules"):
            with self.assertRaises(ValueError):
                private_check.parse(ok.replace(b"0 " + key, b"1 " + key))
        with self.assertRaises(ValueError):
            private_check.parse(b"warning\n" + ok)

    def test_cross_target_reference(self):
        src = dict(package="p", lean_sha256="l", c_sha256="c", initializer="initialize_A")
        baseline = {"A": dict(src, object_sha256="win")}
        rebuild.check_sources(baseline, {"A": dict(src, object_sha256="linux")})
        for field in src:
            with self.assertRaises(ValueError):
                rebuild.check_sources(baseline, {"A": dict(src, **{field: "bad"})})
        with self.assertRaises(ValueError):
            rebuild.check_sources(baseline, {"B": src})

    def test_temporary_failures(self):
        for status in (0xc0000017, 0xc000012d, 0xc0000142):
            self.assertTrue(resource_failure(status, b""))
            self.assertTrue(resource_failure(status - (1 << 32), b""))
        self.assertTrue(resource_failure(1, b"runtime: failed to allocate"))
        self.assertTrue(resource_failure(1, b"std::bad_alloc"))
        self.assertFalse(resource_failure(1, b"invalid header"))
        self.assertFalse(resource_failure(0xc0000005, b""))

    def test_failed_process_start(self):
        busy = OSError("commit limit")
        busy.winerror = 1455
        reply = SimpleNamespace(returncode=0, stdout=b"", stderr=b"")
        args = SimpleNamespace(reserve_mib=0, timeout=300)
        with patch("rebuild_sdk.subprocess.run", side_effect=[busy, reply]) as task, \
                patch("rebuild_sdk.time.sleep") as pause, \
                patch("rebuild_sdk.subprocess.BELOW_NORMAL_PRIORITY_CLASS", 0, create=True), \
                patch("rebuild_sdk.subprocess.CREATE_NO_WINDOW", 0, create=True):
            compile_lean(args, self.root, "Example", ["lean"], {})
            self.assertEqual((task.call_count, pause.call_count), (2, 1))
        builder = object.__new__(rebuild.Regenerated)
        builder.reserve_mib = 0
        with patch.object(Builder, "run", side_effect=[busy, b"ok"]), patch("rebuild_sdk.time.sleep"):
            self.assertEqual(builder.run(self.root, self.cc), b"ok")
        with patch.object(Builder, "run", side_effect=FileNotFoundError("missing")) as task:
            with self.assertRaises(FileNotFoundError):
                builder.run(self.root, self.cc)
            task.assert_called_once()

    def test_retry_limits(self):
        builder = object.__new__(rebuild.Regenerated)
        builder.reserve_mib = 999

        def failure(status):
            return ToolError("clang", SimpleNamespace(returncode=status, stderr=b""))

        busy, invalid = failure(0xc000012d), failure(1)
        for outcomes, attempts, error in (([busy, b"ok"], 2, False), ([invalid], 1, True),
                                          ([busy, busy, busy, b"unexpected"], 3, True)):
            with patch.object(Builder, "run", side_effect=outcomes) as run, \
                    patch.object(rebuild, "wait_memory") as memory, patch.object(rebuild.time, "sleep") as pause:
                if error:
                    with self.assertRaises(ToolError):
                        builder.run(self.root, self.cc)
                else:
                    self.assertEqual(builder.run(self.root, self.cc), b"ok")
                self.assertEqual((run.call_count, memory.call_count, pause.call_count),
                                 (attempts, attempts, attempts - 1))


if __name__ == "__main__":
    unittest.main()
