#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test complete header and string reconstruction and framed streams."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from struct import pack, unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_tables import tables, require
from check_symbols import with_coff, with_elf, change
from compressed import sample
from check import elf

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"tools"))
from table_stream import encode, decode


def check(tool, root):
    totals = Counter()

    def run(*args, rc=0):
        test = subprocess.run([tool, *args], cwd=root, stdin=subprocess.DEVNULL,
                              capture_output=True, timeout=180)
        require(test.returncode == rc, (args, test.returncode, test.stderr[:160]))
        if rc == 0 and args[0] != "--help":
            require(b"PASS - verified" in test.stdout, args)

    def reject(data, mode):
        src, dst = root/"bad data", root/"rejected"
        src.write_bytes(data)
        run(mode, src, dst, rc=1)
        require(not dst.exists() and src.read_bytes() == data, mode)
        totals["rejected_"+mode] += 1

    def test(data, mode, inverse):
        n = totals["accepted"]
        p, q, r = [root/f"{k} {n}" for k in ("source", "text", "new")]
        p.write_bytes(data)
        run(mode, p, q)
        saved = q.read_bytes()
        run(inverse, q, r)
        if mode == "dump":
            run("check", p, q)
            tables(data, saved)
        for command in ((mode, p, q), (inverse, q, r)):
            run(*command, rc=1)
            totals["occupied"] += 1
        require(saved == q.read_bytes() and data == p.read_bytes() == r.read_bytes(), n)
        totals["accepted"] += 1
        return saved

    run("--help")
    c = change(with_coff(), 20, "8s", b"/4")
    e = with_elf()
    sym, n = unpack_from("<II", c, 8)
    names = sym+18*n
    documents = [c, e, with_coff(sel=0), elf(), elf(code=[], data=[]),
                 sample(b"debug data"*1000, [(9992, 2, 1, 0)]), with_coff(65536)]
    # A single string byte can affect several references and section names.
    edit = c.replace(b"_suffix_name\0", b"_suffix_namE\0")
    require(sum(a != b for a, b in zip(edit, c)) == 1, "edit")
    documents.append(edit)
    texts = [test(v, "dump", "build") for v in documents]
    t, u = texts[:2]
    require(b"=/4\t# _suffix_name" in t and b"# suffix_name\n" in t and
            b'.str 00000004 "_suffix_name"' in t, "names")
    require(t.count(b"suffix_name") >= 4 and
            t.replace(b"suffix_name", b"suffix_namE") == texts[-1], "derived names")
    run("check", root/"source 0", root/"text 7", rc=1)
    totals["mismatch"] += 1
    for at, fmt, value in [
        (0, "H", 0), (2, "H", 0), (2, "H", 65535), (8, "I", 0), (12, "I", n+1),
        (16, "H", 3), (18, "H", 0xffff), (20, "8s", b""), (20, "8s", b"/-1"),
        (20, "8s", b"/3"), (20, "8s", b"/9999999"), (20, "8s", b".a\0b"),
        (28, "I", 1), (32, "I", 1), (48, "I", 10), (54, "H", 10),
        (names, "I", 3), (names+5, "B", 1), (names+4, "B", 34),
        (names+4, "B", 35), (names+4, "B", 92), (names+4, "B", 128),
        (len(c)-1, "B", 65),
    ]:
        reject(change(c, at, fmt, value), "dump")
    tab, = unpack_from("<Q", e, 40)
    strings, = unpack_from("<Q", e, tab+4*64+24)
    for at, fmt, value in [
        (0, "I", 0), (4, "B", 1), (7, "B", 1), (8, "Q", 1), (16, "H", 2),
        (18, "H", 183), (20, "I", 2), (24, "Q", 16), (32, "Q", 64),
        (40, "Q", 0), (52, "H", 63), (56, "H", 1), (58, "H", 1),
        (60, "H", 65535), (62, "H", 2), (tab, "I", 3),
        (tab+64+16, "Q", 1), (tab+64+40, "I", 7), (tab+64+48, "Q", 3),
        (tab+128, "I", 0xffffffff), (strings, "B", 65), (strings+1, "B", 9),
    ]:
        reject(change(e, at, fmt, value), "dump")

    for text, pairs in [
        (t, [(b".coff64", b".elf64"), (b".coffsec", b".elfsec"),
             (b".coffsec 00000001", b".coffsec 00000002"), (b"=/4", b"=/3"),
             (b"# _suffix_name", b"# Wrong"), (b".strsize ", b".strsize  "),
             (b'.str 00000004 "', b'.str 00000005 "'),
             (b'"_suffix_name"', b'"_suffix_namE"'), (b"\\x7f", b"\\x7e"),
             (b'"_suffix_name"', b'_suffix_name'), (b"00000000\t.coff64", b"00000001\t.coff64")]),
        (u, [(b".elf64 ", b".elf32 "), (b".elfsec 00000000", b".elfsec 00000001"),
             (b".elfsec ", b".elfsec  "), (b".elfsec ", b".coffsec "),
             (b'.str 00000000 ""', b'.str 00000000 "X"'),
             (b'.str 00000000 ""', b'.str 00000000 '), (b'# <null>', b'# null'),
             (b'".rodata"', b'".rodAta"')]),
    ]:
        for a, b in pairs+[(b".table64", b".typed64"), (b".str ", b".str\t")]:
            require(a in text, a)
            reject(text.replace(a, b, 1), "build")
        for k in (0, 3, 7, 12, 13, 14, 15, 16):
            reject(text[:text.index(b"\t.str ")+1+k]+b"\n", "build")

    frames = encode("objects", documents)
    packed = encode("text", texts)
    require(test(frames, "dump-all", "build-all") == packed, "forward")
    require(test(packed, "build-all", "dump-all") == frames, "reverse")
    require(decode("objects", frames) == documents and decode("text", packed) == texts, "order")
    for mode, source, kind in [("dump-all", frames, "objects"), ("build-all", packed, "text")]:
        for data in [
            b"", source[:8], source[:16], source[:19], source[:-1], source+b"\0",
            change(source, 0, "I", 0), change(source, 8, "I", 0),
            change(source, 8, "I", 8193), change(source, 8, "I", 1),
            change(source, 12, "I", 1), change(source, 16, "I", 0),
            change(source, 16, "I", 0xffffffff),
        ]:
            reject(data, mode)
            try:
                decode(kind, data)
            except ValueError:
                pass
            else:
                raise ValueError("framing reader accepted invalid input")
    reject(frames, "build-all")
    reject(packed, "dump-all")
    reject(encode("objects", [e, c, b"bad"]), "dump-all")
    reject(encode("text", [u, t, t.replace(b"# suffix_name", b"# WRONG")]), "build-all")
    for args in [(), ("dump-all",), ("check", "a"), ("dump-all", "a", "b", "c"),
                 ("build-all", "a"), ("unknown", "a", "b")]:
        run(*args, rc=2)
        totals["usage"] += 1
    return dict(totals)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("tool", type=Path)
    args = p.parse_args()
    with TemporaryDirectory() as folder:
        print("PASS table cases", check(args.tool.resolve(strict=True), Path(folder)))
