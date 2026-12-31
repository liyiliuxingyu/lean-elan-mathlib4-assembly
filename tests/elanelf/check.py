#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the Elan-specific x64 profile and native GNU archive writer."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from struct import pack
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"tools"))
sys.path.insert(0, str(ROOT/"tests/fieldview"))
from elan_elf import assemble, plan, require
from project import project


def unit(code, rows=(), osabi=0, symbols=True):
    """Construct a small ELF independently, including exact x64 instruction boundaries."""
    names = b"\0.text\0.symtab\0.strtab\0.rela.text\0alpha\0"
    body = bytearray(64)
    headers = [bytes(64)]

    def section(name, kind, flags, data, link=0, info=0, align=8, size=0):
        body.extend(bytes(-len(body) % align))
        headers.append(pack("<IIQQQQIIQQ", names.index(name), kind, flags, 0, len(body),
                            len(data), link, info, align, size))
        body.extend(data)

    section(b".text", 1, 6, code)
    section(b".strtab", 3, 0, names, align=1)
    if symbols:
        sym = bytes(24)+pack("<IBBHQQ", names.index(b"alpha"), 0x10, 0, 0, 0, 0)
        section(b".symtab", 2, 0, sym, 2, 1, 8, 24)
    if rows:
        data = b"".join(pack("<QQq", pos, (1 << 32) | kind, -4) for pos, kind in rows)
        section(b".rela.text", 4, 0, data, 3, 1, 8, 24)
    body[:64] = pack("<16sHHIQQQIHHHHHH", b"\x7fELF\x02\x01\x01"+bytes([osabi]), 1,
                     62, 1, 0, 0, len(body), 0, 64, 0, 0, 64, len(headers), 2)
    return bytes(body)+b"".join(headers)


def cases(view, arch, root):
    rejected = []

    def invoke(*args, rc=0):
        p = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True,
                           cwd=root, timeout=120)
        require(p.returncode == rc, (args, rc, p.returncode, p.stdout[:160], p.stderr[:160]))
        if rc:
            rejected.append(args)
        return p.stdout

    def put(name, data):
        with (root/name).open("xb") as f:
            f.write(data)
        return name

    def absent():
        require(not (root/"unwanted").exists(), "partial output")

    require(b"lean-elan-view" in invoke(view, "--help"), "usage")
    # One listing row per CPU instruction. F0 and 66 48 must stay with their bodies.
    expected = ["f048ff00", "f0490fb14e28", "6648ff1500000000", "64807b0800",
                "c4637916f101", "c4e2f1a9c2", "4892", "488b0500000000",
                "488b0d00000000", "c3"]
    code = b"".join(bytes.fromhex(x) for x in expected)
    rows = [(14, 41), (len(code)-12, 9), (len(code)-5, 22)]
    raw = [unit(code, rows, 3), unit(b"\xc3"), unit(b"", symbols=False)]
    for i, obj in enumerate(raw):
        s, o, v, new = [str(i)+t for t in (".s", ".o", ".txt", ".new")]
        put(o, obj)
        invoke(view, "dump", o, s)
        invoke(view, "list", o, v)
        invoke(view, "build", s, new)
        invoke(view, "check", new, s)
        src = (root/s).read_bytes()
        text = (root/v).read_bytes()
        require(obj == (root/new).read_bytes() and b".hex" not in src, o)
        require(project(obj, src)[0] == text, v)
        if not i:
            require(b".elfgnu " in src, s)
            require([line.split(b"\t")[1].decode() for line in text.splitlines()
                     if not line.startswith(b"#")] == expected, text)
            for term in (b"lock\tinc", b"lock\tcmpxchg", b"data16 rex64\tcall", b"GOTPCRELX ",
                         b"GOTTPOFF ", b"GOTPCREL ", b"vfmadd213sd", b"vpextrd"):
                require(term in text, term)
            invoke(view, "build", s, o, rc=1)
            require((root/o).read_bytes() == obj, o)

    for i, data in enumerate([unit(b"\xf0"), unit(b"\xf0\xff\xc0"), unit(b"\xf0\x90"),
                              unit(b"\xf0\x83\x38\x00"), unit(code, rows, 2),
                              unit(b"\x90", symbols=False), unit(b"\xc3", [(0, 41)]),
                              unit(code, [(14, 40)]), raw[0][:-1]]):
        invoke(view, "dump", put(f"x{i}.o", data), "unwanted", rc=1)
        absent()

    src = (root/"0.s").read_bytes()
    for i, (before, after) in enumerate([(b"lock\tinc\tqword ptr [rax]", b"lock\tinc\trax"),
                                         (b"lock\tinc", b"lock\tjmp"),
                                         (b"data16 rex64\tcall", b"data16 rex64\tjmp"),
                                         (b".elfgnu ", b".elfbad ")]):
        require(before in src, before)
        invoke(view, "build", put(f"x{i}.s", src.replace(before, after, 1)), "unwanted", rc=1)
        absent()

    # Check GNU's short/long boundary, duplicate owners, empty symbol index, odd sizes.
    names = [b"abcdefghijklm.o", b"abcdefghijklmn.o", b"empty.o"]
    keys = [(1, b"beta"), (0, b"alpha"), (1, b"beta")]
    ref = assemble(names, keys, raw)
    recipe, n = plan(ref, raw)
    require(n == 3 and b"// " in ref, "archive index")
    objects = ["0.o", "1.o", "2.o"]
    invoke(arch, put("index.s", recipe), "library.a", *objects)
    require((root/"library.a").read_bytes() == ref, "reference")
    invoke(arch, "index.s", "library.a", *objects, rc=1)
    require((root/"library.a").read_bytes() == ref, "occupied")
    ref2 = assemble([names[2]], [], [raw[2]])
    invoke(arch, put("none.s", plan(ref2, [raw[2]])[0]), "none.a", "2.o")
    require((root/"none.a").read_bytes() == ref2, "empty index")
    modified = [recipe[:-1], recipe+b"\n", recipe.replace(b"end\n", b"end\r\n"),
                recipe[:9]+b"0"*64+recipe[73:], recipe.replace(names[2], b".."),
                recipe.replace(names[2], b"."), recipe.replace(names[2], b"one/two"),
                recipe.replace(names[0], b"a"*256), recipe.replace(b"beta", b""),
                recipe.replace(b"beta", b"b eta"), recipe.replace(b"beta", b"a"*4097),
                recipe.replace(b"s 00000001", b"s 00000003"), recipe.replace(b"s 0", b"s g")]
    for i, data in enumerate(modified):
        require(data != recipe, i)
        invoke(arch, put(f"ar{i}.s", data), "unwanted", *objects, rc=1)
        absent()
    for bad in [objects[:2], objects[::-1], ["0.o", "0.s", "2.o"], ["0.o", "missing", "2.o"]]:
        invoke(arch, "index.s", "unwanted", *bad, rc=1)
        absent()
    print("PASS Elan ELF", len(raw), "objects", len(expected), "instructions",
          len(rows), "fixups, 2 GNU archives,", len(rejected), "refusals")


