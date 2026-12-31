#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Account for every input byte of the final Linux x86-64 Elan link."""
import argparse
from collections import Counter
import subprocess
import sys
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import unpack_from
import tarfile


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return sha256(data).hexdigest()


def members(data):
    """Read a non-thin GNU ar. Offsets, including odd paddings, stay relative to file."""
    require(data[:8] == b"!<arch>\n", "archive signature")
    strings, pos = b"", 8
    while pos < len(data):
        header = data[pos:pos+60]
        require(header[58:] == b"\x60\n", "member header")
        name = header[:16].rstrip(b" ")
        size = header[48:58].rstrip(b" ")
        require(size.isdigit(), "member length")
        start, end = pos+60, pos+60+int(size)
        require(end <= len(data), "member bounds")
        if name == b"//":
            require(not strings, "duplicate name table")
            strings = data[start:end]
        elif name not in (b"/", b"/SYM64/"):
            if name.startswith(b"/"):
                require(name[1:].isdigit(), "member index")
                index = int(name[1:])
                require(0 <= index < len(strings) and
                        (not index or strings[index-1:index] == b"\n"), "string start")
                name = strings[index:strings.index(b"/\n", index)]
            else:
                require(name.endswith(b"/"), "short member")
                name = name[:-1]
            require(name and not any(c in name for c in b"/\\\x00\t\r\n"), name)
            yield name.decode("ascii"), start, end
        if end & 1:
            require(data[end:end+1] == b"\n", "alignment")
        pos = end+(end & 1)
    require(pos == len(data), "archive end")


def table(z):
    def part(k):
        rec = z.getmember("out/capture/"+k)
        require(rec.isfile() and 0 < rec.size <= (1 << 28), k)
        return z.extractfile(rec).read()

    args = part("Args").split(b"\0")
    require(args[-1] == b"", "terminated args")
    args = [x.decode("ascii") for x in args[:-1]]
    trace = part("Trace").decode("ascii").splitlines()
    files = {}
    for src, prefix, code, words in (("Paths", "", "A", args), ("Extra", "Chosen/", "L", trace)):
        for line in part(src).decode("ascii").splitlines():
            raw, name = line.split("\t")
            require(raw.isdigit() and raw == str(int(raw)), raw)
            i = int(raw)
            require(i < len(words) and words[i] == name, line)
            key = code+f"{i:03d}"
            require(key not in files, key)
            files[key] = name, part(prefix+raw)
    return args, trace, files


def elf(data):
    require(data[:7] == b"\x7fELF\x02\x01\x01" and data[16:20] == b"\x01\x00\x3e\x00", "x86-64 object")
    base, = unpack_from("<Q", data, 40)
    size, count, index = unpack_from("<HHH", data, 58)
    require(size == 64 and 0 < index < count and base+count*64 <= len(data), "section table")
    code = reloc = symbols = sections = 0
    for idx in range(count):
        _, typ, flags, _, offset, length = unpack_from("<IIQQQQ", data, base+64*idx)
        require(typ == 8 or offset+length <= len(data), "section range")
        if flags & 4 and length:
            code += length
            sections += 1
        if typ in (2, 4):
            require(length % 24 == 0, "table length")
            if typ == 2:
                symbols += length//24
            else:
                reloc += length//24
    return dict(code=code, sections=sections, symbols=symbols, relocations=reloc, headers=count)


def scan(files):
    for key, (path, data) in files.items():
        if path.endswith(".o"):
            yield key, path.rsplit("/", 1)[1], 0, len(data)
        elif path.endswith((".a", ".rlib")):
            for name, start, end in members(data):
                yield key, name, start, end


def header(name, size, mode=b"644"):
    require(0 < len(name) <= 16 and 0 < size <= 128 << 20, (name, size))
    stamp = b"0           0     0     " + mode.ljust(8) if mode else b" "*32
    return name.ljust(16) + stamp + str(size).encode().ljust(10) + b"\x60\n"


