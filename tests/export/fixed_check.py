#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Both object formats, using independently generated text, objects and GNU indexes."""
import json
from pathlib import Path
import sys
import tempfile

from pack_check import check, check_elan, check_images, run
from pack_fixture import canonical, digest, expected, fixture
from image_fixture import reference
import elf_fixture
import object_fixture


def contents(folder):
    return {f.relative_to(folder).as_posix(): f.read_bytes()
            for f in folder.rglob("*") if f.is_file()}


def verify(exe, base, platform, typed=False, field_text=None):
    def library(count):
        files, lib = fixture(platform, count)
        return {"libLeanAsm.a": lib, "NATIVE.json": files["NATIVE.json"],
                "MODULES.tsv": files["MODULES.tsv"]}

    for n in (1, 2):
        src = base / ("原库 " + str(n))
        text = base / ("汇编 " + str(n))
        out = base / ("重组 " + str(n))
        original = library(n)
        src.mkdir()
        for k, v in original.items():
            (src / k).write_bytes(v)
        run(exe, "--export", src, text)
        snapshot = contents(text)
        coff = platform == "windows"
        obj = object_fixture if coff else elf_fixture
        want = {k: v for k, v in original.items() if k != "libLeanAsm.a"}
        records = {}
        for i, symbol in enumerate([b"demo", b"demq"][:n]):
            raw = obj.sample().replace(b"demo", symbol)
            name = f"src/Demo.Unit{i}.s"
            if field_text:
                want[name] = field_text(raw)
            else:
                want[name] = reference(raw, coff, typed).replace(b"demo", symbol)
            records[name] = digest(want[name])
        kind = "field64" if field_text else "reloc64" if typed else "image64"
        tag = "LeanAsm."+kind+".v1"
        catalog = dict(format=tag, native=digest(want["NATIVE.json"]), files=records)
        want["ASSEMBLY.json"] = (json.dumps(catalog, indent=2) + "\n").encode()
        check(snapshot == want, platform, n)
        report = expected(original["libLeanAsm.a"])
        check(run(exe, "--check", text).stdout == report)
        check(run(exe, text, out).stdout.startswith(report))
        check(contents(out) == original)
        again = base / ("重导 " + str(n))
        run(exe, "--export", out, again)
        check(contents(again) == snapshot)
        run(exe, "--export", src, text, fail=True)
        run(exe, "--export", src, src, fail=True)
        run(exe, text, out, fail=True)
        run(exe, text, text, fail=True)
        check(contents(src) == contents(out) == original and contents(text) == snapshot)

    errors = []
    dest = base / "no output"

    def reject(changes, reason=None):
        for key, content in changes.items():
            (text / key).write_bytes(content)
        run(exe, "--check", text, fail=True)
        r = run(exe, text, dest, fail=True)
        check(not dest.exists() and (reason is None or reason in r.stderr), r)
        for key in changes:
            (text / key).write_bytes(snapshot[key])
        errors.append(sorted(changes))

    def metadata(table, fields):
        meta = json.loads(original["NATIVE.json"])
        meta.update(modules_sha256=digest(table))
        meta.update(fields)
        return canonical(meta)

    def altered(table=original["MODULES.tsv"], **fields):
        meta = metadata(table, fields)
        key = "ASSEMBLY.json"
        return {"NATIVE.json": meta, "MODULES.tsv": table,
                key: snapshot[key].replace(catalog["native"].encode(), digest(meta).encode())}

    c = snapshot["ASSEMBLY.json"]
    line = c.splitlines(keepends=True)[4]
    for raw in [c[1:], c.replace(b"v1", b"v2"), c.replace(line, line + line),
                c.replace(b"src/Demo.Unit1.s", b"src/Unused.s"), c[:-1]]:
        reject({"ASSEMBLY.json": raw})
    for k in ["NATIVE.json", "MODULES.tsv", "src/Demo.Unit0.s"]:
        reject({k: snapshot[k] + b"\n"})
    key = "src/Demo.Unit0.s"
    raw = snapshot[key]
    for changed in [raw[:-1], raw.replace(b"\tje\t", b"\tjne\t"), raw.replace(b".code ", b".data ")]:
        check(changed != raw)
        reject({key: changed, "ASSEMBLY.json": c.replace(digest(raw).encode(), digest(changed).encode())})
    if typed or field_text:
        # Same reconstructed binary, different text. Even a matching
        # ASSEMBLY.json digest cannot authorize a noncanonical listing.
        for changed in [raw.replace(b"\t# item\n", b"\t# name\n", 1),
                        raw.replace(b"\t# fixup ", b"\t# other ", 1),
                        raw.replace(b"\t# .text", b"\t# .data", 1),
                        raw.replace(b"\t.reloc 0000000", b"\t.reloc 0000001", 1)]:
            check(changed != raw)
            reject({key: changed, "ASSEMBLY.json": c.replace(digest(raw).encode(), digest(changed).encode())})
        reject({"ASSEMBLY.json": c.replace(kind.encode(), b"image64")})
        if field_text:
            for old in [b".reloc64", b".table64", b".image64"]:
                changed = raw.replace(b".field64", old, 1)
                check(changed != raw)
                reject({key: changed, "ASSEMBLY.json":
                        c.replace(digest(raw).encode(), digest(changed).encode())})
            reject({"ASSEMBLY.json": c.replace(b"field64", b"reloc64")})
    for field, value in [("schema", 2), ("members", 3), ("target", "other"), ("platform", "other"),
                         ("archive_sha256", "0" * 64)]:
        reject(altered(**{field: value}))
    opposite = json.loads(fixture("linux" if coff else "windows")[0]["NATIVE.json"])
    reject(altered(platform=opposite["platform"], target=opposite["target"]))
    table = original["MODULES.tsv"]
    for a, b in [(b"Demo.Unit0", b"../Outside"), (b"Demo.Unit0", b"Demo..Alpha"),
                 (b"Demo.Unit0", b"Demo\\Unit0"), (b"m000000.o", b"m000001.o"),
                 (b"m000001.o", b"m000000.o"), (b"Demo.Unit1", b"Demo.Unit0")]:
        reject(altered(table.replace(a, b)))
    reject(altered(table.replace(b"\tdemo\t", b"\twrong\t")), b"initializer")
    reject(altered(table[:-1]))

    lib = original["libLeanAsm.a"]
    off = 68 + int(lib[56:66])
    cases = [b"X" + lib[1:], lib[:67], lib[:-1], lib + b"\n",
             lib[:56] + b"a" + lib[57:], lib[:66] + b"?" + lib[67:],
             lib[:68] + b"\xff" * 4 + lib[72:], lib[:off] + b"n" + lib[off + 1:],
             lib[:off + 48] + b"9999999999" + lib[off + 58:],
             lib[:-1] + bytes([lib[-1] ^ 1])]
    for i, changed in enumerate(cases):
        out = base / f"partial {i}"
        (src / "libLeanAsm.a").write_bytes(changed)
        (src / "NATIVE.json").write_bytes(metadata(table, dict(archive_sha256=digest(changed))))
        run(exe, "--export", src, out, fail=True)
        check(not (out / "ASSEMBLY.json").exists())

    # A trusted size and count do not vouch for individual index entries.
    # Reconstruction computes its own offsets and refuses this archive.
    swapped = lib[:72] + lib[76:80] + lib[72:76] + lib[80:]
    check(swapped != lib)
    (src / "libLeanAsm.a").write_bytes(swapped)
    (src / "NATIVE.json").write_bytes(metadata(table, dict(archive_sha256=digest(swapped))))
    bad = base / "wrong symbol index"
    run(exe, "--export", src, bad)
    run(exe, "--check", bad, fail=True)
    result = run(exe, bad, dest, fail=True)
    check(b"Archive SHA-256" in result.stderr and not dest.exists())
    check(contents(text) == snapshot and run(exe, "--check", text).stdout == report)
    print(platform, "two exact exports and reassemblies, no overwrites,",
          len(errors), "invalid source sets,", len(cases), "malformed archives, one swapped index rejected")


if __name__ == "__main__":
    app = Path(sys.argv[1]).resolve(strict=True)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        for target in ("windows", "linux"):
            (root / target).mkdir()
            verify(app, root / target, target)
        check_images(app, root)
        check_elan(app, root)
