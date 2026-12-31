#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independent typed-member, archive-directory, malformed record and file-preservation tests."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/"reloc"), str(HERE.parent/"export")]
from check import coff, elf
from verify import verify
from lean_link_sources_check import data_object, record, unit, vectors, vector_sample, require


def exercise(exe, tmp, *, field_mode=False):
    if field_mode:
        sys.path.insert(0, str(HERE.parent/"payload"))
        from verify_fields import fields
        from check_symbols import with_coff
    counts = Counter()

    def run(*args, rc=0):
        p = subprocess.run([exe, *args], cwd=tmp, stdin=subprocess.DEVNULL, capture_output=True,
                           timeout=120)
        require(p.returncode == rc, (args, p.returncode, p.stdout[-100:], p.stderr[-180:]))
        if rc:
            require(bool(p.stderr), "missing refusal")

    def dump(key, data):
        (tmp/(key+".o")).write_bytes(data)
        run("dump", key+".o", key+".s")
        text = (tmp/(key+".s")).read_bytes()
        if field_mode:
            fields(data, text)
            require(b"\t.hex " not in text and text.startswith(b".field64 "), "field text")
        else:
            verify(data, text)
        return text

    def rebuild(text, data, rc=0, size=None, pin=None, target="out.a"):
        source = tmp/"in.s"
        source.write_bytes(text)
        if size is None:
            size = f"{len(data):08x}"
        if pin is None:
            pin = sha256(data).hexdigest()
        output = tmp/target
        before = output.read_bytes() if output.exists() else None
        run("archive", size, pin, source.name, target, rc=rc)
        require(source.read_bytes() == text, "source altered")
        if not rc:
            require(before is None and output.read_bytes() == data, "wrong object/directory")
            counts["accepted"] += 1
        elif before is None:
            require(not output.exists(), "partial output")
            counts["usage" if rc == 2 else "rejected"] += 1
        else:
            require(output.read_bytes() == before, "occupied output changed")
            counts["preserved"] += 1

    run("--help")
    data = data_object()
    vec, _ = vector_sample()
    dt, vt = dump("data", data), dump("vec", vec)
    legacy = list(vectors())
    cases = []
    for i, (source, out) in enumerate(legacy):
        if i < 2:
            text = unit(out, (dt, vt)[i])
        else:
            start = source.index(b".member ")
            prefix = source[:start]
            old = record("a-long-member-name.obj", data, legacy[0][0].split(b"test.o\n", 1)[1][:-5])
            new = record("a-long-member-name.obj", data, dt)
            require(source[start:].count(old) == 2 and prefix.startswith(b".library "), i)
            text = source.replace(old, new)
        cases.append((text, out))
        rebuild(source, out, 1)

    if field_mode:
        # The historical minimal fixture has a blank COFF section auxiliary.
        # Keep it as a refusal and use fully described auxiliary records for the positives.
        (tmp/"blank.o").write_bytes(coff())
        run("dump", "blank.o", "unexpected.s", rc=1)
        require(not (tmp/"unexpected.s").exists(), "invalid auxiliary accepted")
        counts["invalid_auxiliary"] += 1
        code_objects = (with_coff(), with_coff(65536))
    else:
        code_objects = (coff(), coff(overflow=65536))
    for i, raw in enumerate(code_objects):
        cases.append((unit(raw, dump("code"+str(i), raw)), raw))
    for i, (source, obj) in enumerate(cases):
        target = f"comparison {i}.obj"
        rebuild(source, obj, target=target)
        rebuild(source, obj, 1, target=target)
        rebuild(source, obj, 1, size=f"{len(obj)-1:08x}")
        rebuild(source, obj, 1, size=f"{len(obj)+1:08x}")
        rebuild(source, obj, 1, pin="0"*64)

    # Each changed section trace and symbol note would generate the same bytes
    # if the enclosing archive skipped the canonical second pass.
    src, obj = cases[4]
    for old, new in [(b".reloc 00000001", b".reloc 00000002"), (b"# beta", b"# Beta"),
                     (b"# fixup ", b"# Fixup "), (b".field64 COFF" if field_mode else b".reloc64 COFF", b".image64 COFF"),
                     (b".member ", b".membeR "), (b".end\n", b".bad\n")]:
        require(old in src, old)
        rebuild(src.replace(old, new, 1), obj, 1)
    if field_mode:
        for tag in (b".reloc64", b".table64", b".typed64"):
            rebuild(src.replace(b".field64", tag, 1), obj, 1)
        body, raw = cases[0]
        require(b"\t.payload " in body, "data section")
        rebuild(body.replace(b"\t.payload ", b"\t.payloaD ", 1), raw, 1)
    foreign = elf()
    rebuild(unit(foreign, dump("elf", foreign)), foreign, 1)
    for i in (2, 3):
        src, obj = cases[i]
        for val in (src[:14]+b"00000000"+src[22:], src[:-1], src+b"\n",
                    src.replace(b".member ", b".member x", 1)):
            rebuild(val, obj, 1)
    src, obj = cases[2]
    for old, new in [(b".import ", b".imporT "), (b"0005 ", b"0002 "),
                     (b"0100 ", b"00x0 "), (b"Zed\t", b"Zed ")]:
        require(old in src, old)
        rebuild(src.replace(old, new, 1), obj, 1)
    for value in ("", "100", "00000013", "0000001A", "04000001", "ffffffff", "000000fff"):
        rebuild(src, obj, 2, size=value)
    for value in ("", "0"*63, "A"*64, "0"*65, "0"*63+"z"):
        rebuild(src, obj, 2, pin=value)
    require(not (tmp/"out.a").exists(), "unexpected final file")
    print("PASS archive samples", dict(counts))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("tool", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as td:
        exercise(args.tool.resolve(strict=True), Path(td))
