#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise the archive checks or verify a complete trusted Windows solver build."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "windows"))
import solver_archive as solver
import cadical_source as src
from link_assembly import canonical, digest, require, hash_path, TRIPLE_WIN
from offline import PROGRAMS

EXPECTED = b"UNSAT SAT SAT UNSAT\n"


def check_link(folder, program, spec, solver_id, native_id=None):
    record = json.loads((folder / "LINK.json").read_bytes())
    require(record["target"] == TRIPLE_WIN and record["executable"] == program and
            record.get("solver_build_sha256") == solver_id and
            record["runtime"]["libcadical.a"] == spec["files"][solver.NAME],
            "solver library or build differs for " + program)
    require(record["linked"] >= record["required"] > 0 and
            (native_id is None or record["archive_sha256"] == native_id), "mixed Lean builds")
    needed = {program, "LINKED.tsv", "IMPORTS.txt", "utf8.o"}
    require(needed <= record["files"].keys(), "missing link outputs")
    for name, checksum in record["files"].items():
        file = (folder / name).resolve(strict=True)
        require(file.parent == folder and hash_path(file) == checksum, "changed link output " + name)
    return record


def inspect(root, links):
    spec = solver.verify(root)
    solver_id = hash_path(root / "SOLVER.json")
    outputs, archive = {}, None
    for key, program in {**PROGRAMS, "replayc": "ReplayModules.exe", "solver": "Solver.exe"}.items():
        folder = (links / key).resolve(strict=True)
        original = json.loads((folder / "LINK.json").read_bytes())["executable"]
        # LakeMain.exe becomes lake.exe only when the kit is assembled.
        expected = "LakeMain.exe" if key == "lake" else program
        require(original.casefold() == expected.casefold(), "unexpected driver " + original)
        record = check_link(folder, original, spec, solver_id, archive)
        archive = record["archive_sha256"]
        outputs[key] = dict(executable=original, sha256=record["files"][original],
                            required=record["required"], linked=record["linked"])
    binary = links / "solver/Solver.exe"
    require(hash_path(links / "solver/Solver.lean") == hash_path(HERE / "Solver.lean"),
            "wrong solver test source")
    with tempfile.TemporaryDirectory(dir=links.parent) as td:
        env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC")}
        env.update(PATH=str(Path(env["SystemRoot"]) / "System32"), HOME=td, USERPROFILE=td,
                   TEMP=td, TMP=td, LEAN_NUM_THREADS="1")
        result = subprocess.run([binary], cwd=td, env=env, stdin=subprocess.DEVNULL,
                                capture_output=True, timeout=900)
        require(result.returncode == 0 and result.stdout.replace(b"\r\n", b"\n") == EXPECTED and
                not result.stderr, "solver smoke test failed")
    units = spec["units"]
    return dict(schema=1, target=TRIPLE_WIN, revision=src.REV, version="3.0.1",
                tarball=src.CADICAL_SHA256, clang=spec["clang"], files=spec["files"],
                solver_manifest=solver_id, lean_archive=archive,
                members=len(units), comparisons=sum(u["direct_sha256"] == u["hashes"]["code.o"]
                                                    for u in units.values()),
                unindexed={"src/logging.cpp": solver.EMPTY_LOG}, programs=outputs,
                handlers=sum(v["handlers"] for v in units.values()),
                jumps=sum(v["jumps"] for v in units.values()), output=EXPECTED.strip().decode())


