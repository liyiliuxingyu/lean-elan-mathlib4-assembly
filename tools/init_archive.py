#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a new Lean static library from the verified inventory and lean-c-init outputs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import iter_unpack, pack, pack_into, unpack_from

BASE = {
    "coff": "29fae36e5b21944fdee2aa63fe93def4f7a20eb5cd6140e620d156cba08d96da",
    "elf": "043c717cd37c4cef07078f63bf9dd108f3af03e419f1c799b706b8772477988c",
}
PLATFORM = "8be5a97ff519bb2fa4dae6385378f4ad004cd3531564cc7ce468a70de9d47de3"
INDEX = "92eecb7fd741ce647fba660b7df9b0e7b7a0a640e803db921ed2240d49eb8700"
RESULTS = "ed22effbeced7939f697cd8bcfb7a16f621016b81d8e57e4b41a42ecefedee37"
# Five standalone upstream binaries are kept outside libLeanAsm.a.
PROGRAMS = {b"initialize_LakeMain", b"initialize_LeanExport", b"initialize_LeanIR",
            b"meta_initialize_LakeMain", b"meta_initialize_LeanIR", b"runtime_initialize_LakeMain"}
HIDDEN = b"__retired_leanasm_"


def require(value, context):
    if not value:
        raise ValueError(context)


def digest(path):
    h = sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(4 << 20), b""):
            h.update(b)
    return h.hexdigest()


def pinned(path, expected):
    data = path.read_bytes()
    require(sha256(data).hexdigest() == expected, ("unexpected input", path))
    return data


def save(path, data):
    with path.open("xb") as f:
        f.write(data)


def strings(data, at):
    return data[at:data.index(b"\0", at)]


def frames(data):
    i = 0
    while i < len(data):
        size, = unpack_from("<I", data, i)
        i += 4
        require(0 < size <= len(data) - i, "bad batch record")
        yield data[i:i+size]
        i += size


def records(index, objects, results, fmt):
    lines = pinned(index, INDEX).splitlines()[1:]
    hashes = json.loads(pinned(results, RESULTS))["hashes"]
    require(len(lines) == 33860, "unexpected index")
    n = 0
    for k in range(68):
        filename = f"{fmt}{k:03d}.obj"
        data = pinned(objects/filename, hashes[filename])
        for i, blob in enumerate(frames(data)):
            row = lines[n].split(b"\t")
            require((int(row[0]), int(row[9]), int(row[10])) == (n, k, i), "batch order")
            yield n, row[3], blob
            n += 1
    require(n == 33860, "incomplete objects")


def members(path):
    with path.open("rb") as f:
        require(f.read(8) == b"!<arch>\n", "ar signature")
        while True:
            offset = f.tell()
            hdr = f.read(60)
            if not hdr:
                return
            name = hdr[:16].rstrip()
            require(hdr[58:] == b"\x60\n" and name.endswith(b"/"), "short ar name")
            n = int(hdr[48:58])
            data = f.read(n)
            require(len(data) == n and (n % 2 == 0 or f.read(1) == b"\n"), "short ar file")
            yield offset, name[:-1], data


def symbols(data):
    count, = unpack_from(">I", data)
    base = 4 * (count + 1)
    i = base
    for (offset,) in iter_unpack(">I", memoryview(data)[4:base]):
        name = strings(data, i)
        require(name, "empty public symbol")
        yield name, offset
        i += len(name) + 1
    require(data[i:] in (b"", b"\0"), "ar symbol table length")


def write(f, name, data):
    name = name.decode("ascii")
    hdr = f"{name+'/':<16}{0:<12}{0:<6}{0:<6}{'644':<8}{len(data):<10}\x60\n".encode("ascii")
    require(len(hdr) == 60 and len(name) < 16, name)
    f.write(hdr)
    f.write(data)
    if len(data) % 2:
        f.write(b"\n")


def retire_coff(data, selection):
    # Keep the COMDAT leader, its unwind association and its original section.
    # Change only the public name, with a fresh string so shared suffixes survive.
    machine, count, _, table, num, extra, _ = unpack_from("<HHIIIHH", data)
    require(machine == 0x8664 and extra == 0, "expected AMD64 COFF")
    st = table + 18*num
    require(st + unpack_from("<I", data, st)[0] == len(data), "string table")
    sections = {i+1: unpack_from("<8sIIIIIIHHI", data, 20+i*40) for i in range(count)}
    out = bytearray(data)
    ids, unused = {}, set()
    i = 0
    while i < num:
        pos = table + i*18
        nm, at, k, kind, cl, aux = unpack_from("<8sIhHBB", data, pos)
        if cl == 2 and k > 0 and nm[:4] == bytes(4):
            s = strings(data, st + unpack_from("<I", nm, 4)[0])
            if s in selection:
                raw = sections[k][0].rstrip(b"\0")
                require(at == aux == 0 and kind == 32 and raw.startswith(b"/"), s)
                require(strings(data, st + int(raw[1:])) == b".text$"+s, s)
                ids[i] = s
                unused.add(k)
                pack_into("<I", out, pos+4, len(out)-st)
                out.extend(HIDDEN+s+b"\0")
        i += aux + 1
    require(i == num and len(set(ids.values())) == len(ids), "COFF symbol count")
    # A local reference from any surviving section would bind to the old body.
    # For this inventory no such references exist. Refuse to change that contract.
    for k, (_, _, _, _, _, off, _, n, _, flags) in sections.items():
        if k in unused or not n:
            continue
        if n == 65535:
            require(flags & 0x01000000, "COFF extended relocation count")
            n = unpack_from("<I", data, off)[0] - 1
            off += 10
        for _, idx, _ in iter_unpack("<IIH", memoryview(data)[off:off+10*n]):
            require(idx not in ids, ("live reference to old body", k, idx))
    pack_into("<I", out, st, len(out)-st)
    return out, set(ids.values())


