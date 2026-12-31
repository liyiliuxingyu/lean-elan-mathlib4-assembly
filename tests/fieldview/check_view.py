#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare native x64 listing output with independent bytes from each object."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import sys

from project import project, records, require

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests/payload"))
from check_fields import function_table, group_table, with_coff, with_elf, elf, sample
from table_stream import encode


def run_suite(app, folder):
    def run(*args, rc=0):
        p = subprocess.run([app, *args], cwd=folder, stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=180)
        require(p.returncode == rc, (args, p.returncode, p.stderr[:180]))
        return p.stdout

    require(b"list-all" in run("--help"), "usage")
    raw = [function_table()[0], group_table(17)[0], group_table(14)[0],
           group_table(0x6fff4c03)[0], with_coff(), with_elf(), with_coff(sel=0),
           elf(), elf(code=[], data=[]), sample(b"debug data"*1000, [(9992, 2, 1, 0)])]
    for host in ("Windows", "Linux"):
        source = ROOT / "tests/fieldlink/branch" / host / "Main.s"
        copy = folder / (host+".s")
        copy.write_bytes(source.read_bytes().replace(b"\r\n", b"\n"))
        run("build", copy.name, host+".o")
        raw.append((folder / (host+".o")).read_bytes())
    expected = []
    for i, item in enumerate(raw):
        name = str(i)
        obj, src, view = name+".o", name+".s", name+".txt"
        (folder/obj).write_bytes(item)
        run("dump", obj, src)
        run("list", obj, view)
        result, stats = project(item, (folder/src).read_bytes())
        require(result == (folder/view).read_bytes(), name)
        if i >= len(raw)-2:
            require(stats["instructions"] and stats["fixups"], "missing code or fixups")
        expected.append(result)
        run("list", obj, view, rc=1)
        require(result == (folder/view).read_bytes(), "occupied path changed")
        run("build", view, name+".out", rc=1)
        require(not (folder/(name+".out")).exists(), "listing accepted as assembly")
    encoded = encode("objects", raw)
    (folder/"Objects.dat").write_bytes(encoded)
    run("list-all", "Objects.dat", "Out.dat")
    stream = (folder/"Out.dat").read_bytes()
    require(list(records(stream)) == expected, "batch and single views differ")
    run("list-all", "Objects.dat", "Out.dat", rc=1)
    require(stream == (folder/"Out.dat").read_bytes(), "overwrote batch")
    for i, data in enumerate([encoded[:-1], encoded+b"x", stream, b"", encode("objects", raw+[b"bad"])]):
        name = "bad"+str(i)
        (folder/name).write_bytes(data)
        run("list-all", name, "bad-result", rc=1)
        require(not (folder/"bad-result").exists(), "partial batch")
    for data in (b"", stream[:16], stream[:-1], stream+b"x", encoded):
        try:
            list(records(data))
        except ValueError:
            continue
        raise ValueError("accepted an invalid view frame")
    for args in [("list",), ("list-all", "a"), ("list", "a", "b", "c")]:
        run(*args, rc=2)
    run("list", "bad4", "invalid", rc=1)
    require(not (folder/"invalid").exists(), "invalid object")
    print("PASS field views", len(raw), "single and batch, occupied outputs, invalid objects and framing")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("tool", type=Path)
    args = cli.parse_args()
    with TemporaryDirectory() as tmp:
        run_suite(args.tool.resolve(strict=True), Path(tmp))
