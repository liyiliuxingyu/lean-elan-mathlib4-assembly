#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independent COFF offset checks and Win64 smoke tests for LeanInspect."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from struct import unpack_from
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "windows"))
from object_fixture import CODE, SOURCE, sample  # noqa: E402


def require(test, reason):
    if not test:
        raise ValueError(reason)


def digest(blob):
    return sha256(blob).hexdigest()


def normalized(obj):
    require(len(obj) > 20 and obj[:2] == b"\x64\x86", "not AMD64 COFF")
    return obj[:4] + bytes(4) + obj[8:]


def check_listing(obj, source, listing):
    """Check every annotated byte and relocation against the original COFF."""
    machine, count, _, table, symbols, optional, _ = unpack_from("<HHIIIHH", obj)
    require((machine, optional) == (0x8664, 0), "unexpected COFF header")
    strings = table + symbols * 18

    def target(index):
        require(index < symbols, "invalid relocation symbol")
        name, _, section, _, _, aux = unpack_from("<8sIhHBB", obj, table + 18 * index)
        if aux:
            return f".Lsec{section}".encode()
        if name[:4] != bytes(4):
            return name.rstrip(b"\0")
        offset = strings + unpack_from("<I", name, 4)[0]
        return obj[offset:obj.index(b"\0", offset)]

    expected_code = {}
    refs = []
    for n in range(1, count + 1):
        size, raw, rel, _, number, _, flags = unpack_from("<IIIIHHI", obj, 20 + 40 * (n - 1) + 16)
        if n > 3 and flags & 0x20:
            expected_code[n] = (raw, size)
        for i in range(number):
            offset, index, kind = unpack_from("<IIH", obj, rel + 10 * i)
            label = {1: b"ADDR64", 3: b"ADDR32NB", 4: b"REL32"}[kind]
            refs.append((n, offset, raw + offset, label, index, target(index)))

    lines = listing.splitlines(keepends=True)
    require(b"coff-x86-64" in lines[0] and lines[3] == b"\n", "listing heading")
    ordinary, found, used = [], [], {}
    mode, section, instructions = "", 0, 0
    column = None
    for line in lines[4:]:
        if column is not None:
            require(line.startswith(b"offset    file      ") and column in line, "column heading")
            column = None
            continue
        hit = re.fullmatch(rb"Disassembly of section (\d+)   bytes (\d+)\n", line)
        if hit:
            mode, section = "code", int(hit[1])
            require(section not in used and expected_code[section][1] == int(hit[2]), "code section")
            used[section] = 0
            column = b"machine bytes"
            continue
        match = re.fullmatch(rb"Relocations of section (\d+)\n", line)
        if match:
            mode, section = "ref", int(match[1])
            column = b"symbol index"
            continue
        match = re.fullmatch(rb"([0-9a-f]{8})  ([0-9a-f]{8})  (.*)\n", line)
        if not match:
            ordinary.append(line)
            continue
        offset, pos = int(match[1], 16), int(match[2], 16)
        if mode == "ref":
            field = re.fullmatch(rb"IMAGE_REL_AMD64_(\w+) +(\d+)  (\S+)", match[3])
            require(field, "relocation syntax")
            found.append((section, offset, pos, field[1], int(field[2]), field[3]))
            continue
        require(mode == "code" and line[64:65] == b"\t", "unknown row or bad alignment")
        payload = line[20:64].rstrip()
        require(re.fullmatch(rb"[0-9a-f]{2}( [0-9a-f]{2}){0,14}", payload), "invalid byte column")
        content = bytes.fromhex(payload.decode("ascii"))
        base, size = expected_code[section]
        require(offset == used[section] and pos == base + offset, "noncontiguous code or wrong position")
        require(offset + len(content) <= size and obj[pos:pos + len(content)] == content, "wrong bytes")
        ordinary.append(line[64:])
        used[section] += len(content)
        instructions += 1
    require(column is None and used == {k: v[1] for k, v in expected_code.items()}, "missing code")
    require(sorted(found) == sorted(refs), "different relocations")
    require(b"".join(ordinary) == source, "instruction, label or data text changed")
    return dict(sections=len(used), code_bytes=sum(used.values()), instructions=instructions,
                relocations=len(refs), object_sha256=digest(obj), listing_sha256=digest(listing),
                types=sorted({x[3].decode("ascii") for x in refs}))

