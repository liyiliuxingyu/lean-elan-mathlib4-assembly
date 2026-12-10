#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Offline regression checks for the closure coordinator."""

import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("closure", Path(__file__).with_name("cache-closure.py"))
closure = importlib.util.module_from_spec(spec)
spec.loader.exec_module(closure)


class ClosureTests(unittest.TestCase):
    def test_unique_and_ordered(self):
        graph = {"Top": ["L", "R"], "L": ["B", "Core"], "R": ["B", "Core"], "B": []}
        loaded = []

        def load(key):
            loaded.append(key)
            return graph[key]

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "Core").touch()
            selected, core = closure.select(["Top", "L", "Top"], graph, root, load)
        self.assertCountEqual(loaded, graph)
        self.assertCountEqual(selected, graph)
        positions = {key: index for index, key in enumerate(selected)}
        for key, children in graph.items():
            for child in children:
                if child in graph:
                    self.assertLess(positions[child], positions[key])
        self.assertEqual(core, {"Core"})

    def test_missing_and_cycle(self):
        for graph, error in [({"A": ["B"], "B": ["A"]}, "import cycle"),
                             ({"A": ["B"]}, "missing from cache manifests and toolchain")]:
            with tempfile.TemporaryDirectory() as temp, self.assertRaisesRegex(ValueError, error):
                closure.select(["A"], graph, Path(temp), graph.__getitem__)

    def test_reader_format(self):
        with patch("subprocess.check_output", return_value=b"import\tA.olean\nruntime-only\tB.C/D.olean\n"):
            self.assertEqual(list(closure.imports("reader", "archive")), ["A.olean", "B.C/D.olean"])
        for output in [b"import\tA.olean", b"import\t../A.olean\n", b"import\t/A.olean\n",
                       b"bogus\tA.olean\n", b"import\tA.olean\textra\n"]:
            with patch("subprocess.check_output", return_value=output), self.assertRaises(ValueError):
                list(closure.imports("reader", "archive"))

    def test_snapshot_is_pinned(self):
        with tempfile.TemporaryDirectory() as temp:
            original, checked, bad = [Path(temp) / name for name in ("source", "checked", "bad")]
            original.write_bytes(b"abc")
            digest = hashlib.sha256(b"abc").hexdigest()
            closure.snapshot(original, checked, digest)
            original.write_bytes(b"def")
            self.assertEqual(checked.read_bytes(), b"abc")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                closure.snapshot(original, bad, digest)


if __name__ == "__main__":
    unittest.main()
