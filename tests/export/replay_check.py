#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fast positive and negative controls, no Lean installation needed."""
import copy
import io
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "windows"))
import combined
import compare_replay
import replay

HEADER = ("module\t" + "\t".join(replay.FIELDS) + "\n").encode()
BODY = b"Init.Prelude\t7\t1\t2\t4\t1\t0\n"
EXPECTED = {"Init.Prelude": ("LeanSDK", 7, 4)}


class Results(unittest.TestCase):
    def test_solver_binding(self):
        with tempfile.TemporaryDirectory() as td:
            kit = Path(td).resolve()
            (kit / "reports").mkdir()
            key = "reports/SOLVER.json"
            replay.record(kit / key, {"files": {"libcadical.a": "library"}})
            h = replay.sha(kit / key)
            manifest = {"files": {key: h}, "solver_build_sha256": h}
            link = {"runtime": {"libcadical.a": "library"}, "solver_build_sha256": h}
            replay.check_solver(kit, manifest, link)
            replay.check_solver(kit, {"files": {}}, {})
            for other in ({}, {**link, "solver_build_sha256": "other"},
                          {**link, "runtime": {"libcadical.a": "old"}}):
                with self.assertRaises(ValueError):
                    replay.check_solver(kit, manifest, other)
            (kit / key).write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "changed solver report"):
                replay.check_solver(kit, manifest, link)

    def test_counters(self):
        records = replay.parse(HEADER + BODY, EXPECTED)
        self.assertEqual(records["Init.Prelude"]["duplicates_rechecked"], 1)
        for damaged in [b"", HEADER, BODY, HEADER + BODY + BODY, HEADER + BODY[:-3],
                        HEADER + BODY.replace(b"Prelude", b"Other")]:
            with self.assertRaises(ValueError):
                replay.parse(damaged, EXPECTED)

    def test_bad_counts(self):
        for col, value in [(1, "8"), (2, "4"), (3, "7"), (4, "1"), (5, "5"), (6, "5"),
                           (3, "-1"), (3, "02.0"), (3, "\u0662")]:
            fields = BODY.decode().strip().split("\t")
            fields[col] = value
            with self.assertRaises(ValueError):
                replay.parse(HEADER + "\t".join(fields).encode(), EXPECTED)

    def test_overlap(self):
        a = replay.parse(HEADER + BODY, EXPECTED)
        b = copy.deepcopy(a)
        b["Init.Prelude"]["duplicates_rechecked"] = 2
        groups = {"A": (a, {}), "B": (b, {})}
        buf, libs, totals = replay.merge(groups, EXPECTED)
        self.assertEqual(len(buf.splitlines()), 2)
        self.assertEqual(totals["modules"], 1)
        self.assertEqual(libs["LeanSDK"]["theorems"], 4)
        self.assertNotIn("duplicates_rechecked", totals)
        with self.assertRaises(ValueError):
            replay.merge(groups, dict(EXPECTED, Missing=("mathlib", 0, 0)))
        b["Init.Prelude"]["axioms"] = 1
        with self.assertRaises(ValueError):
            replay.merge(groups, EXPECTED)

    def test_full_comparison(self):
        catalog = dict(EXPECTED)
        for roots in replay.ROOTS.values():
            for name in roots:
                catalog[name] = ("Other", 1, 0)

        def fixture(folder, different=False):
            folder.mkdir(exist_ok=True)
            sig = {"inventory": "catalog", "exe": folder.name}

            def case(key, roots):
                table = folder / (key + ".tsv")
                diag = folder / (key + ".log")
                body = BODY
                if different and key == "Leanc":
                    body = body.replace(b"\t1\t0\n", b"\t2\t0\n")
                control = key == "Controls"
                if not control:
                    body += b"".join(n.encode() + b"\t1\t0\t0\t0\t0\t0\n" for n in roots)
                table.write_bytes(HEADER + body)
                n = len(body.splitlines())
                diag.write_bytes((replay.CONTROL + b"\n" if control else b"") +
                                 f"Accepted {n} modules\n".encode())
                rows, data = replay.validate(table, diag, catalog, key, roots, sig)
                replay.record(folder / (key + ".json"), data)
                return rows, data

            _, controls = case("Controls", ("--self-test",))
            groups = {k: case(k, v) for k, v in replay.ROOTS.items()}
            buf, libs, totals = replay.merge(groups, catalog)
            coverage = folder / "COVERAGE.tsv"
            coverage.write_bytes(buf)
            replay.record(folder / "RESULT.json", dict(inputs=sig, controls=controls,
                          runs={k: pair[1] for k, pair in groups.items()}, libraries=libs,
                          totals=totals, coverage_sha256=replay.sha(coverage)))

        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a", Path(tmp) / "b"
            fixture(a)
            fixture(b)
            matched = compare_replay.compare([a, b], catalog, "catalog")
            self.assertEqual(len(matched["identical_files"]), 15)
            self.assertEqual(matched["totals"]["modules"], len(catalog))
            for folders, sha in [([a, a], "catalog"), ([a], "catalog"), ([a, b], "other")]:
                with self.assertRaises(ValueError):
                    compare_replay.compare(folders, catalog, sha)
            for name in ("RESULT.json", "Controls.json", "COVERAGE.tsv", "LeanIR.log", "Lake.tsv"):
                path = b / name
                saved = path.read_bytes()
                path.write_bytes(b"{}")
                with self.assertRaises((ValueError, KeyError)):
                    compare_replay.compare([a, b], catalog, "catalog")
                path.write_bytes(saved)
            # Equal merged totals cannot hide a change in the per-root proof count.
            fixture(b, different=True)
            with self.assertRaisesRegex(ValueError, "different replay output: Leanc.tsv"):
                compare_replay.compare([a, b], catalog, "catalog")

    def test_reuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            table, diag, report = (out / ("Controls." + ext) for ext in ("tsv", "log", "json"))
            table.write_bytes(HEADER + BODY)
            log = replay.CONTROL + b"\nAccepted 1 modules\n"
            diag.write_bytes(log)
            args = ("Controls", ("--self-test",))
            sig = {"kit": "example"}
            cfg = (out, None, None, EXPECTED, sig, 0)
            rows, hit = replay.validate(table, diag, EXPECTED, *args, sig)
            replay.record(report, hit)
            self.assertEqual(replay.run_case(*args, cfg), (rows, hit))
            with self.assertRaises(ValueError):
                replay.run_case(*args, (*cfg[:-2], {"kit": "changed"}, 0))
            diag.write_bytes(log.split(b"\n", 1)[1])
            with self.assertRaises(ValueError):
                replay.run_case(*args, cfg)
            diag.write_bytes(log)
            table.write_bytes(HEADER + BODY.replace(b"\t1\t0", b"\t2\t0"))
            with self.assertRaises(ValueError):
                replay.run_case(*args, cfg)

    def test_windows_archive(self):
        for name in ("", "/", "/absolute", "a//b", "../x", "x:stream", "C:/x", "a/.", "a/..",
                     "x\\b", "CoN", "x/NUL.txt", "x/abc.", "x/a ", "x/lpt1.txt", "x/\0"):
            with self.assertRaises(ValueError):
                combined.validate_name(name)
        combined.validate_name("K/数据 文件.tsv")
        with zipfile.ZipFile(io.BytesIO(), "w") as z:
            out = combined.Archive(z)
            out.add("A/sample.txt", io.BytesIO(b"hello"))
            with self.assertRaises(ValueError):
                out.add("a/Sample.TXT", io.BytesIO())
            with self.assertRaises(ValueError):
                out.add("A/test.txt", io.BytesIO(b"wrong"), "0" * 64)
            with self.assertRaises(ValueError):
                out.finish()

    def test_archive_contents(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "test.zip"
            with zipfile.ZipFile(p, "x") as z:
                out = combined.Archive(z)
                for n in sorted(combined.ESSENTIAL):
                    out.add(n, io.BytesIO(n.encode()))
                out.finish()
            combined.check(p, extract=Path(tmp) / "good")
            with zipfile.ZipFile(p, "a") as z:
                z.writestr(combined.FOLDER + "Extra.txt", b"unexpected")
            with self.assertRaises(ValueError):
                combined.check(p, extract=Path(tmp) / "bad")
            self.assertFalse((Path(tmp) / "bad").exists())


if __name__ == "__main__":
    unittest.main()