def main(kit, out, modules):
    kit = kit.resolve(strict=True)
    out = out.resolve()
    out.mkdir(parents=True)
    driver = kit / "LeanInspect.exe"
    reader = kit / "lean-object.exe"
    writer = kit / "lean-assemble.exe"
    system = Path(os.environ["SystemRoot"]) / "System32"
    env = dict(PATH=str(system), SystemRoot=str(system.parent), WINDIR=str(system.parent),
               TEMP=str(out), TMP=str(out), COMSPEC=str(system / "cmd.exe"), PROCESSOR_ARCHITECTURE="AMD64")
    events = []

    def call(*argv, success=True):
        proc = subprocess.run(argv, cwd=out, env=env, timeout=1200, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
        require((proc.returncode == 0) == success and proc.returncode in (0, 1, 2),
                (argv[0].name, proc.returncode, proc.stdout[-180:], proc.stderr[-180:]))
        events.append([argv[0].name, proc.returncode])
        return proc.stdout

    def expect(path, files):
        require({f.name for f in path.iterdir()} == set(files), "unexpected output layout")

    def inspect(path, tag):
        data = path.read_bytes()
        folder = out / tag
        run = call(driver, "--inspect", path, folder)
        require(b"MATCH " in run and b"LIST " in run and b"OK " in run, "inspection failed")
        expect(folder, ["Direct.obj", "Program.s", "Program.o", "Program.disasm.txt"])
        original = (folder / "Direct.obj").read_bytes()
        obj = (folder / "Program.o").read_bytes()
        src = (folder / "Program.s").read_bytes()
        listing = (folder / "Program.disasm.txt").read_bytes()
        require(data == original == path.read_bytes(), "input was changed")
        require(normalized(data) == normalized(obj) and obj[4:8] == bytes(4), "COFF bytes changed")
        require(call(reader, "--listing", path, "-") == listing, "direct listing differs")
        require(call(reader, path, "-") == src, "ordinary source changed")
        require(b"MATCH:" in call(writer, "--check", folder / "Program.s", path), "assembler check")
        record = check_listing(data, src, listing)
        print(tag, record, flush=True)
        return record, folder, listing

    for exe, signature in [(driver, b"--inspect"), (reader, b"--listing"), (writer, b"--check")]:
        require(signature in call(exe, "--help"), "help text")
    obj = sample()
    test = out / "目录 有空格 & A!B"
    test.mkdir()
    path = test / "例子 & 测试!.obj"
    path.write_bytes(obj)
    record, folder, listing = inspect(path, "重组 COFF 甲")
    require(record["instructions"] == 7 and record["relocations"] == 2 and record["code_bytes"] == len(CODE),
            "sample coverage")
    require((folder / "Program.s").read_bytes() == SOURCE and (folder / "Program.o").read_bytes() == obj,
            "golden source and object")
    call(driver, path, folder, success=False)
    call(reader, "--listing", path, folder / "Program.s", success=False)
    require((folder / "Program.s").read_bytes() == SOURCE, "overwrote earlier output")
    call(driver, "--via-object", path, out / "unexpected", success=False)
    require(not (out / "unexpected").exists(), "full builder mode enabled in inspector")
    call(reader, "--list", path, "-", success=False)
    call(reader, "--listingZ", path, "-", success=False)
    call(reader, "--listing", success=False)
    call(reader, "--listing", out / "missing.obj", "-", success=False)
    copy = out / "timestamp.obj"
    copy.write_bytes(obj[:4] + b"\x12\x34\x56\x78" + obj[8:])
    require(b"MATCH" in call(driver, path, out / "default"), "default mode")
    require(b"MATCH" in call(driver, "--roundtrip", copy, out / "Round"), "round trip")
    expect(out / "Round", ["Direct.obj", "Program.s", "Program.o"])
    require((out / "Round/Program.o").read_bytes() == obj, "timestamp normalization")
    require(call(reader, "--listing", copy, "-") == listing, "timestamp affected decoded output")
    edit = out / "Changed.s"
    edit.write_bytes(SOURCE.replace(b"test\trcx, rcx", b"test\trdx, rdx"))
    call(driver, "--assemble-native-only", edit, out / "Edited")
    expect(out / "Edited", ["Program.s", "Program.o"])
    changed = out / "Edited/Program.o"
    call(driver, "--compare", path, changed, success=False)
    require(changed.read_bytes()[220:223] == b"\x48\x85\xd2", "wrong edited operands")
    require(b"48 85 d2 " in call(reader, "--listing", changed, "-"), "old byte column after edit")
    require(b"test\trdx, rdx" in call(reader, changed, "-"), "old instruction after edit")
    for name, bad in {
        "short": obj[:16],
        "machine": bytes(2) + obj[2:],
        "jump": obj[:224] + b"\x01" + obj[225:],
        "reloc": obj[:255] + b"\x03\x00" + obj[257:],
        "symbol": obj[:251] + bytes([255]) * 4 + obj[255:],
    }.items():
        broken = out / (name + ".o")
        broken.write_bytes(bad)
        dest = out / (name + ".txt")
        call(reader, "--listing", broken, dest, success=False)
        require(not dest.exists(), "wrote a listing for " + name)
    for before, after in [(b"48 85 c9 ", b"48 85 c8 "), (b"000000dc  ", b"000000dd  "),
                          (b"12  item\n", b"13  item\n"), (b"13  worker\n", b"13  workeX\n")]:
        require(before in listing, "missing negative-test marker")
        try:
            check_listing(obj, SOURCE, listing.replace(before, after, 1))
        except ValueError:
            continue
        raise ValueError("independent checker accepted an altered row")
    # Also check .quad pointers and .rva fields, including a reference
    # to a section symbol and a relative field in non-code data.
    fields = (b'\n\t.section .rdata$refs,"dr"\n\t.p2align 3\n.Lsec5:\n'
              b'\t.quad item+7\n\t.rva demo\n\t.long worker - .\n\t.quad .Lsec4\n')
    data_source = SOURCE.replace(b"\t.addrsig\n", fields + b"\t.addrsig\n")
    data_path = out / "Data.s"
    data_path.write_bytes(data_source)
    call(writer, data_path, out / "Data.obj")
    entry, directory, _ = inspect(out / "Data.obj", "Data")
    require(entry["instructions"] == 7 and entry["relocations"] == 6 and
            entry["types"] == ["ADDR32NB", "ADDR64", "REL32"], "data relocation coverage")
    require((directory / "Program.s").read_bytes() == data_source, "noncanonical data source")
    results = [record, entry]
    for i, p in enumerate(modules):
        results.append(inspect(p.resolve(strict=True), "Module" + str(i + 1))[0])
    info = dict(modules=results, commands=len(events), rejected=sum(1 for _, n in events if n),
                changed_instruction="48 85 c9 -> 48 85 d2", altered_listings_rejected=4,
                tools={p.name: digest(p.read_bytes()) for p in [driver, reader, writer]})
    with (out / "TESTS.json").open("x", encoding="ascii", newline="\n") as f:
        json.dump(info, f, sort_keys=True, indent=2)
        f.write("\n")
    print("PASS", len(results), "objects", len(events), "commands", info["rejected"], "expected rejections")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="fresh results directory")
    parser.add_argument("modules", type=Path, nargs="*")
    args = parser.parse_args()
    main(args.kit, args.out, args.modules)
