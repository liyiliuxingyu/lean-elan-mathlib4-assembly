#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Cross-check fieldpack and fieldlib with both formats on either native host."""
from argparse import ArgumentParser
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

TEST = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TEST/k) for k in ("export", "payload", "libraries")]
from fixed_check import check, contents, run, verify
from check_library import exercise
from verify_fields import fields
from pack_fixture import digest, image_fixture
from elan_fixture import write


def verify_profiles(packer, reader, work):
    def text(raw):
        folder = work/"test"
        with TemporaryDirectory(dir=folder) as tmp:
            src, asm = Path(tmp)/"unit.o", Path(tmp)/"unit.s"
            src.write_bytes(raw)
            run(reader, "dump", src, asm)
            data = asm.read_bytes()
            fields(raw, data)
            run(reader, "check", src, asm)
            check(b"\t.hex " not in data)
            return data

    (work/"test").mkdir()
    check(b"lean-fieldpack" in run(packer, "--help").stdout)
    check(b"lean-fieldlib" in run(reader, "--help").stdout)
    for platform in ("windows", "linux"):
        root = work/platform
        root.mkdir()
        verify(packer, root, platform, field_text=text)
        source = root/"member source"
        source.mkdir()
        old, archive = image_fixture(platform, typed=True)
        listing = old["MEMBERS.tsv"]
        records = [r.split("\t") for r in listing.decode().splitlines()]
        check(len(records) == 2)
        # Derive each object from the independent GNU archive, skipping its symbol table.
        pos = 8
        for i in range(3):
            n = int(archive[pos+48:pos+58])
            header = archive[pos:pos+16].decode().strip().rstrip("/")
            obj = archive[pos+60:pos+60+n]
            pos += 60+n+(n & 1)
            if i:
                name, h = records[i-1]
                check(header == name and digest(obj) == h)
                (source/(name[:-1]+"s")).write_bytes(text(obj))
        check(pos == len(archive))
        (source/"MEMBERS.tsv").write_bytes(listing)
        saved = contents(source)
        out = root/"rebuilt archive"
        run(packer, "--archive", source, out)
        run(packer, "--archive", source, out, fail=True)
        check((out/"libImages.a").read_bytes() == archive and contents(source) == saved)
        bad = root/"failed"
        key = "u015.s"
        valid = saved[key]
        for changed in (old[key], valid[:-1], valid.replace(b"# fixup ", b"# other ", 1)):
            check(changed != valid)
            (source/key).write_bytes(changed)
            run(packer, "--archive", source, bad, fail=True)
            check(not bad.exists())
        (source/key).write_bytes(valid)
        check(contents(source) == saved)
    legacy = work/"old Elan"
    write(legacy)
    invalid = work/"Elan result"
    run(packer, "--elan", legacy, invalid, fail=True)
    run(packer, "--check-elan", legacy, fail=True)
    check(not invalid.exists())
    print("PASS field module archives, mixed input refusals, prior Elan plan refused")


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("packer", type=Path)
    ap.add_argument("library", type=Path)
    args = ap.parse_args()
    packer, reader = (p.resolve(strict=True) for p in (args.packer, args.library))
    with TemporaryDirectory() as tmp:
        exercise(reader, Path(tmp), field_mode=True)
    with TemporaryDirectory() as tmp:
        verify_profiles(packer, reader, Path(tmp))
