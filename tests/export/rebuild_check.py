#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fast state, graph, packaging and comparison tests. No installed compiler needed."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "windows"))
import compare_modules
from rebuild_objects import check_product
from relinked_sdk import compare_shell
import offline
import rebuild_mathlib as libs
from rebuild_sdk import digest, record, schedule, stable


class Stage(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.tc, self.ml = self.root / "tc", self.root / "ml"
        self.graph = "1" * 64

        def source(folder, name, spec, extensions):
            (folder / "state").mkdir(parents=True)
            record(folder / "STAGE.json", spec)
            stub = folder / "lib/lean" / name.replace(".", "/")
            stub.parent.mkdir(parents=True, exist_ok=True)
            hashes = {".c": digest(b"C")}
            for ext in extensions:
                data = name.encode() + ext.encode()
                Path(str(stub) + ext).write_bytes(data)
                hashes[ext] = digest(data)
            stamp = dict(deps="a", hashes=hashes)
            record(folder / "state" / (name + ".json"), stamp)
            summary = dict(modules=1, matched_c=1, rebuilt=1, changed_c=[], failed={}, blocked=[],
                           build_root=digest(stable({name: digest(stable(stamp))})))
            record(folder / "RESULT.json", summary)
            return summary["build_root"]

        self.sdk = source(self.tc, "Init", dict(graph=self.graph, compiler=digest(b"lean")),
                          [".olean", ".ilean"])
        (self.tc / "bin").mkdir()
        (self.tc / "bin/lean.exe").write_bytes(b"lean")
        self.lib = source(self.ml, "Test.Main", dict(graph=self.graph, sdk=self.sdk,
                          widgets=libs.WIDGETS, options=libs.OPTIONS), libs.EXTENSIONS)

    def test_pack_sources(self):
        mock = ({"Init"}, {"Test.Main": "test"}, {"Test.Main": []}, self.graph)

        def select():
            with patch.object(libs, "read_graph", return_value=mock):
                return libs.rebuilt_inputs(self.tc, self.ml, self.root)

        origin, table = select()
        self.assertEqual(origin["sdk"], self.sdk)
        self.assertEqual(origin["libraries"], self.lib)
        rows = [("Init", "sdk", "lean4"), ("Test.Main", "packages", "test")]
        entries = dict(offline.module_files(rows, self.tc, self.ml, True))
        self.assertEqual(set(entries.values()), set(table))
        self.assertEqual(len(entries), 8)
        for name, source in entries.items():
            self.assertTrue(name.startswith("lib/lean/"))
            self.assertEqual(digest(source.read_bytes()), table[source])
        state = self.ml / "STAGE.json"
        spec = json.loads(state.read_bytes())
        for key in ("sdk", "graph", "widgets", "options"):
            record(state, dict(spec, **{key: "changed"}))
            with self.assertRaises(ValueError):
                select()
        record(state, spec)
        (self.tc / "bin/other.dll").write_bytes(b"extra")
        with self.assertRaises(ValueError):
            select()

    def test_cache_is_not_implicitly_trusted(self):
        def verify():
            libs.check_sdk(self.tc, {"Init"}, self.graph)
        verify()
        image = self.tc / "lib/lean/Init.olean"
        original = image.read_bytes()
        image.write_bytes(b"modified")
        with self.assertRaises(ValueError):
            verify()
        image.write_bytes(original)
        extra = image.with_suffix(".olean.private")
        extra.write_bytes(b"extra")
        with self.assertRaises(ValueError):
            verify()
        extra.unlink()
        verify()
        state = self.tc / "state/Init.json"
        meta = json.loads(state.read_bytes())
        record(state, dict(meta, deps="changed"))
        with self.assertRaises(ValueError):
            verify()
        record(state, meta)
        result = self.tc / "RESULT.json"
        meta = json.loads(result.read_bytes())
        for field in ("modules", "matched_c", "rebuilt", "failed", "blocked", "changed_c"):
            record(result, dict(meta, **{field: 0 if isinstance(meta[field], int) else ["Init"]}))
            with self.assertRaises(ValueError):
                verify()
        with self.assertRaises(ValueError):
            libs.completed_stage(self.tc, {"../Init"}, split=False, check_hashes=True)

    def test_header_only_is_separate(self):
        def data(version, body):
            return b"olean\x05\0" + version.ljust(33, b"\0") + b"1"*40 + body
        self.assertNotEqual(compare_modules.identity(data(b"A", b"payload")),
                            compare_modules.identity(data(b"B", b"payload")))
        with self.assertRaises(ValueError):
            compare_modules.identity(b"short")
        folder = self.tc / "lib/lean"
        reference = self.root / "reference"
        reference.mkdir()
        s = self.tc / "state/Init.json"
        state = json.loads(s.read_bytes())
        src = data(b"A", b"payload")
        (folder / "Init.olean").write_bytes(src)
        state["hashes"][".olean"] = digest(src)
        record(s, state)
        result = self.tc / "RESULT.json"
        meta = json.loads(result.read_bytes())
        record(result, dict(meta, build_root=digest(stable({"Init": digest(stable(state))}))))
        (reference / "Init.ilean").write_bytes((folder / "Init.ilean").read_bytes())
        (reference / "Init.olean").write_bytes(data(b"B", b"payload"))
        report = compare_modules.compare(self.tc, reference)
        self.assertEqual(report["only_version_or_commit"], {".olean": 1})
        self.assertEqual(report["raw_identical"], {".ilean": 1})
        (reference / "Init.olean").write_bytes(data(b"B", b"different"))
        self.assertEqual(compare_modules.compare(self.tc, reference)["other_differences"],
                         ["Init.olean"])

    def test_existing_archive_cannot_mask_different_products(self):
        row = dict(module="Init", initializer="initialize_Init", lean_sha256="l", c_sha256="c",
                   direct_sha256="o", object_sha256="o", object_bytes="2",
                   assembly_bytes="3", assembly_sha256="s", disassembly_bytes="4",
                   disassembly_sha256="d")
        meta = dict(module="Init", init="initialize_Init", lean_sha256="l", c_sha256="c",
                    direct_sha256="o", files={".o": [2, "o"], ".s": [3, "s"],
                                              ".disasm.txt": [4, "d"]})
        check_product(meta, row)
        for key in row:
            with self.subTest(key=key), self.assertRaises(ValueError):
                check_product(meta, dict(row, **{key: "42"}))

    def test_second_generation_links(self):
        dirs = [self.root / name for name in ("first", "second")]
        cfg = dict(executable="lean.exe", roots=["Lean"], archive_sha256="a",
                   linked=2701, required=2701, files={"lean.exe": digest(b"A")})
        for path in dirs:
            path.mkdir()
            record(path / "LINK.json", cfg)
            (path / "lean.exe").write_bytes(b"A")
        self.assertEqual(compare_shell(*dirs, "a", False)[1], digest(b"A"))
        for args in ((dirs[0], dirs[0], "a", False), (*dirs, "a", True), (*dirs, "b", False)):
            with self.assertRaises(ValueError):
                compare_shell(*args)
        (dirs[1] / "lean.exe").write_bytes(b"B")
        with self.assertRaises(ValueError):
            compare_shell(*dirs, "a", False)

    def test_dependency_blocking(self):
        graph = {"Base": [], "A": ["Base"], "B": ["Base"], "Top": ["A", "B"]}
        want = {m: digest(m.encode()) for m in graph}
        args = SimpleNamespace(jobs=2)
        seen = {}

        def compile_one(name, deps):
            self.assertEqual(set(graph[name]), set(deps))
            self.assertTrue(all(seen.get(k) == h for k, h in deps.items()))
            if name == "A":
                raise ValueError("intentional test failure")
            stamp = {"hashes": {".c": want[name]}}
            seen[name] = digest(stable(stamp))
            return stamp, name == "Base"

        with self.assertRaises(ValueError):
            schedule(args, self.root, graph, want, compile_one, time.monotonic())
        summary = json.loads((self.root / "RESULT.json").read_bytes())
        self.assertEqual(summary["blocked"], ["Top"])
        self.assertEqual(set(summary["failed"]), {"A"})
        self.assertEqual(summary["resumed"], 1)
        self.assertEqual(summary["matched_c"], 2)
        with self.assertRaises(ValueError):
            schedule(args, self.root, {"X": ["Y"]}, {"X": "hash"}, compile_one, time.monotonic())


if __name__ == "__main__":
    unittest.main()