def link_cases(linker, root, layout=None, inputs=None):
    def run(*args, rc=0):
        p = subprocess.run([linker, *args], capture_output=True, cwd=root,
                           stdin=subprocess.DEVNULL, timeout=360)
        require(p.returncode == rc, (rc, p.returncode, p.stderr[:120]))
        return p.stdout

    require(b"lean-link-elan" in run("--help"), "usage")
    run(rc=2)
    run("missing", "partial", *(["0.o"]*172), rc=1)
    fake = root/"Broken.emap"
    fake.write_bytes(b"ELANPIE1"+bytes(2418684-8))
    run(fake, "partial", *(["0.o"]*172), rc=1)
    require(not (root/"partial").exists(), "output from fake layout")
    print("PASS Elan link usage, missing and unrecognized map refused")
    if layout is None:
        return
    # Positional keys are deliberately short to fit on a Windows command line.
    keys = (layout/"Inputs.txt").read_text(encoding="ascii").splitlines()
    require(len(keys) == 172 and all(len(x) == 4 and x[0] in "AL" and
                                     x[1:].isdigit() and x.isascii() for x in keys), "input IDs")
    objects = [inputs/k for k in keys]
    good, bad = root/"elan", root/"partial"
    plan = layout/"Elan.emap"
    digest = "4cb8ba6c87a7a55a1a5bac82484a1602cf0a6071612ddf3f06621a7381551c71"
    run(plan, good, *objects)
    run(plan, good, *objects, rc=1)
    require(sha256(good.read_bytes()).hexdigest() == digest, "output changed")
    broken = bytearray(plan.read_bytes())
    broken[-1] ^= 1
    fake.write_bytes(broken)
    run(fake, bad, *objects, rc=1)
    run(plan, bad, objects[1], objects[0], *objects[2:], rc=1)
    wrong = bytearray(objects[-1].read_bytes())
    wrong[-1] ^= 1
    altered = root/"wrong"
    altered.write_bytes(wrong)
    run(plan, bad, *objects[:-1], altered, rc=1)
    require(not bad.exists(), "published incomplete output")
    print("PASS Linux Elan, occupied path, changed layout, order and final input")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("view", type=Path)
    p.add_argument("archiver", type=Path)
    p.add_argument("linker", type=Path)
    p.add_argument("--layout", type=Path, help="Elan.emap and Inputs.txt")
    p.add_argument("--inputs", type=Path, help="rebuilt files named by their A### and L### keys")
    a = p.parse_args()
    if bool(a.layout) != bool(a.inputs):
        p.error("--layout and --inputs must be used together")
    with TemporaryDirectory() as tmp:
        cases(a.view.resolve(strict=True), a.archiver.resolve(strict=True), Path(tmp))
        link_cases(a.linker.resolve(strict=True), Path(tmp), a.layout and a.layout.resolve(strict=True),
                   a.inputs and a.inputs.resolve(strict=True))
