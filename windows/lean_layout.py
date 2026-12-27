#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Regenerate the reviewed fixed layouts for the Windows x64 assembly linker.

Development tool. The .map is a hint, not authority for the input objects or
the final executable. This program accepts just the pinned reference images
and emits a layout only if it matches the independent release profile.
"""
import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
import hashlib
import json
import mmap
import os
from pathlib import Path
from struct import pack, pack_into, unpack_from
import subprocess
import tempfile
from typing import NamedTuple

import lean_rebuild as kit
from link_assembly import hash_path, require

SECTIONS = (b".text", b".rdata", b".buildid", b".data", b".pdata", b".rodata",
            b".tls", b".rsrc", b".reloc")
PE = 120
HEADER = 1024
IMAGE_BASE = 0x140000000


class Part(NamedTuple):
    file: int
    member: int
    section: int
    raw: int
    relocations: int
    count: int
    size: int
    output: bytes
    name: bytes
    object_name: bytes


def view(stack, path):
    with path.open("rb") as f:
        return stack.enter_context(mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ))


def uint(data, offset):
    return unpack_from("<I", data, offset)[0]


def cstring(data, offset):
    end = data.find(b"\x00", offset)
    require(end >= offset, "unterminated COFF name")
    return data[offset:end]


def basename(value):
    return value.replace(b"\\", b"/").rsplit(b"/", 1)[-1]


def members(key, data):
    if key.endswith(".o"):
        yield basename(key.encode("ascii")), 0
        return
    require(data[:8] == b"!<arch>\n", "expected archive " + key)
    index, long_names = 8, b""
    while index < len(data):
        name = data[index:index+16].rstrip(b" ")
        size = int(data[index+48:index+58])
        require(data[index+58:index+60] == b"\x60\n" and size >= 0 and
                index + 60 + size <= len(data), "bad archive member")
        index += 60
        if name == b"//":
            long_names = data[index:index+size]
        elif name not in (b"/", b"/SYM64/"):
            if name.startswith(b"/"):
                start = int(name[1:])
                end = long_names.find(b"\n", start)
                if end < 0:
                    end = long_names.find(b"\0", start)
                require(0 <= start < end, "bad long archive name")
                name = long_names[start:end].split(b"\0", 1)[0]
            yield basename(name.rstrip(b"/")), index
        index += size + (size & 1)
    require(index == len(data), "archive padding")


def input_order(key):
    # Break ties between equal member basenames consistently on both hosts.
    if key == "Native/libLeanAsm.a":
        rank = 0
    elif key.startswith("Native/"):
        rank = 1
    elif key.startswith("Support/"):
        rank = 2 if key.endswith(".a") else 3
    else:
        rank = 4
    return rank, key.lower()


def inputs(stack, meta, distribution, objects):
    buffers, by_name = [], defaultdict(list)
    names = list(kit.link_inputs(meta))
    order = sorted(names, key=input_order)
    for index, key in enumerate(order):
        folder = distribution if key.startswith("Link/") else objects
        data = view(stack, folder / key)
        require(hashlib.sha256(data).hexdigest() == kit.link_inputs(meta)[key], "changed " + key)
        buffers.append(data)
        for name, start in members(key, data):
            if data[start:start+2] == b"\x64\x86":
                by_name[name].append((index, start))
    return buffers, by_name, [names.index(key) for key in order]


def symbols(data, obj):
    offset, count = unpack_from("<II", data, obj+8)
    return obj + offset, count, obj + offset + 18 * count


def symbol(data, row, strings):
    name, value, sec, typ, storage, aux = unpack_from("<8sIhHBB", data, row)
    if name[:4] == bytes(4):
        name = cstring(data, strings + uint(data, row+4))
    return name.rstrip(b"\0"), value, sec, typ, storage, aux


def sections(data, obj):
    machine, n, _, _, _, opt, _ = unpack_from("<HHIIIHH", data, obj)
    require(machine == 0x8664 and opt == 0, "expected x64 COFF")
    strings = symbols(data, obj)[2]
    for j in range(n):
        row = obj + 20 + 40*j
        name, _, _, size, raw, reloc, _, count, _, flags = unpack_from("<8s6IHHI", data, row)
        name = name.rstrip(b"\0")
        if name.startswith(b"/"):
            name = cstring(data, strings + int(name[1:]))
        if flags & 0x1000000:
            require(count == 65535, "bad relocation overflow")
            count = uint(data, obj + reloc) - 1
            reloc += 10
        if size:
            yield j+1, name, size, 0 if flags & 128 else raw, reloc, count


class Image:
    def __init__(self, data, digest):
        require(hashlib.sha256(data).hexdigest() == digest, "reference program differs")
        require(uint(data, 60) == PE and data[PE:PE+8] == b"PE\0\0\x64\x86\x09\0" and
                uint(data, PE+84) == HEADER and unpack_from("<Q", data, PE+48)[0] == IMAGE_BASE,
                "unexpected reference PE")
        self.data = data
        self.symbols, self.count = unpack_from("<II", data, PE+12)
        self.strings = self.symbols + 18*self.count
        self.sections, self.bias = {}, {}
        for index, expected in enumerate(SECTIONS):
            name, length, rva, raw_size, raw = unpack_from("<8s4I", data, PE+264+40*index)
            require(name.rstrip(b"\0") == expected, "wrong PE section order")
            self.sections[expected] = length, rva, raw_size, raw
            self.bias[expected] = raw - rva

    def directory(self, slot):
        return unpack_from("<II", self.data, PE+136+8*slot)

    def base_count(self):
        size, _, _, pos = self.sections[b".reloc"]
        end = pos + size
        total = 0
        while pos < end:
            length = uint(self.data, pos+4)
            require(length >= 8 and length % 4 == 0, "invalid relocation block")
            for i in range(pos+8, pos+length, 2):
                item = unpack_from("<H", self.data, i)[0]
                if item:
                    require(item >> 12 == 10, "unsupported PE relocation")
                    total += 1
            pos += length
        require(pos == end, "relocation directory size")
        return total


def read_map(path):
    table = defaultdict(list)
    output = None
    with path.open("rb") as f:
        for row in f:
            if not row[:1].isdigit():
                continue
            if row[24:32].strip():
                output = row.split()[-1]
                require(output in SECTIONS, "unknown output section")
            elif row[32:40].strip():
                rva, size = int(row[:8], 16), int(row[9:17], 16)
                file, sep, section = row[32:].strip().rpartition(b":(")
                require(output and sep and section.endswith(b")"), "bad input line")
                if size:
                    table[basename(file)].append((section[:-1], size, rva, output))
    return table


def same_bytes(data, src, image, dst, size, rel, count):
    """Compare everything except the fields actually covered by COFF relocations."""
    if data[src:src+size] == image[dst:dst+size]:
        return True
    intervals = []
    for pos in range(rel, rel+10*count, 10):
        off, _, kind = unpack_from("<IIH", data, pos)
        require(kind in (1, 2, 3, 4, 11), "unknown AMD64 relocation")
        intervals.append((off, off + (8 if kind == 1 else 4)))
    previous = 0
    for start, end in sorted(intervals):
        require(previous <= start < end <= size, "overlapping or out-of-range relocation")
        if data[src+previous:src+start] != image[dst+previous:dst+start]:
            return False
        previous = end
    return data[src+previous:src+size] == image[dst+previous:dst+size]


def contributions(path, image, buffers, by_name):
    placed = {}
    for file, entries in read_map(path).items():
        candidates = defaultdict(list)
        for i, p in by_name[file]:
            for index, name, size, raw, rr, nr in sections(buffers[i], p):
                candidates[name, size].append((i, p, index, raw, rr, nr))
        for name, size, rva, segment in entries:
            dst = rva + image.bias[segment]
            choices = candidates[name, size]
            for choice, (i, p, index, raw, rr, nr) in enumerate(choices):
                # .pdata rows are reordered after relocation. TLS alignment is set by the linker.
                if (segment == b".pdata" or not raw or name == b".CRT$XLZZ" or
                        same_bytes(buffers[i], p+raw, image.data, dst, size, p+rr, nr)):
                    require(rva not in placed, "duplicate contribution")
                    placed[rva] = Part(i, p, index, raw, rr, nr, size, segment, name, file)
                    choices.pop(choice)
                    break
            else:
                raise ValueError("no contribution for " + repr((file, name, rva)))
    return placed


def group(placed):
    result = defaultdict(dict)
    for addr, s in placed.items():
        result[s.file, s.member][s.section] = (addr, s.output)
    return result


def select_tables(placed, image, buffers, order):
    """Select which local switch table was kept when several have equal sizes.

    Their raw contents may be completely covered by relocations. A reference
    in the owning function identifies the table ordinal. The displacement
    itself is never emitted. The x64 linker will calculate it from scratch.
    """
    changed = {}
    for (i, p), members in group(placed).items():
        data = buffers[i]
        sym = symbols(data, p)[0]
        choices = {index: (raw, rr, nr, size)
                   for index, name, size, raw, rr, nr in sections(data, p) if name == b".rdata"}
        if not choices:
            continue
        for addr, output in members.values():
            if output != b".text":
                continue
            src = placed[addr]
            dst = addr + image.bias[output]
            start = p + src.relocations
            for pos in range(start, start + 10*src.count, 10):
                offset, k, kind = unpack_from("<IIH", data, pos)
                row = sym + 18*k
                if kind != 4 or data[row+16] != 3:
                    continue
                ordinal = unpack_from("<h", data, row+12)[0]
                if ordinal not in choices:
                    continue
                target = (uint(image.data, dst+offset) - uint(data, p+src.raw+offset)
                          + addr + offset + 4 - uint(data, row+8)) & 0xffffffff
                old = placed.get(target)
                raw, reloc, count, size = choices[ordinal]
                if (not old or old.name != b".rdata" or old.object_name != src.object_name or
                        old.size != size or (i, p, ordinal) == old[:3]):
                    continue
                require(same_bytes(data, p+raw, image.data, target+image.bias[b".rdata"],
                                   size, p+reloc, count), "table bytes disagree")
                new = Part(i, p, ordinal, raw, reloc, count, size, b".rdata", b".rdata", src.object_name)
                require(changed.setdefault(target, new) == new, "ambiguous table")
    placed.update(changed)
    members = group(placed)
    require(sum(map(len, members.values())) == len(placed), "input section placed twice")
    return dict(sorted(members.items(), key=lambda kv: (order[kv[0][0]], kv[0][1])))


def emit_objects(out, members, buffers, order, stats):
    require(0 < len(members) <= 32768, "member count exceeds x64 capacity")
    for (i, p), mapping in members.items():
        n = unpack_from("<H", buffers[i], p+2)[0]
        require(symbols(buffers[i], p)[1] <= 524288, "too many symbols in one member")
        out.extend(pack("<III", order[i], p, n))
        out.extend(pack("<" + str(n) + "I",
                        *(mapping.get(j, (0,))[0] for j in range(1, n+1))))
        stats["allSections"] += n


def symbol_sources(members, buffers):
    found = {}
    for index, ((i, p), mapping) in enumerate(members.items()):
        data = buffers[i]
        start, count, strings = symbols(data, p)
        j = 0
        while j < count:
            row = start + j*18
            sec, typ, storage, aux = unpack_from("<hHBB", data, row+12)
            if sec in mapping and storage in (2, 3) and not (storage == 3 and aux):
                name, value, *_ = symbol(data, row, strings)
                addr, segment = mapping[sec]
                found[name, storage, addr+value] = (index, j, SECTIONS.index(segment)+1, typ,
                                                     uint(data, row) == 0)
            j += 1 + aux
    return found


def emit_symbols(out, image, members, buffers, stats):
    source = symbol_sources(members, buffers)
    data = image.data
    for j in range(image.count):
        off = image.symbols + 18*j
        name, value, sec, typ, storage, aux = symbol(data, off, image.strings)
        addr = (image.sections[SECTIONS[sec-1]][1] if sec > 0 else 0) + value
        found = source.get((name, storage, addr))
        string = uint(data, off+4) if uint(data, off) == 0 else 0
        if found:
            index, k, real_sec, real_type, long_name = found
            require((real_sec, real_type, long_name) == (sec, typ, bool(string)),
                    "source symbol differs from COFF output")
            out.extend(pack("<III", index, k, string))
        else:
            # Import aliases, CRT common symbols, linker-defined constants
            # and an unreferenced local string alias in the frontend.
            require((storage == 2 or (storage == 3 and sec == 2 and name.startswith(b".str")))
                    and not aux and name.isascii() and 0 < len(name) < 512 and
                    (string or len(name) <= 8), "unexpected synthetic name")
            out.extend(pack("<IIIIhHBB", 0xffffffff, len(name), string, value, sec, typ, storage, 0))
            out.extend(name + b"\0")
            stats["synthetic"] += 1


def gap(image, segment, low, high, metadata, thunks):
    _, addr, size, raw = image.sections[segment]
    end = min(high, addr+size)
    if end <= low:
        return
    begin = raw + (low-addr)
    data = image.data[begin:begin+end-low]
    if segment == b".text":
        # Accept only trap padding and FF 25 RIP-relative import thunks.
        start, length = image.directory(12)
        k = 0
        while k < len(data):
            if data[k] == 0xcc:
                k += 1
                continue
            require(data[k:k+2] == b"\xff\x25", "unexpected executable bytes in gap")
            site = low + k
            target = site + 6 + unpack_from("<i", data, k+2)[0]
            require(start <= target < start+length and target % 8 == 0, "thunk outside IAT")
            thunks.append((site, target))
            k += 6
    elif any(data):
        require(segment in (b".rdata", b".buildid"), "unexpected synthetic data")
        metadata.append((low, data))


def emit_metadata(out, image, placed, stats):
    metadata, thunks = [], []
    by_output = defaultdict(list)
    for addr, part in placed.items():
        by_output[part.output].append(addr)
    for segment, (v, a, _, _) in image.sections.items():
        if segment == b".reloc":
            continue
        last = a
        for addr in sorted(by_output[segment]):
            part = placed[addr]
            require(last <= addr and addr+part.size <= a+v, "bad input range")
            gap(image, segment, last, addr, metadata, thunks)
            last = addr + part.size
            stats["selected"] += 1
            stats["relocations"] += part.count
            if part.raw:
                stats["objectData"] += part.size
            if segment == b".text":
                stats["text"] += part.size
        gap(image, segment, last, a+v, metadata, thunks)
    require(stats["selected"] == len(placed), "unaccounted input range")
    for addr, data in metadata:
        out.extend(pack("<II", addr, len(data)))
        out.extend(data)
        stats["metadata"] += len(data)
    jump_offset = len(out)
    for site, target in thunks:
        out.extend(pack("<II", site, target))
    return len(metadata), jump_offset, len(thunks)


def layout(path, image, buffers, by_name, order):
    placed = contributions(path, image, buffers, by_name)
    members = select_tables(placed, image, buffers, order)
    stats = Counter()
    out = bytearray(64)
    out.extend(image.data[:HEADER])
    emit_objects(out, members, buffers, order, stats)
    osym = len(out)
    emit_symbols(out, image, members, buffers, stats)
    ometa = len(out)
    count, jump, thunks = emit_metadata(out, image, placed, stats)
    base_count = image.base_count()
    pdata = image.sections[b".pdata"][0]
    tls, _ = image.directory(9)
    flags = uint(image.data, tls+image.bias[b".rdata"]+36)
    require(flags == 0x400000 and 0 < base_count <= 524288 and
            0 < pdata <= 524288*12 and pdata % 12 == 0, "unsupported PE table")
    stats.update(dict(bytes=len(image.data), baseRelocations=base_count,
                      members=len(members), symbols=image.count, thunks=thunks,
                      layout=len(out), exceptionRows=pdata//12))
    pack_into("<8s14I", out, 0, b"LAYOUT87", len(out), len(image.data), HEADER,
              uint(image.data, image.strings), len(members), osym, count, ometa,
              thunks, jump, flags, base_count, pdata, 0)
    return out, dict(stats)


def make_reference(folder, name, distribution, objects):
    """Use the original LLVM kit only during layout development."""
    require(os.name == "nt", "to run LLD use Windows, or pass --maps")
    tool = distribution / "Link"
    plan = distribution / "Plan"
    meta = kit.profile()
    require(hash_path(plan / "frontend.def") == meta["exports"], "wrong frontend exports")
    for key, expected in meta["tools"].items():
        if key.startswith("bin/"):
            require(hash_path(tool / key) == expected, "changed reference tool " + key)
    # The response file always uses a fresh working directory. Only the EXE
    # basename, not the temporary directory, is part of the reference image.
    rsp = kit.response(name, tool.as_posix(), (objects / "Native").as_posix(),
                       (objects / "Support").as_posix(), plan.as_posix())
    (folder / "reference.rsp").write_bytes(rsp)
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR", "TEMP", "TMP") if k in os.environ}
    env["PATH"] = str(tool / "bin") + os.pathsep + str(Path(env["SYSTEMROOT"]) / "System32")
    subprocess.run([tool / "bin/ld.lld.exe", "@reference.rsp", "-Map=" + name + ".map"],
                   cwd=folder, stdin=subprocess.DEVNULL, check=True, timeout=1800, env=env)


def build(args):
    meta = kit.profile()
    profiles = json.loads((kit.HERE / "lean-layout.json").read_bytes())["layouts"]
    expected = kit.layouts()
    distribution = args.kit.resolve(strict=True)
    objects = args.objects.resolve(strict=True)
    output = args.output.resolve()
    require(not output.is_relative_to(distribution) and not output.is_relative_to(objects),
            "use a separate layout directory")
    output.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        data = inputs(stack, meta, distribution, objects)
        for name in ([args.program] if args.program else kit.GROUPS.values()):
            target = output / (name + ".layout")
            require(not target.exists(), "layout exists " + target.name)
            print("Deriving", name, flush=True)
            with ExitStack() as work:
                if args.maps:
                    folder = args.maps.resolve(strict=True)
                else:
                    folder = Path(work.enter_context(tempfile.TemporaryDirectory(dir=output)))
                    make_reference(folder, name, distribution, objects)
                program = name + ".exe"
                image = Image(view(work, folder / program), meta["products"][program])
                result, stats = layout(folder / (name + ".map"), image, *data)
                digest = hashlib.sha256(result).hexdigest()
                require(digest == expected["Plan/" + target.name] and
                        stats == profiles[name]["statistics"], "layout differs for " + name)
                with target.open("xb") as stream:
                    stream.write(result)
                require(hash_path(target) == digest, "layout readback mismatch")
                print(target.name, len(result), digest, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, required=True, help="pinned Lean-Rebuild directory")
    parser.add_argument("--objects", type=Path, required=True, help="verified Run-* directory")
    parser.add_argument("--output", type=Path, required=True, help="separate new layout directory")
    parser.add_argument("--maps", type=Path, help="use existing .map/.exe pairs instead of LLVM")
    parser.add_argument("--program", choices=kit.GROUPS.values(), help="default: all nine")
    build(parser.parse_args())


if __name__ == "__main__":
    main()