def retire_elf(data, selection):
    at, = unpack_from("<Q", data, 40)
    step, count, shn = unpack_from("<HHH", data, 58)
    require(data[:6] == b"\x7fELF\x02\x01" and step == 64 and count, "ELF64")
    sections = [unpack_from("<IIQQQQIIQQ", data, at+64*i) for i in range(count)]
    [sym] = [s for s in sections if s[1] == 2]
    st = sections[sym[6]]
    require((st[1], st[2], st[8]) == (3, 0, 1), "expected non-allocated string table")
    out = bytearray(data)
    base = len(out)
    out.extend(data[st[4]:st[4]+st[5]])
    ids, unused = {}, set()
    for i, pos in enumerate(range(sym[4], sym[4]+sym[5], 24)):
        nm, info, _, k, value = unpack_from("<IBBHQ", data, pos)
        if info == 18 and k:
            s = strings(data, st[4]+nm)
            if s in selection:
                section = strings(data, sections[shn][4]+sections[k][0])
                require(section == b".text."+s and not value, s)
                ids[i] = s
                unused.add(k)
                pack_into("<I", out, pos, len(out)-base)
                out.extend(HIDDEN+s+b"\0")
    require(len(set(ids.values())) == len(ids), "ELF duplicate definition")
    for sec in sections:
        if sec[1] != 4 or sec[7] in unused:
            continue
        for _, info, _ in iter_unpack("<QQq", memoryview(data)[sec[4]:sec[4]+sec[5]]):
            require(info >> 32 not in ids, ("live reference to old body", sec[7]))
    pack_into("<QQ", out, at+64*sym[6]+24, base, len(out)-base)
    return out, set(ids.values())


def build(fmt, original, index, objects, results, out, platform=None):
    require(digest(original) == BASE[fmt], "expected the pinned original native archive")
    require((fmt == "elf") == (platform is not None), "supply platform.o for ELF only")
    parts = list(records(index, objects, results, fmt))
    selected = {s for i,s,b in parts} - PROGRAMS
    require(len(selected) == 33854, "inventory")
    stream = members(original)
    first, nil, table = next(stream)
    require(first == 8 and not nil, "first ar member")
    original_index = {}
    symbol_count = 0
    for name, ref in symbols(table):
        require(not name.startswith(HIDDEN), "name collision")
        if name in selected:
            require(name not in original_index, "duplicate original")
            original_index[name] = ref
        symbol_count += 1
    require(set(original_index) == selected, "missing original definition")
    patch = retire_coff if fmt == "coff" else retire_elf
    out.mkdir(parents=True)
    dll = out/"libLeanAsm.a"
    if platform is not None:
        # The Linux link places this standalone platform object before the archive.
        keys = {b"initialize_Init_System_Platform", b"meta_initialize_Init_System_Platform"}
        data, found = patch(pinned(platform, PLATFORM), keys)
        require(keys == found, "platform entries")
        save(out/"platform.o", data)
    offsets = {}
    changed = {}
    old = set()
    with dll.open("xb") as f:
        f.write(b"!<arch>\n")
        write(f, b"", bytes(len(table)))
        head = f.tell()
        for i, name, data in parts:
            if name in selected:
                changed[name] = f.tell()
                write(f, f"I{i:05d}.o".encode(), data)
        for offset, member, data in stream:
            body, found = patch(data, selected)
            require(not (found & old) and all(original_index[s] == offset for s in found), member)
            old.update(found)
            offsets[offset] = f.tell()
            write(f, member, body)
        require(old == selected and len(offsets) == 12115, "incorrect archive inventory")
        # Each original public name is kept in the same order. Only offsets change.
        new_index = bytearray(table)
        for i, (name, offset) in enumerate(symbols(table)):
            pack_into(">I", new_index, 4+i*4, changed.get(name, offsets[offset]))
        f.seek(8)
        write(f, b"", new_index)
        require(f.tell() == head, "archive header size")
    check = members(dll)
    _, _, names = next(check)
    seen = {}
    for offset, member, data in check:
        if member.startswith(b"I"):
            i = int(member[1:6])
            _, key, expected = parts[i]
            require(data == expected and key not in seen, member)
            seen[key] = offset
    require(seen == changed, "new member bytes")
    for oldpair, newpair in zip(symbols(table), symbols(names), strict=True):
        name, offset = oldpair
        require(newpair == (name, seen.get(name, offsets[offset])), name)
    report = dict(format=fmt, original=BASE[fmt], archive=digest(dll), size=dll.stat().st_size,
                  members=len(offsets)+len(changed), replaced=len(changed), original_members=len(offsets),
                  public_symbols=symbol_count, standalone_excluded=len(PROGRAMS))
    if platform:
        report["platform"] = digest(out/"platform.o")
    save(out/"Archive.json", (json.dumps(report, sort_keys=True, indent=2)+"\n").encode())
    print("PASS", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fmt", choices=["coff", "elf"])
    for name in ("original", "index", "objects", "results", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--platform", type=Path)
    build(**vars(p.parse_args()))
