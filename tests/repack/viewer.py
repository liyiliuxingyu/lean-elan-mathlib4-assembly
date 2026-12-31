#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Cross-check every instruction field against the original member and table before displaying it."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
import io
import json
import sys

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent/"reloc"))
from verify import require, verify


def digest(b):
    return sha256(b).hexdigest()


def members(raw):
    stream = io.BytesIO(raw)
    require(stream.read(8) == b"!<arch>\n", "library magic")
    files = {}
    while head := stream.read(60):
        require(len(head) == 60 and head[-2:] == b"\x60\n", "member")
        n = int(head[48:58])
        data = stream.read(n)
        key = head[:16].strip().decode("ascii")
        require(key.endswith("/") and len(data) == n, key)
        if key != "/":
            require(key[:-1] not in files, "duplicate")
            files[key[:-1]] = data
        if n % 2:
            require(stream.read(1) == b"\n", "padding")
    require(len(files) == 9, "sample scope")
    return files


def rows(data, listing, elf):
    stats = verify(data, listing)
    locations = {}
    records = []
    lines = listing.decode("ascii").splitlines()
    for i, line in enumerate(lines):
        if "\t# fixup " not in line:
            continue
        insn, note = line.split("\t# fixup ")
        start, code = insn.split("\t", 1)
        field, kind, sym = note.split(" ", 2)
        begin, offset = int(start, 16), int(field, 16)
        end = int(lines[i+1][:8], 16)
        require(begin <= offset <= end-4 and end-begin <= 15, start)
        require(offset not in locations, field)
        locations[offset] = [begin, data[begin:end].hex(), code.replace("\t", " "), kind, sym]
    require(len(locations) == stats["code"], "fixups")

    def section(number):
        if elf:
            sh = unpack_from("<Q", data, 40)[0] + number*64
            return unpack_from("<Q", data, sh+24)[0], unpack_from("<Q", data, sh+8)[0] & 4
        sh = 20 + 40*(number-1)
        return unpack_from("<I", data, sh+20)[0], unpack_from("<I", data, sh+36)[0] & 0x20

    for line in lines:
        if "\t.reloc " not in line:
            continue
        expr, sym = line.split("\t# ", 1)
        loc, _, sec, rel, index, *extra, kind = expr.split()
        pos, number, offset, symbol = (int(k, 16) for k in (loc, sec, rel, index))
        base, code = section(number)
        addr = base+offset
        n = 8 if kind in ("ADDR64", "ABS64") else 4
        addend = int.from_bytes(data[pos+16:pos+24], "little", signed=True) if elf else None
        if code:
            start, raw, insn, fmt, name = locations.pop(addr)
            require((fmt, name, n) == (kind, sym, 4), loc)
        else:
            start, raw, insn = addr, data[addr:addr+n].hex(), ""
        record = data[pos:pos+(24 if elf else 10)].hex()
        records.append([start, raw, insn, addr-start, pos, number, offset, symbol, addend, kind, sym, record])
    require(not locations and len(records) == stats["code"]+stats["data"], "coverage")
    return [stats["code"], stats["data"], digest(data), sorted(records)]


def collect(root):
    obj = {}
    pins = json.loads((BASE/"expected.json").read_bytes())["samples"]
    for t in ("Windows", "Linux"):
        src, rebuilt = root/t/"Export", root/t/"Box"
        cat = (src/"ASSEMBLY.json").read_bytes()
        require(digest(cat) == pins[t], t)
        info = json.loads(cat)
        native = (rebuilt/"NATIVE.json").read_bytes()
        require(digest(native) == info["native"], t)
        files = json.loads(native)
        archive = (rebuilt/"libLeanAsm.a").read_bytes()
        units = (rebuilt/"MODULES.tsv").read_bytes()
        require(digest(archive) == files["archive_sha256"] and
                digest(units) == files["modules_sha256"], "archive")
        blobs = members(archive)
        for k, h in files["programs"].items():
            blobs[k] = (rebuilt/k).read_bytes()
            require(digest(blobs[k]) == h, k)
        for line in units.decode("ascii").splitlines()[1:]:
            mod, _, _, member, _, pin, *_ = line.split("\t")
            data = blobs.pop(member)
            k = "src/"+mod+".s"
            text = (src/k).read_bytes()
            require(digest(data) == pin and digest(text) == info["files"][k], mod)
            obj.setdefault(mod, {})[t] = rows(data, text, t == "Linux")
        require(not blobs and len(obj) == 14, "modules")
    n = [sum(pair[t][i] for pair in obj.values() for t in pins) for i in range(2)]
    require(n == [26111, 1164], n)
    return obj


def render(results, out, local=False):
    data = json.dumps(collect(results), ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    template = (BASE/"viewer.html").read_text("utf8")
    links = ""
    if local:
        listing = [
            ("00-双平台重建与Win7自测-147.cmd", "快速自测"),
            ("00-用两个程序重建Lean和Elan-147.cmd", "重建 Windows"),
            ("00-用汇编重建七个Linux程序-147.cmd", "重建 Linux"),
            ("00-看懂同一条调用的两个结果-146.html", "和位与进位"),
            ("00-比较GCC与Clang的汇编-145.html", "编译器对照"),
            ("00-最新入口-143.html", "完整工具包"),
        ]
        links = "".join(f'<a href="{p}">{txt}</a>' for p, txt in listing)
    page = template.replace("<!--RELATED-->", links).replace("<!--RECORDS-->", data.replace("<", "\\u003c"))
    with out.open("xb") as f:
        f.write(page.encode("utf8"))
    print("PASS 28 module objects, 26111 instructions, 1164 other fields", digest(page.encode()))


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("results", type=Path, help="result folder from Win7-Test.cmd or Linux.sh")
    ap.add_argument("output", type=Path)
    ap.add_argument("--local", action="store_true", help="add links for the local demonstration folder")
    args = ap.parse_args()
    render(args.results, args.output, args.local)
