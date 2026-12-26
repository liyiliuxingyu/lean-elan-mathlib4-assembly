#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise source-only recovery. No installed Lean or assembler needed."""
from concurrent.futures import ThreadPoolExecutor
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import warnings
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / name) for name in ("tools", "windows", "linux")]
import assembly_only as asm
import assemble_portable as portable
import assembly_suite as win
import preassemble as fast
import runtime_bundle as linux
from assembly_export import AS_FLAGS, TRIPLE, canonical, digest

SMALL = dict(sdk=6, packages=1, mathlib=1)
PAYLOAD = b"\x64\x86"+bytes(50)
SHA = digest(PAYLOAD)


def inventory():
    content, code, programs = {}, {}, {}
    rows = []
    groups = {k: {k: v} for k, v in SMALL.items()}
    names = ["Init", *sorted(asm.PROGRAMS), "Batteries", "Mathlib"]
    for i, name in enumerate(names):
        kind = "mathlib" if name == "Mathlib" else "packages" if name == "Batteries" else "sdk"
        member = "m%06d.o" % (i if not i else i-len(asm.PROGRAMS))
        if name in asm.PROGRAMS:
            member = "programs/" + name + ".o"
            programs[member] = SHA
        init = "initialize_" + name
        deps = "" if i == 0 else "initialize_Batteries" if name == "Mathlib" else "initialize_Init"
        rows.append([name, kind, kind, member, init, SHA, deps])
        key = asm.source(name)
        content[key] = (".intel_syntax noprefix\n" + init + ":\nret\n").encode()
        code[key] = digest(content[key])
    licenses = {}
    for k in groups:
        name = "LICENSES/" + k + "/source/LICENSE"
        content[name] = b"test"
        licenses[name] = digest(content[name])
    table = "".join("\t".join(row)+"\n" for row in [asm.FIELDS, *rows]).encode()
    content["MODULES.tsv"] = table
    meta = dict(platform="windows", schema=1, target=TRIPLE["windows"], modules_sha256=digest(table),
                archive_sha256=SHA, programs=programs, members=3, counts=groups, closure=dict(Init=1, Mathlib=3))
    content["NATIVE.json"] = canonical(meta)
    content["ASSEMBLY.json"] = canonical(dict(schema=1, native=digest(content["NATIVE.json"]),
                                               assembler=AS_FLAGS, licenses=licenses, sources=code))
    return content, rows


def archive(files, duplicate=False):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as z:
        for name, data in files.items():
            z.writestr(name, data)
        if duplicate:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                z.writestr("src/Mathlib.s", b"another file")
    return zipfile.ZipFile(stream)


