#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Embed the six exact source excerpts and checked machine bytes in an offline page."""
from hashlib import sha256
import json
from pathlib import Path
import re

from check_scalar import require
from check_link import GROUPS, vectors


def digest(b):
    return sha256(b).hexdigest()


def build(files):
    source = files["Mathlib/Data/UInt.lean"].decode().replace("\r\n", "\n")
    c = files["input.c"].decode()
    require(files["Expected.txt"] == b"".join(vectors()), "reference mismatch")
    rows = [[int(v) for v in row.split()] for row in files["Expected.txt"].splitlines()]
    funcs = []
    docs = {"rows": rows, "functions": funcs, "c": digest(c.encode())}
    for target, program in [("Windows", "Byte-Table.exe"), ("Linux", "byte-table")]:
        obj = files[f"Module/{target}/Direct.o"]
        binary = files[f"{target}/{program}"]
        docs[target] = {"hash": digest(obj), "bytes": len(obj), "exe": digest(binary), "size": len(binary)}
    for col, key in enumerate(GROUPS):
        name = "toChar" if key == "ToChar" else "isASCII"+key
        symbol = "lp_mathlib_UInt8_"+name
        lean = source.split("def "+name+" ", 1)[1].split("\n\n", 1)[0]
        require(lean.count("def ") == 0 and "end UInt8" not in lean, name)
        definition, = re.findall(r"^LEAN_EXPORT uint(?:8|32)_t "+symbol+r"\(uint8_t v_[^)]*\)\{", c, re.M)
        begin = c.index(definition)
        depth = 1
        for end in range(begin+len(definition), len(c)):
            depth += (c[end] == "{") - (c[end] == "}")
            if not depth:
                break
        body = c[begin:end+1]
        require(body in c and body.count("{") == body.count("}"), key)
        unit = {"short": key, "name": name, "symbol": symbol, "lean": "def "+name+" "+lean,
                "body": body, "count": sum(row[col+1] != 0 for row in rows)}
        for target in ("Windows", "Linux"):
            obj = files[f"Module/{target}/Direct.o"]
            def fragment(file, end):
                text = files[f"Module/{target}/{file}"].decode().replace("\r", "")
                require(text.count("\n"+symbol+":") == 1, file, key)
                excerpt = symbol+":"+text.split("\n"+symbol+":", 1)[1].split(end, 1)[0].rstrip()
                require(excerpt in text, file)
                return excerpt
            clang = fragment("Clang.s", "# -- End function")
            code = fragment("Code.s", "\n\n")
            listing = fragment("Listing.txt", "\n\n")
            size = int(re.search(r"Disassembly of section [^\n]+\s+bytes (\d+)", listing)[1])
            lines = []
            expected = 0
            for line in listing.splitlines():
                if re.match("^[0-9a-f]{8}  ", line):
                    fields, insn = line.split("\t", 1)
                    a, b, raw = fields.split(None, 2)
                    offset, pos, payload = int(a, 16), int(b, 16), bytes.fromhex(raw)
                    require(offset == expected and obj[pos:pos+len(payload)] == payload, key, target, line)
                    lines.append([b, payload.hex(" "), insn.replace("\t", " ")])
                    expected += len(payload)
            require(expected == size > 0, key, target, expected, size)
            unit[target] = {"clang": clang, "code": code, "listing": lines, "size": size,
                            "scalar": files[f"Selected/{target}/{key}.s"].decode().rstrip()}
        funcs.append(unit)
    doc = (Path(__file__).parent/"Table.html").read_text(encoding="utf-8")
    require(doc.count("@@CHECKED@@") == 1, "template")
    data = json.dumps(docs, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
    return doc.replace("@@CHECKED@@", data).encode()