class TestSolver(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "test native Windows batch comparison")
    def test_batch_solver_output(self):
        # A correct output ends in a single LF. Exercise the actual command
        # from both wrappers with a correct, altered, oversized and short file.
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "examples").mkdir()
            (root / "examples/Solver.expected").write_bytes(EXPECTED)
            report = root / "Test-1"
            report.mkdir()
            system = Path(os.environ["SystemRoot"]) / "System32"
            for name in ("Offline-Test.cmd", "Builder-Test.cmd"):
                script = (HERE.parents[1] / "windows" / name).read_text(encoding="utf-8")
                command, = [line for line in script.splitlines() if "Solver.expected" in line]
                lines = ["@echo off", "set RUN=Test-1", "set report=Test-1", command,
                         "exit /b 0", ":failed", "exit /b 1"]
                (root / "check.cmd").write_bytes(("\r\n".join(lines) + "\r\n").encode())
                for content in (EXPECTED, EXPECTED.replace(b"UNSAT", b"FALSE"), EXPECTED + b"\n",
                                EXPECTED[:-1], b""):
                    (report / "Solver.txt").write_bytes(content)
                    p = subprocess.run([system / "cmd.exe", "/d", "/c", "check.cmd"], cwd=root,
                                       env={**os.environ, "PATH": str(system)}, capture_output=True,
                                       stdin=subprocess.DEVNULL, timeout=90)
                    self.assertEqual(p.returncode, int(content != EXPECTED), (name, content, p.stderr))

    def test_pinned_source(self):
        with self.assertRaises(ValueError):
            src.source_files(b"unverified")
        items = [f"src/s{i}.cpp" for i in range(91)] + ["src/kitten.c"]
        files = dict.fromkeys(items + ["src/cadical.cpp", "src/mobical.cpp", "src/lib.hpp"])
        self.assertEqual(src.library_units(files), sorted(items))
        for wrong in [items[1:], items + ["src/example.c"], [*items[:-1], "src/other.c"]]:
            with self.assertRaises(ValueError):
                src.library_units(wrong)

    def test_options(self):
        self.assertIn("-DNUNLOCKED", solver.flags("src/file.cpp"))
        self.assertIn(solver.DATE, solver.flags("src/version.cpp"))
        self.assertNotIn(solver.DATE, solver.flags("src/solver.cpp"))
        self.assertNotIn("-std=c++20", solver.flags("src/kitten.c"))

    def test_tampering(self):
        name = "src/empty.cpp"
        data = dict.fromkeys(solver.FILES, b"")
        entry = dict(source=name, options=solver.flags(name),
                     hashes={k: digest(b"") for k in data})
        for key in data:
            with self.assertRaisesRegex(ValueError, "changed outputs"):
                solver.check_unit(name, entry, {**data, key: b"!"})

    def test_mixed_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve()
            files = dict.fromkeys(("program.exe", "LINKED.tsv", "IMPORTS.txt", "utf8.o"), digest(b"test"))
            for k in files:
                (folder / k).write_bytes(b"test")
            row = dict(target=TRIPLE_WIN, executable="program.exe", solver_build_sha256="build",
                       runtime={solver.NAME: "solver"}, linked=2, required=1, archive_sha256="Lean", files=files)
            (folder / "LINK.json").write_bytes(canonical(row))
            spec = {"files": {solver.NAME: "solver"}}
            check_link(folder, "program.exe", spec, "build", "Lean")
            for key, val in [("solver_build_sha256", "other"), ("runtime", {solver.NAME: "stale"}),
                             ("archive_sha256", "wrong"), ("required", 3), ("executable", "bad.exe")]:
                (folder / "LINK.json").write_bytes(canonical({**row, key: val}))
                with self.assertRaises(ValueError):
                    check_link(folder, "program.exe", spec, "build", "Lean")
            (folder / "LINK.json").write_bytes(canonical(row))
            (folder / "utf8.o").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "changed link output"):
                check_link(folder, "program.exe", spec, "build", "Lean")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        unittest.main()
    else:
        p = argparse.ArgumentParser(description=__doc__)
        for name in ("solver", "build", "out"):
            p.add_argument("--" + name, required=True, type=Path)
        args = p.parse_args()
        result = inspect(args.solver.resolve(strict=True), args.build.resolve(strict=True))
        with args.out.open("xb") as f:
            f.write(canonical(result))
        print("Verified", len(result["programs"]), "links and solver output", result["output"])
