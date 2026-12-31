#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Split the pinned Windows library listings into an offline member browser."""
from argparse import ArgumentParser
from collections import Counter
import csv
from io import BytesIO, StringIO
import json
from pathlib import Path
import zipfile
from library_package import PROFILE, ROOT, TEST, check, digest, file_hash, filename, hashes, verified

NAME = "LeanAsm-Library-Members"


def preview(text, kind):
    if kind == "import":
        check(text.startswith(b".import ") and text.count(b"\n") == 1, "import")
        return text.decode("ascii").rstrip()
    check(text.startswith(b".reloc64 COFF\n"), "member")
    code = text.find(b"\t.code ")
    check((code >= 0) == (kind == "code"), "classification")
    start = text.rfind(b"\n", 0, code)+1 if code >= 0 else 0
    rows = text[start:start+8192].splitlines()[:11 if code >= 0 else 5]
    related = []
    for row in rows:
        if b"\t# fixup " in row:
            name = row.split(b"\t# fixup ")[1].split(b" ", 2)
            if len(name) == 3:
                pos = text.find(b" "+name[1]+b"\t# "+name[2]+b"\n")
                if pos >= 0:
                    ref = text[text.rfind(b"\n", 0, pos)+1:text.index(b"\n", pos)]
                    if b"\t.reloc " in ref and ref not in related:
                        related.append(ref)
    if not related:
        pos = text.find(b"\t.reloc ")
        if pos >= 0:
            related.append(text[text.rfind(b"\n", 0, pos)+1:text.index(b"\n", pos)])
    return b"\n".join(rows+([b""]+related[:3] if related else [])).decode("ascii")


def pack(a):
    spec = verified(a.library/"link-reloc.json", PROFILE)
    details = json.loads(spec)
    tsv = verified(a.library/"MEMBERS.tsv", details["members_sha256"])
    rows = list(csv.DictReader(StringIO(tsv.decode("ascii")), delimiter="\t"))
    check(len(rows) == 14001, "member count")
    inputs = json.loads((ROOT/"windows/lean-rebuild.json").read_bytes())
    table, view = {}, []

    def add(k, data):
        check(k not in table, k)
        info = zipfile.ZipInfo(NAME+"/"+filename(k), (2026, 12, 31, 0, 0, 0))
        info.create_system = 3
        info.external_attr = 0o100644 << 16
        z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
        table[k] = digest(data)

    with zipfile.ZipFile(a.output, "x") as z:
        add("LICENSE", (ROOT/"LICENSE").read_bytes())
        for k, pin in sorted(inputs["licenses"].items()):
            check(k.startswith("LICENSES/"), k)
            add(k, verified(a.licenses/filename(k[9:]), pin))
        add("link-reloc.json", spec)
        add("MEMBERS.tsv", tsv)
        for key in dict.fromkeys(r["input"] for r in rows):
            meta = details["inputs"][key]
            src = BytesIO(verified(a.library/filename(meta["source"]), meta["source_sha256"]))
            check(src.readline().split()[:2] == [b".library", meta["variant"].encode()], key)
            types = Counter()
            for r in rows:
                if r["input"] != key:
                    continue
                h = src.readline().rstrip(b"\n").split(b" ", 3)
                n, m = int(r["bytes"]), int(r["text"])
                name, kind = r["member"], r["kind"]
                check(h == [b".member", b"%08x" % n, b"%08x" % m, name.encode()], name)
                body = src.read(m)
                check(len(body) == m and digest(body) == r["text_sha256"], name)
                types[kind] += 1
                view.append([Path(key).name, name, kind, int(r["offset"]), n, m,
                             int(r["code"]), int(r["other"]), r["object_sha256"],
                             r["text_sha256"], preview(body, kind)])
                num = "%05d" % len(view)
                add("Members/"+num[:2]+"/"+num+".s", body)
            check(types == meta["members"] and src.read() == b".end\n", key)
        check(len(view) == len(rows) and len(set(v[0] for v in view)) == 32, "coverage")
        check(all(tuple(s[i] for i in [1, 8, 9]) == (r["member"], r["object_sha256"],
                  r["text_sha256"]) for s, r in zip(view, rows, strict=True)), "order")
        page = (TEST/"Members.html").read_text("utf-8")
        data = json.dumps(view, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")
        check(page.count("@@CONTENTS@@") == 1, "template")
        add("Index.html", page.replace("@@CONTENTS@@", data).encode("utf-8"))
        add("SHA256SUMS.txt", hashes(table))
    with zipfile.ZipFile(a.output) as z:
        check(len(table) == len(z.namelist()) == len({k.lower() for k in table}), "duplicate")
        for k, pin in table.items():
            check(digest(z.read(NAME+"/"+k)) == pin, k)
    print("PASS", len(view), "members", len(table), "files", a.output.stat().st_size,
          file_hash(a.output))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for k in ("library", "licenses", "output"):
        parser.add_argument("--"+k, type=Path, required=True)
    pack(parser.parse_args())