def assemble(names, symbols, parts):
    """Independent GNU layout oracle. Payloads and references use ordinal numbers."""
    require(0 < len(parts) == len(names) <= 1024, "members")
    require(len(symbols) <= 65536, "index")
    index = b"".join(n + b"\0" for _, n in symbols)
    index += b"\0" * (len(index) & 1) if index else b"\0"*4
    total = 4+4*len(symbols)+len(index)
    strings = bytearray()
    objects = bytearray()
    offsets = []
    for name, data in zip(names, parts, strict=True):
        require(re.fullmatch(rb"[A-Za-z0-9_.+-]{1,255}", name) and name not in (b".", b".."), name)
        if len(name) >= 16:
            ref = b"/"+str(len(strings)).encode()
            strings += name+b"/\n"
        else:
            ref = name+b"/"
        offsets.append(len(objects))
        objects += header(ref, len(data)) + data
        if len(data) & 1:
            objects += b"\n"
    if len(strings) & 1:
        strings += b"\n"
    table = header(b"//", len(strings), b"")+strings if strings else b""
    prefix = b"!<arch>\n"+header(b"/", total, b"0")
    start = len(prefix)+total+len(table)
    width = len(symbols).to_bytes(4, "big")
    refs = b"".join((start+offsets[i]).to_bytes(4, "big") for i, _ in symbols)
    return prefix + width + refs + index + table + objects


def plan(original, parts):
    """The archive order and symbol ownership are metadata, never executable paths."""
    entries = list(members(original))
    require([original[a:b] for _, a, b in entries] == parts, "object contents or order changed")
    offsets = {start-60: i for i, (_, start, _) in enumerate(entries)}
    names = [name.encode() for name, _, _ in entries]
    require(original[8:24].rstrip() == b"/", "expected 32-bit symbol index")
    size = int(original[56:66])
    body = original[68:68+size]
    count, = unpack_from(">I", body)
    require(count <= 65536 and count*4+4 <= len(body), "symbol table bounds")
    symbol_names = body[4*count+4:].split(b"\0")
    symbols = []
    for i in range(count):
        offset, = unpack_from(">I", body, 4+4*i)
        name = symbol_names[i]
        require(offset in offsets and re.fullmatch(rb"[!-~]{1,4096}", name), "indexed member")
        symbols.append((offsets[offset], name))
    require(assemble(names, symbols, parts) == original, "GNU archive layout")
    lines = [b".elfar64 "+sha(original).encode()]
    lines.extend(b"m "+x for x in names)
    lines.extend(b"s %08x " % i + name for i, name in symbols)
    lines.append(b"end")
    return b"\n".join(lines)+b"\n", len(symbols)


def collect(files):
    """Keep every slot and use unique .o ordinals for repeated content."""
    unique, slots, objects = {}, [], []
    for key, name, start, end in scan(files):
        obj = files[key][1][start:end]
        h = sha(obj)
        if h not in unique:
            require(len(objects) < 10000, "object count")
            unique[h] = len(objects)
            objects.append((key, name, obj))
        n = unique[h]
        require(objects[n][2] == obj, "unequal object")
        slots.append((key, name, start, end, h, n))
    return slots, objects


def write(p, b):
    with p.open("xb") as out:
        require(out.write(b) == len(b), p)


def manifest(files, slots, objects, folder):
    """One header per unique GNU archive. libgcc occurs twice in the linker trace."""
    result = {}
    for key, (path, data) in files.items():
        ids = [slot[-1] for slot in slots if slot[0] == key]
        entry = dict(bytes=len(data), sha256=sha(data))
        name = path.rsplit("/", 1)[1]
        if path.endswith((".a", ".rlib")):
            source, count = plan(data, [objects[i][2] for i in ids])
            if key == "L174":
                require(data == files["L173"][1] and path == files["L173"][0], key)
                continue
            write(folder/(key+".s"), source)
            entry.update(objects=ids, members=len(ids), symbols=count, name=name,
                         text_sha256=sha(source))
        elif path.endswith(".o"):
            require(len(ids) == 1, key)
            entry.update(object=ids[0], name=name)
        else:
            entry.update(runtime=path)
        result[key] = entry
    return result


