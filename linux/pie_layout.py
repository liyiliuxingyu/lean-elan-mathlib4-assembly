#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Prepare fixed x86-64 PIE layouts from the reviewed LLVM maps and ELF inputs.

Only development uses the link map. The native linker consumes the original
ET_REL objects, symbol bindings and non-executable metadata. No instruction
bytes from any output executable section are emitted in the layout.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import mmap
from pathlib import Path
import struct
import os
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "windows")]
import runtime_link as rt

SENTINEL = 0x80000000
EXEC = {b".text", b".init", b".fini", b".plt"}
U32 = struct.Struct("<I")
I32 = struct.Struct("<i")
RELA = struct.Struct("<QQq")
SYMBOL = struct.Struct("<II")
EXPECTED = {
    "shell": "3b14c50dec18f23dcf0cc082376421468cee52bad0c7145ad7764ef559f419d3",
    "lake": "f845cb2bffac886042ef990897f44aa8a4b30f188c01bfbfd8aec711beaea995",
    "ir": "5b6c451cf2a4296e86469099a753ac982e5db46337a4bb5272cbd885a048cf3d",
    "checker": "3dca5d9f6793dd8be54b5b061fcf601939570f5594e72878a6b4bd58264840d8",
    "export": "75453994f16139acf4b518a60e2c6e67a91fa1019858ad495fd2ebaf9caa98a3",
    "leanc": "0139fdb7afb1a7d1fd456e552e8c400758f1af0b7205c26d61700c140512d32b",
    "everything": "ba246d6d5df92ea87b67cc4d34e9e3d464b4df1537a92be7f7f032bde814006b"
}
CLANG_LINKER = "992c2a74a2b0e9f93ffdf39e7cb8bc448287ab3371ea05d74a014887123d46df"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def hash_path(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").digest()


def parts(group, native, runtime, root):
    program = rt.SUITE[group]
    name = "lake" if group == "lake" else program.lower()
    driver = {
        "everything": [runtime / "Everything.o"],
        "shell": [runtime / "lean.o", runtime / "shell.o"],
    }.get(group, [native / "programs" / (program + ".o")])
    sysroot = root / "sysroot"
    lib = sysroot / "usr/lib"
    first = [lib / "Scrt1.o", lib / "crti.o", runtime / "dso-handle.o", *driver, runtime / "platform.o"]
    libs = [native / "libLeanAsm.a", *(runtime / x for x in rt.LIBS.values())]
    shared = [*(lib / x for x in rt.DSOS.values()), sysroot / rt.INTERP.lstrip("/")]
    return name, first, libs, shared, lib / "crtn.o"


def elf(data, base=0, length=None):
    if length is None:
        length = len(data)
    require(data[base:base + 6] == b"\x7fELF\x02\x01" and length >= 64 and
            struct.unpack_from("<H", data, base + 18)[0] == 62, "expected AMD64 ELF")
    off, = struct.unpack_from("<Q", data, base + 40)
    size, count, names = struct.unpack_from("<HHH", data, base + 58)
    require(size == 64 and off + 64 <= length, "section table")
    if count == 0:
        count, = struct.unpack_from("<Q", data, base + off + 32)
    if names == 65535:
        names = U32.unpack_from(data, base + off + 40)[0]
    require(0 < names < count and off + count * 64 <= length, "section count")
    sections = list(struct.iter_unpack("<IIQQQQIIQQ", data[base + off:base + off + count * 64]))
    table = sections[names]
    strings = data[base + table[4]:base + table[4] + table[5]]
    require(table[1] == 3 and len(strings) == table[5], "string table")
    return [(strings[s[0]:strings.index(0, s[0])], *s[1:]) for s in sections]


def members(data, name):
    if data[:8] != b"!<arch>\n":
        yield name, 0, len(data)
        return
    pos = 8
    while pos < len(data):
        header = data[pos:pos + 60]
        key = header[:16].rstrip()
        size = int(header[48:58])
        require(header[58:] == b"\x60\n" and pos + 60 + size <= len(data), "ar header")
        if key != b"/":
            require(key.endswith(b"/") and b"/" not in key[:-1], "short ar name required")
            yield name + b"(" + key[:-1] + b")", pos + 60, size
        pos += 60 + size + (size & 1)
    require(pos == len(data), "ar length")


def mapped_inputs(path):
    grouped = defaultdict(list)
    with path.open("rb") as stream:
        for line in stream:
            if b":(" not in line:
                continue
            fields = line.split(None, 4)
            if len(fields) != 5:
                continue
            obj, sep, suffix = fields[-1].rstrip().rpartition(b":(")
            if not sep or not suffix.endswith(b")"):
                continue
            key = suffix[:-1]
            if key not in EXEC or key == b".plt":
                if not key.startswith(b".text."):
                    continue
            size = int(fields[2], 16)
            if size:
                grouped[obj.replace(b"\\", b"/").rsplit(b"/", 1)[-1]].append((key, int(fields[0], 16), size))
    return grouped


def bind(bindings, index, value, got=False):
    """One virtual address per input symbol, plus a separate slot for a GOT reference."""
    bucket = 8 * index + (4 if got else 0)
    if not (0 <= bucket < len(bindings) and -0x7fffffff <= value < 0x80000000):
        raise ValueError("target outside layout range")
    bits = value & 0xffffffff
    old = U32.unpack_from(bindings, bucket)[0]
    if old != SENTINEL and old != bits:
        raise ValueError("inconsistent address for one symbol")
    U32.pack_into(bindings, bucket, bits)


def bind_text(data, pos, linked, off, va, length, relocs, bindings, stats):
    # Check that relocation formulas account for all differences between
    # input code and output code. The patched section is never serialized.
    body = bytearray(data[pos:pos + length])
    final = linked[off:off + length]
    records = RELA.iter_unpack(relocs)
    cursor = 0
    for slot, info, addend in records:
        kind, symbol = info & 0xffffffff, info >> 32
        if slot < cursor or slot + 4 > length:
            raise ValueError("relocation range or order")
        cursor = slot + 4
        stats[kind] += 1
        if kind in (19, 20):
            partner, other, adjustment = next(records)
            require(partner == slot + (8 if kind == 19 else 5) and (other & 0xffffffff) == 4
                    and adjustment == addend == -4 and partner + 4 <= length, "TLS call pair")
            stats[4] += 1
            cursor = partner + 4
            if kind == 19:
                start = slot - 4
                require(body[start:cursor] == bytes.fromhex("66488d3d00000000666648e800000000"), "TLSGD sequence")
                # The last four bytes contain the thread pointer offset.
                bind(bindings, symbol, I32.unpack_from(final, slot + 8)[0])
                body[start:start + 12] = bytes.fromhex("64488b042500000000488d80")
                body[start + 12:cursor] = final[start + 12:cursor]
            else:
                start = slot - 3
                require(body[start:cursor] == bytes.fromhex("488d3d00000000e800000000"), "TLSLD sequence")
                body[start:cursor] = bytes.fromhex("66666664488b042500000000")
            continue
        if kind not in (2, 4, 21, 42):
            raise ValueError(f"unsupported code relocation {kind}")
        got = False
        if kind == 42:
            if body[slot - 2] == 0x8b and final[slot - 2] == 0x8d:
                body[slot - 2] = 0x8d
                stats["relaxed"] += 1
            else:
                got = True
        value = I32.unpack_from(final, slot)[0] - addend
        if kind != 21:
            value += va + slot
        bind(bindings, symbol, value, got)
        body[slot:slot + 4] = final[slot:slot + 4]
    require(body == final, "unexplained text difference")


def input_records(path, grouped, linked, adjust, spans, stats):
    data_out = bytearray(48)
    used = 0
    with path.open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as data:
        for name, base, length in members(data, path.name.encode()):
            rows = grouped.pop(name, None)
            if not rows:
                continue
            sections = elf(data, base, length)
            code = {s[0]: (i, s) for i, s in enumerate(sections) if s[2] & 4 and s[5]}
            rels = {s[7]: (i, s) for i, s in enumerate(sections) if s[1] == 4}
            sym_index, = [i for i, s in enumerate(sections) if s[1] == 2]
            sym = sections[sym_index]
            require(sym[9] == 24 and sym[5] % 24 == 0, "symbol table")
            count = sym[5] // 24
            bindings = bytearray(SYMBOL.pack(SENTINEL, SENTINEL) * count)
            table = bytearray()
            for key, address, size in rows:
                index, section = code[key]
                file_off = address - adjust
                require(size == section[5] and section[1] == 1 and section[4] + size <= length, "code section")
                spans.append((file_off, size))
                stats["input_bytes"] += size
                rel_index, rel = rels.get(index, (0, None))
                pos = base + section[4]
                if rel is None:
                    require(data[pos:pos + size] == linked[file_off:file_off + size], "unexpected change")
                else:
                    require(rel[6] == sym_index and rel[9] == 24 and rel[4] + rel[5] <= length, "bad RELA")
                    offset = base + rel[4]
                    bind_text(data, pos, linked, file_off, address, size, data[offset:offset + rel[5]], bindings, stats)
                table.extend(struct.pack("<III", index, rel_index, file_off))
            used += 1
            stats["bound_symbols"] += sum(1 for a, b in SYMBOL.iter_unpack(bindings)
                                           if a != SENTINEL or b != SENTINEL)
            data_out.extend(struct.pack("<IIIIII", base, length, len(rows), len(sections), sym_index, count))
            data_out.extend(bindings)
            data_out.extend(table)
        require(len(data) < 1 << 31, "input too large")
        struct.pack_into("<IIII", data_out, 0, len(data), used, len(data_out), int(data[:8] == b"!<arch>\n"))
        data_out[16:48] = hashlib.sha256(data).digest()
    stats["objects"] += used
    return data_out


def make_plt(plt, got):
    first = plt[3]
    require(plt[5] >= 32 and plt[5] % 16 == 0 and got[5] == 16 + plt[5] // 2, "PLT size")
    result = bytearray(struct.pack("<2si2si4s", b"\xff\x35", got[3] + 8 - first - 6,
                                   b"\xff\x25", got[3] + 16 - first - 12, b"\x0f\x1f\x40\x00"))
    for i in range(1, plt[5] // 16):
        displacement = got[3] + 16 + i * 8 - first - i * 16 - 6
        result.extend(struct.pack("<2siBiBi", b"\xff\x25", displacement, 0x68, i - 1, 0xe9, -(i + 1) * 16))
    return result


def encode(group, inputs, reference, link_map, path):
    linked = reference.read_bytes()
    checksum = hashlib.sha256(linked).digest()
    require(checksum.hex() == EXPECTED[group], "wrong upstream reference")
    sections = elf(linked)
    executable = [s for s in sections if s[2] & 4 and s[5]]
    require([s[0] for s in executable] == [b".text", b".init", b".fini", b".plt"], "executable layout")
    text, init, fini, plt = executable
    got, = [s for s in sections if s[0] == b".got.plt"]
    start, end = text[4], plt[4] + plt[5]
    adjust = text[3] - start
    require(all(s[3] - s[4] == adjust for s in executable) and
            init[4] == start + text[5] and fini[4] == init[4] + init[5] and
            fini[4] + fini[5] <= plt[4], "non-contiguous code")
    require(make_plt(plt, got) == linked[plt[4]:end], "unexpected PLT encoding")
    grouped = mapped_inputs(link_map)
    stats = Counter()
    spans = []
    plan = bytearray(96)
    hashes = {}
    for file in inputs:
        require(file.name not in hashes, "duplicate input")
        record = input_records(file, grouped, linked, adjust, spans, stats)
        hashes[file.name] = record[16:48].hex()
        plan.extend(record)
    require(not grouped, "unmapped input")
    cursor = start
    for off, size in sorted(spans):
        require(cursor <= off and off + size <= fini[4] + fini[5] and
                linked[cursor:off] == b"\xcc" * (off - cursor), "unexplained section or padding")
        cursor = off + size
    require(cursor == fini[4] + fini[5] and not any(linked[cursor:plt[4]]), "nonzero padding before PLT")
    meta = len(plan)
    plan.extend(linked[:start])
    plan.extend(linked[end:])
    relocs = {str(k): v for k, v in stats.items() if type(k) is int}
    count = sum(relocs.values())
    struct.pack_into("<8s14I32s", plan, 0, b"LP64MAP1", len(plan), len(linked), len(inputs),
                     stats["objects"], len(spans), count, start, text[5], adjust, plt[4], plt[5],
                     got[3], meta, stats["relaxed"], checksum)
    result = dict(program=group, executable=reference.name, output_sha256=checksum.hex(), bytes=len(linked),
                  objects=stats["objects"], sections=len(spans), relocation_types=relocs, relocations=count,
                  relaxed=stats["relaxed"], bound_symbols=stats["bound_symbols"], code=stats["input_bytes"],
                  trap_padding=cursor - start - stats["input_bytes"], plt_bytes=plt[5], plt_slots=plt[5] // 16 - 1,
                  layout_sha256=hashlib.sha256(plan).hexdigest(), layout_bytes=len(plan),
                  metadata_bytes=len(plan) - meta, inputs=hashes)
    with path.open("xb") as stream:
        stream.write(plan)
    require(hash_path(path).hex() == result["layout_sha256"], "layout write failed")
    return result


INPUTS = {
    "Everything.o": "4605404999d00027a6d5e6f1bcd75c4ae3354792b4d36fe41684bfdfac8d9618",
    "LakeMain.o": "42e51fcc9f12577f3b8ce1dc2efa220cc215825378020fa8ebe4b76edabd77bd",
    "LeanChecker.o": "3f7dc054e28acd15337019ec1c7ddfba4ab5db1eb290df2e13d2509ef9ce7e90",
    "LeanExport.o": "0143169435f0275d643deba9316527f124aab688b0f0320781e6d4d8c7d7c87e",
    "LeanIR.o": "5639ee795f2c97edc05918fbac8f0248b59684268471a90fac60747581f253f9",
    "Leanc.o": "b44b8bdc8c05e8cf714909013405d97fbb88780336a79d5b1d828df58991991b",
    "Scrt1.o": "3388454b3be2481629c1738929257a25462749df50f073067db08a5aa4ad1a86",
    "crti.o": "2130fb19198c5bc7330032630dc76b934c4913c48c1da9cd4b0cea9e53300672",
    "crtn.o": "54dd228dece37dd6683e119dac13a4b29bc1c7f35584ec1fe85f0f2bb7e35b86",
    "dso-handle.o": "6706de87694f0e000b8035c6c5a411cd7487c8c88d05ad229e77d4c3c6b85152",
    "lean.o": "8c662325f73093ceecfb763f057d3f56f5c2b743c66ebbd9834ce1737a2cb17f",
    "libCadicalAsm.a": "b208589ac78396a600b54664224084098618c6c2f0ebdb690972d32d8d1674f9",
    "libLeanAsm.a": "043c717cd37c4cef07078f63bf9dd108f3af03e419f1c799b706b8772477988c",
    "libLeanCoreAsm.a": "d40bdc8bf67f0e0f295ad3b292eb73c1ce58b7fb03c8ad7b050051a280f5dcd3",
    "libLeanRuntimeAsm.a": "b296da67f5b5de374883b6d1182af1e0eb575c2f7e8d60788dd9f5742edb3642",
    "platform.o": "8be5a97ff519bb2fa4dae6385378f4ad004cd3531564cc7ce468a70de9d47de3",
    "shell.o": "bf2971af5927a6ff3f516838a18b62c96479ea35adb4798b95102068c66ee50e"
}

LAYOUTS = {
    "checker": "7678b8bb58803540fa40f6edc63c0cfacfdf93445735dd63537229b697298cfa",
    "everything": "54feb407493494a1de693a2f566b8b4ca73964f94f6b82decf47a318e59c8fc8",
    "export": "dbfe3798639dd46378a0cd5900bd2c5741ca647087077d17e8bce1ca4bb79f4c",
    "ir": "b69f3dc6c5dd8de2b4a060d9877dcfc70d8f3e9498d37a38e8dce0c9a1adca00",
    "lake": "d1ce7f715e4e1bc2d8539027027ecc91c012183e30bcaf7a1ab6412e95df4180",
    "leanc": "8baaa42a2bcfdc8f95ac256e089cf8b02d0b60defd3d70683600f260e484951b",
    "shell": "403113f09ed72d433a99bdd7c368ef96f1eea64c18f02e81eecd56e3f30ac379"
}


def generate(opts):
    native, runtime, root, tools = (x.resolve(strict=True) for x in
                                    (opts.native, opts.runtime, opts.inputs, opts.clang_dir))
    out = opts.out.resolve()
    require(not opts.out.is_symlink() and not out.exists() and
            not any(out.is_relative_to(x) for x in (native, runtime, root, tools)),
            "choose a fresh separate output directory")
    require(0 <= opts.reserve_mib <= 1048576, "invalid reserve")
    linker = tools / ("ld.lld.exe" if os.name == "nt" else "ld.lld")
    require(hash_path(linker).hex() == CLANG_LINKER, "wrong LLVM reference linker")
    rt.verify_inputs(root)
    groups = list(rt.SUITE) if opts.program == "all" else [opts.program]
    checked = set()
    for k in groups:
        _, first, archives, _, last = parts(k, native, runtime, root)
        for p in [*first, *archives, last]:
            if p not in checked:
                require(p.is_file() and p.resolve() == p and
                        hash_path(p).hex() == INPUTS[p.name], "wrong input " + p.name)
                checked.add(p)
    out.mkdir(parents=True)
    for k in groups:
        name, first, archives, shared, last = parts(k, native, runtime, root)
        dst = out / k
        dst.mkdir()
        print("Capturing", name, flush=True)
        args = ["-m", "elf_x86_64", "-pie", "--gc-sections", "--eh-frame-hdr",
                *([] if k == "everything" else ["--export-dynamic"]), "--threads=2",
                "-z", "now", "-z", "relro", "-z", "noexecstack",
                "--dynamic-linker=" + rt.INTERP, "-Map=program.map", "-o", name,
                *first, "--start-group", *archives, "--end-group", "--as-needed", *shared, last]
        rt.run(tools, dst, "ld.lld", args, opts.reserve_mib)
        info = encode(k, [*first, *archives, last], dst / name, dst / "program.map", dst / (k + ".layout"))
        require(info["layout_sha256"] == LAYOUTS[k], "layout differs from approved profile")
        with (dst / "Info.json").open("xb") as stream:
            stream.write(rt.canonical(info))
        print("Verified", name, info["sections"], "sections,", info["relocations"],
              "relocations", info["layout_sha256"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", type=Path, required=True, help="lean-fixed Modules output")
    parser.add_argument("--runtime", type=Path, required=True, help="lean-fixed --images Runtime output")
    parser.add_argument("--inputs", type=Path, required=True, help="runtime_inputs.py output")
    parser.add_argument("--clang-dir", type=Path, required=True, help="pinned LLVM bin directory")
    parser.add_argument("--out", type=Path, required=True, help="new directory for layouts, maps and references")
    parser.add_argument("--program", choices=["all", *rt.SUITE], default="all")
    parser.add_argument("--reserve-mib", type=int, default=12288)
    try:
        generate(parser.parse_args())
    except (ValueError, KeyError, OSError, struct.error, RuntimeError) as exc:
        sys.exit("pie_layout: " + str(exc))


if __name__ == "__main__":
    main()
