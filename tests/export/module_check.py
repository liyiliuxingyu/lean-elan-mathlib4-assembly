#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test the assembly module reader against independently decoded ZIP records."""
import argparse
from hashlib import sha256
import io
from pathlib import Path
import subprocess
import tempfile
import zipfile

import module_sample as sample
from module_catalog import Stream
from pick_module import FILES, INDEX

OK = b"MATCH - all three SHA-256 digests verified.\n"
ALL = b"MATCH - all 36383 files verified (SHA-256).\n"
EXAMPLE = b"MATCH - all 4 files verified (SHA-256).\n"
SAVED = b"Wrote Code.s, Module.o and Listing.txt to a new folder.\n"
DEMO = b"Demo.Unit\tm000000\t7\t2\n"
PROBLEM = b"Unsupported ZIP, checksum mismatch, invalid arguments, missing module or I/O error.\n"


def need(ok, *detail):
    if not ok:
        raise ValueError(detail)


def changed(raw, n, data=None):
    if data is None:
        data = bytes([raw[n] ^ 1])
    return raw[:n] + data + raw[n+len(data):]


def broken(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        entries = z.infolist()
        files = [(e.filename, z.read(e)) for e in entries]
        obj = entries[1]
        local = obj.header_offset
        directory = z.start_dir
        cd = directory + 46 + len(entries[0].filename)
    payload = local + 30 + len(obj.filename)
    trailer = payload + obj.compress_size
    end = len(data)-22
    need(data[cd:cd+4] == b"PK\x01\x02" and data[trailer:trailer+4] == b"PK\x07\x08", "fixture")
    yield "empty", b""
    yield "short", data[:97]
    yield "tail", data+b"X"
    yield "cut", data[:-1]
    for pos in [end, end+4, end+6, end+8, end+10, end+12, end+16, end+20,
                cd, cd+8, cd+10, cd+16, cd+20, cd+24, cd+28, cd+30, cd+32,
                cd+34, cd+42, cd+46, local, local+4, local+6, local+8, local+14,
                local+18, local+22, local+26, local+28, local+30, payload, trailer,
                trailer+4, trailer+8, trailer+12]:
        yield "offset "+str(pos), changed(data, pos)
    for pos in [end+12, end+16, cd+42, cd+20, cd+24]:
        yield "size "+str(pos), changed(data, pos, b"\xff"*4)
    yield "crc", changed(changed(data, cd+16), trailer+4)
    yield "inflate bound", changed(changed(data, cd+24, b"\x01\0\0\0"), trailer+12, b"\x01\0\0\0")
    # These have valid size and CRC fields after recompression.
    for idx in range(4):
        dest = io.BytesIO()
        with zipfile.ZipFile(Stream(dest), "w") as z:
            for j, (name, value) in enumerate(files):
                v = changed(value, 0) if idx == j else value
                z.writestr(zipfile.ZipInfo(name), v, compress_type=zipfile.ZIP_DEFLATED)
        yield "sha"+str(idx), dest.getvalue()
    name = files[1][0].encode()
    need(len(files[0][0]) == len(name), "fixture paths")
    yield "duplicate", changed(data, directory+46, name)
    yield "path", data.replace(name, b"../"+name[3:])


def check_files(parent, values):
    expected = {name: value for (_, name), value in zip(FILES, values, strict=True)}
    need(set(expected) == {p.name for p in parent.iterdir()}, parent)
    for name, data in expected.items():
        need((parent/name).read_bytes() == data, name)


def check(tool, sandbox, full, complete):
    calls = 0

    def run(*argv, fail=False):
        nonlocal calls
        timeout = 43200 if complete and argv[:1] == ("--verify-all",) else 1800
        p = subprocess.run([tool, *argv], cwd=sandbox, capture_output=True, timeout=timeout)
        calls += 1
        if fail:
            need(p.returncode == 1 and not p.stdout and p.stderr == PROBLEM, "bad input", argv,
                 p.returncode, p.stdout[:120], p.stderr[:160])
        else:
            need(not p.returncode and not p.stderr, argv, p.returncode, p.stderr[:160])
        return p.stdout

    usage = run("--help")
    need(b"--extract INPUT.zip MODULE NEW_FOLDER" in usage and b"--verify-all INPUT.zip" in usage, "usage")
    listing = (sample.ROOT/"tests/export/Demo-ELF.txt").read_text(encoding="ascii").encode("ascii")
    src = sandbox/"示例 ! & # (103).zip"
    dest = sandbox/"目标 ! & # (103)"
    for level in (0, 3, 9):
        data, _ = sample.make(listing, level)
        src.write_bytes(data)
        need(run("--verify", src, "m000000") == DEMO+OK, level)
        need(run("--verify-all", src) == EXAMPLE, "demo", level)
    need(run("--find", src, "M000") == DEMO, "ID search")
    need(run("--find", src, "mo.UNiT") == DEMO, "module search")
    for argv in [[], ["--verify-all"], ["--verify-all", src, "Demo.Unit"], ["--verify-alL", src],
                 ["--verify-all", "absent.zip"], ["--extract"], ["--find", src, ""], ["--findX", src, "Demo"],
                 ["--find", src, "空"], ["--verify", src, "m00000"], ["--verify", src, "demo.unit"],
                 ["--verify", src, "Demo.Unit", dest], ["--verify", src, "a"*1024],
                 ["--verify", "absent.zip", "m000000"], ["--extract", src, "../", dest],
                 ["--extract", src, "Demo.Unit"]]:
        run(*argv, fail=True)
    need(not dest.exists(), "unexpected output")
    need(run("--extract", src, "Demo.Unit", dest) == DEMO+OK+SAVED, "extract")
    expect = [sample.SOURCE, sample.sample(), listing]
    check_files(dest, expect)
    run("--extract", src, "m000000", dest, fail=True)
    check_files(dest, expect)
    bad = sandbox/"must not exist"
    invalid = 0
    for label, corrupt in broken(data):
        src.write_bytes(corrupt)
        try:
            run("--extract", src, "m000000", bad, fail=True)
            run("--verify-all", src, fail=True)
        except ValueError as exc:
            raise ValueError(label) from exc
        need(not bad.exists(), label, "corrupt data created output")
        invalid += 1
    # The central directory order is not part of any checksum.
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        ordered = [(e.filename, z.read(e)) for e in reversed(z.infolist())]
    with src.open("wb") as dest_zip, zipfile.ZipFile(Stream(dest_zip), "w") as z:
        for name, payload in ordered:
            z.writestr(zipfile.ZipInfo(name), payload, compress_type=zipfile.ZIP_DEFLATED)
    need(run("--verify-all", src) == EXAMPLE, "different directory order")
    need(run("--verify", src, "Demo.Unit") == DEMO+OK, "reordered lookup")
    print(f"Native module sample: {calls} commands, {invalid} corrupt ZIPs, no overwrite", flush=True)
    for name, folder in full:
        verify_full(name, folder, run, sandbox)
        if complete:
            path = folder/f"LeanAsm-Modules-{name}-x64.zip"
            need(run("--verify-all", path) == ALL, name, "all files")
            print(f"{name}: all 36383 files verified", flush=True)


def verify_full(name, folder, run, sandbox):
    prefix = "LeanAsm-Modules-"+name+"-x64"
    path = folder/(prefix+".zip")
    with zipfile.ZipFile(path) as z:
        raw = z.read(prefix+"/INDEX.tsv")
        need(sha256(raw).hexdigest() == INDEX[name], name, "index")
        rows = [r.split(b"\t") for r in raw.splitlines()[1:]]
        need(len(rows) == 12120, len(rows))

        def stem(r):
            return r[-1].rsplit(b"/", 1)[-1]

        def row(r):
            return b"\t".join([r[0], stem(r), r[9], r[10]])+b"\n"

        found = set()
        for text in (b"m0", b"LeAn", b"LaKe", b"Mathlib.Data.UInt"):
            needle = text.lower()
            subset = [r for r in rows if needle in r[0].lower() or needle in stem(r).lower()]
            expected = b"".join(map(row, subset))
            need(expected and run("--find", path, text.decode()) == expected, name, text)
            found.update(r[0] for r in subset)
        need(len(found) == len(rows), name, "search coverage")
        for key in (b"Mathlib.Data.UInt", b"m007978", b"m012114", b"Leanc", b"m000000"):
            r, = (r for r in rows if key in (r[0], stem(r)))
            output = sandbox/(name+"-"+key.decode())
            expected = [z.read(prefix+"/"+r[-1].decode()+ext) for ext, _ in FILES]
            need(run("--extract", path, key.decode(), output) == row(r)+OK+SAVED, name, key)
            check_files(output, expected)
        print(f"{name} index: {len(found)} matches, 5 extractions verified", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", type=Path)
    parser.add_argument("--scratch", type=Path)
    parser.add_argument("--catalogs", type=Path, help="directory with both stage 102 ZIPs")
    parser.add_argument("--complete", action="store_true", help="also verify every file inside each ZIP")
    args = parser.parse_args()
    if args.complete and not args.catalogs:
        parser.error("--complete requires --catalogs")
    extra = [(k, args.catalogs.resolve()) for k in INDEX] if args.catalogs else []
    with tempfile.TemporaryDirectory(dir=args.scratch) as td:
        check(args.tool.resolve(strict=True), Path(td).resolve(), extra, args.complete)


if __name__ == "__main__":
    main()