class Assembly(unittest.TestCase):
    def setUp(self):
        replacement = patch.object(asm, "COUNTS", SMALL)
        replacement.start()
        self.addCleanup(replacement.stop)

    def test_inventory_and_programs(self):
        files, rows = inventory()
        with archive(files) as z:
            meta, actual, spec = asm.catalog(z)
            self.assertEqual(rows, actual)
            self.assertEqual(len(meta["programs"]), 5)
            for row in actual:
                self.assertEqual(asm.checked_source(z, spec, row), files[asm.source(row[0])])

    def test_unexpected_files_and_metadata(self):
        files, _ = inventory()
        for name in ("NATIVE.json", "MODULES.tsv", "LICENSES/sdk/source/LICENSE"):
            with archive({**files, name: files[name]+b" "}) as z, self.assertRaises(ValueError):
                asm.catalog(z)
        bad = dict(files)
        del bad["src/Init.s"]
        for modified in (bad, {**files, "src/Init.o": PAYLOAD}, {**files, "../x.s": b"bad"}):
            with archive(modified) as z, self.assertRaises(ValueError):
                asm.catalog(z)
        with archive(files, True) as z, self.assertRaises(ValueError):
            asm.catalog(z)

    def test_unsafe_names(self):
        for name in ("", "a..b", "/x", "x\\z", "x/.z", "src/x.s", "c:x", "x.\n", ".Init"):
            with self.assertRaises(ValueError):
                asm.source(name)
        for part in ("con", "LPT1", "..", "a/b", "a\\b", "sample:other", ""):
            with self.assertRaises(ValueError):
                asm.notice("LICENSES/sdk/" + part + "/LICENSE")

    def test_bad_table(self):
        files, rows = inventory()
        meta = json.loads(files["NATIVE.json"])
        for i, j, s in [(0, 3, "m000001.o"), (1, 3, "../wrong.o"), (1, 4, "initialize_Init"),
                        (0, 5, "0"), (0, 6, "initialize_X"), (7, 6, ""), (7, 0, "init")]:
            data = [r.copy() for r in rows]
            data[i][j] = s
            t = "".join("\t".join(r)+"\n" for r in [asm.FIELDS, *data]).encode()
            with self.subTest(field=(i, j)), self.assertRaises(ValueError):
                asm.rows_for({**meta, "modules_sha256": digest(t)}, t)

    def test_cache_hit_rechecks_source_and_object(self):
        files, rows = inventory()
        with TemporaryDirectory() as td, patch.object(asm, "run", return_value=PAYLOAD) as tool:
            root = Path(td).resolve()
            cache = root/"cache"
            cache.mkdir()

            def build():
                with archive(files) as z:
                    meta, _, spec = asm.catalog(z)
                    return asm.assemble(z, spec, meta, rows[0], None, root, cache)

            self.assertEqual(build(), (PAYLOAD, False))
            self.assertEqual(build(), (PAYLOAD, True))
            saved = files["src/Init.s"]
            files["src/Init.s"] += b"# changed\n"
            with self.assertRaisesRegex(ValueError, "changed assembly"):
                build()
            files["src/Init.s"] = saved
            item = cache / SHA[:2] / (SHA+".o")
            item.write_bytes(b"damaged")
            with self.assertRaisesRegex(ValueError, "damaged"):
                build()
            with self.assertRaisesRegex(ValueError, "damaged"):
                asm.cache_object(item, PAYLOAD, SHA, "Init")
            self.assertEqual(item.read_bytes(), b"damaged")
            tool.assert_called_once()

    def test_verified_cache_never_falls_back(self):
        files, rows = inventory()
        with archive(files) as z, TemporaryDirectory() as td, patch.object(asm, "run") as clang:
            root = Path(td).resolve()
            meta, _, spec = asm.catalog(z)
            for cache in (None, root):
                with self.assertRaisesRegex(ValueError, "missing verified object"):
                    asm.assemble(z, spec, meta, rows[0], None, root, cache, cache_only=True)
            item = root / SHA[:2] / (SHA + ".o")
            item.write_bytes(PAYLOAD)
            self.assertEqual(asm.assemble(z, spec, meta, rows[0], None, root, root, cache_only=True),
                             (PAYLOAD, True))
            clang.assert_not_called()

    def test_portable_assembler_receipt(self):
        files, rows = inventory()
        meta = json.loads(files["NATIVE.json"])
        spec = json.loads(files["ASSEMBLY.json"])
        host = "windows" if sys.platform == "win32" else "linux"
        meta.update(platform=host, target=TRIPLE[host])
        files["NATIVE.json"] = canonical(meta)
        spec["native"] = digest(files["NATIVE.json"])
        size = sum(len(files[k]) for k in spec["sources"])
        spec["recovery"] = dict(objects=len(rows), assembly_bytes=size)
        files["ASSEMBLY.json"] = canonical(spec)
        with TemporaryDirectory() as td, patch.object(portable, "assemble", return_value=PAYLOAD) as exe:
            root = Path(td).resolve()
            source = root / "archive.zip"
            with zipfile.ZipFile(source, "x") as z:
                for key, value in files.items():
                    z.writestr(key, value)
            binary = root / "tools" / "assembler"
            binary.parent.mkdir()
            binary.write_bytes(b"mock")
            args = SimpleNamespace(archive=source, exe=binary, jobs=2, reserve_mib=0,
                                   sha256=digest(source.read_bytes()), cache=root / "cache")
            portable.build(args)
            self.assertEqual(exe.call_count, len(rows))
            report = json.loads((args.cache / "ASSEMBLED.json").read_bytes())
            self.assertEqual(report["objects"], len(rows))
            self.assertEqual(report["object_bytes"], len(rows) * len(PAYLOAD))
            with self.assertRaises(FileExistsError):
                portable.build(args)
            args.cache = root / "incomplete"
            exe.return_value = PAYLOAD + b"!"
            with self.assertRaisesRegex(RuntimeError, "assembled object differs"):
                portable.build(args)
            self.assertFalse((args.cache / "ASSEMBLED.json").exists())
            self.assertFalse(list(args.cache.rglob("*.o")))

    def test_parallel_writers(self):
        with TemporaryDirectory() as td:
            item = Path(td) / "same.o"
            with self.assertRaises(ValueError):
                asm.cache_object(item, b"bad", SHA, "bad")
            self.assertFalse(item.exists())
            with ThreadPoolExecutor(4) as pool:
                list(pool.map(lambda i: asm.cache_object(item, PAYLOAD, SHA, str(i)), range(12)))
            self.assertEqual(asm.cached_object(item, SHA, "Init"), PAYLOAD)
            self.assertEqual(list(Path(td).iterdir()), [item])

    def test_wrong_object_does_not_enter_cache(self):
        files, rows = inventory()
        with archive(files) as z, TemporaryDirectory() as td, patch.object(asm, "run", return_value=PAYLOAD+b"x"):
            root = Path(td).resolve()
            meta, _, spec = asm.catalog(z)
            with self.assertRaisesRegex(ValueError, "object differs"):
                asm.assemble(z, spec, meta, rows[0], None, root, root)
            self.assertFalse(list(root.rglob("*.o")))

    def test_order_and_worker_error(self):
        self.assertEqual(list(asm.ordered(range(100), 3, lambda n: n*n)), [n*n for n in range(100)])
        with self.assertRaises(ZeroDivisionError):
            list(asm.ordered(range(10), 2, lambda n: 1/(n-3)))

    def test_module_preamble(self):
        syntax = b"\t.intel_syntax noprefix\n"
        raw = syntax + fast.SOURCE_NAME + b"ret\n"
        self.assertEqual(fast.inline_source(raw, "linux"), syntax+b"ret\n")
        win32 = fast.COFF_MARKER + raw
        self.assertEqual(fast.inline_source(win32.replace(b"\n", b"\r\n"), "windows"), syntax+b"ret\n")
        for platform, text in (("windows", raw), ("linux", win32), ("linux", raw+fast.SOURCE_NAME),
                               ("windows", win32+b"@feat.00 = 1\n"), ("linux", syntax)):
            with self.assertRaises(ValueError):
                fast.inline_source(text, platform)

    def test_incomplete_runtime(self):
        with self.assertRaises(ValueError):
            win.plan({}, {}, {"schema": 1, "links": {}})
        self.assertEqual(set(win.GROUPS.values()), {"lean", *asm.PROGRAMS, "Everything", "Solver", "ReplayModules"})
        self.assertEqual(len(win.EXTRAS), 5)
        with self.assertRaises(ValueError):
            linux.source_files_for({"config": {"schema": 100}, "units": {}})


if __name__ == "__main__":
    unittest.main()