def instructions(raw, report):
    """Read byte columns of GNU objdump -d -z -w -M intel, including executable padding."""
    base, = unpack_from("<Q", raw, 40)
    count, = unpack_from("<H", raw, 60)
    code = bytearray()
    for i in range(count):
        flags, _, pos, size = unpack_from("<QQQQ", raw, base+64*i+8)
        if flags & 4:
            code += raw[pos:pos+size]
    if not code:
        return []
    lines = re.findall(rb"^\s*([0-9a-f]+):\s*\t((?:[0-9a-f]{2} )+)\s*\t([^\n\r]*)", report, re.M)
    chunks = [bytes.fromhex(b.decode()) for _, b, _ in lines]
    require(b"".join(chunks) == code and all(1 <= len(b) <= 15 for b in chunks), "objdump coverage")
    return chunks


def export(view, base, key, obj, gnu=None):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tests/fieldview"))
    from project import project
    sys.path.pop(0)

    def execute(*args):
        subprocess.run(args, stdin=subprocess.DEVNULL, check=True,
                       stdout=subprocess.DEVNULL, timeout=1800)

    src = base/"Assembly"/(key+".s")
    out = base/"Restored"/(key+".o")
    listing = base/"Listings"/(key+".txt")
    first = base/"Objects"/(key+".o")
    execute(view, "dump", first, src)
    execute(view, "build", src, out)
    execute(view, "list", out, listing)
    fields, data = src.read_bytes(), listing.read_bytes()
    require(obj == out.read_bytes() and b"\t.hex " not in fields, "round trip "+key)
    expected, stats = project(obj, fields)
    require(data == expected, "listing "+key)
    info = elf(obj)
    require((stats["bytes"], stats["sections"]) == (info["code"], info["sections"]), "code "+key)
    actual = [bytes.fromhex(line.split(b"\t", 2)[1].decode()) for line in data.splitlines()
              if not line.startswith(b"#")]
    if gnu and actual:
        p = subprocess.run([gnu, "-d", "-z", "-w", "-M", "intel", first],
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=900, check=True)
        require(actual == instructions(obj, p.stdout), "instruction boundaries "+key)
    return [key, len(obj), len(fields), len(data), sha(obj), sha(fields), sha(data),
            dict(stats), len(actual), fields.count(b"\t.reloc "), fields.count(b"\t.elfsym "),
            fields.count(b"\tlock\t"), fields.count(b"\tdata16 rex64\t")]


def generate(archive, base, view=None, objdump=None):
    """The captured tar is trusted. No tar paths are extracted onto the filesystem."""
    with tarfile.open(archive, "r:*") as z:
        _, _, files = table(z)
    slots, objects = collect(files)
    base.mkdir(parents=True)
    for k in ("Headers", "Objects", "Assembly", "Restored", "Listings"):
        (base/k).mkdir()
    layout = manifest(files, slots, objects, base/"Headers")
    write(base/"Plan.json", (json.dumps(layout, sort_keys=True, indent=2)+"\n").encode())
    write(base/"Slots.json", (json.dumps(slots, indent=2)+"\n").encode())
    summary, stats = [], Counter()
    for index, (group, name, obj) in enumerate(objects):
        key = f"{index:04d}"
        stats.update(elf(obj))
        write(base/"Objects"/(key+".o"), obj)
        if view:
            summary.append(export(view, base, key, obj, objdump))
    if view:
        write(base/"ObjectStats.json", (json.dumps(summary, indent=2)+"\n").encode())
    print("PASS", len(objects), "distinct objects", len(slots), "slots", len(layout),
          "unique link inputs", dict(stats))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture", type=Path, help="trusted tar with out/capture from capture.sh")
    p.add_argument("output", type=Path, help="new directory")
    p.add_argument("--view", type=Path, help="also export, reassemble and inspect with lean-elan-view")
    p.add_argument("--objdump", type=Path, help="optional GNU disassembler to verify instruction boundaries")
    a = p.parse_args()
    if a.objdump and not a.view:
        p.error("--objdump requires --view")
    generate(a.capture, a.output, a.view and a.view.resolve(strict=True),
             a.objdump and a.objdump.resolve(strict=True))
