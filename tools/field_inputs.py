#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Bind the .field64 exports to the native link plans and member order."""
from argparse import ArgumentParser
from collections import Counter
import csv
from io import BytesIO, StringIO
import json
from pathlib import Path

from field_package import FIELDS, INDEX_FIELDS
from table_corpus import (TARGETS, check, digest, filename, hashes,
                          save, verified)
from table_restore import catalog

PREVIOUS = {
    "Windows": "d90c62a1531e6ec8441c639967d7214de78fe72a90d857485a0716e222c43f27",
    "Linux": "f4b09975d503cef32161b4950a2aed1601f69d0adc43eb97b726b329a2a48719",
}
LIBRARIES = "6cf302aa48144ecc36c4ee96ff1f8743df2c25b2c574974e34e8804d3f311167"
WIN = "Inputs/Lean-Rebuild/"
RUNTIME = WIN+"Windows-Runtime-Images/"
ELAN = "Inputs/Elan-Rebuild/Elan-Windows-Images/"


def previous(folder, target):
    data = verified(folder/"SHA256SUMS.txt", PREVIOUS[target])
    entries = [line.split("  ", 1) for line in data.decode("ascii").splitlines()]
    result = {filename(k): h for h, k in entries}
    check(len(result) == len(entries), target)
    return result


def replace_plan(data, pairs):
    seen = Counter()
    answer = []
    for line in data.decode("ascii").splitlines():
        row = line.split("\t")
        if row[0] in ("O", "M"):
            name = "Images/"+row[3][:-1]+"s"
            old, new, obj = pairs[name]
            check(row[2] == old and row[4] == obj and row[3].endswith(".o"), name)
            row[2] = new
            seen[name] += 1
        answer.append("\t".join(row)+"\n")
    check(set(seen) == set(pairs) and sum(seen.values()) == 787, "Elan references")
    return "".join(answer).encode("ascii")


def runtime(which, prefix, dest, records, old, original, listing, put):
    def local(k):
        return original(prefix+k)

    def rows(k):
        return list(csv.DictReader(StringIO(local(k).decode("utf-8")), delimiter="\t"))

    units = rows("UNITS.tsv")
    current = rows("RELOCATIONS.tsv")
    names = {row["path"]: row for row in current}
    check(len(units) == len(names) == len(current) == len(records), which)
    pairs = {}
    report = ["path\tobject_sha256\tprior_sha256\tsource_sha256\tbytes\tcode\tother\n"]
    for unit, row in zip(units, records, strict=True):
        k = filename(unit["source"])
        ref = names[k]
        check(row["name"] == unit["unit"] and row["object_sha256"] ==
              unit["object_sha256"] == ref["object_sha256"], k)
        check(k not in pairs and old[prefix+k] == ref["source_sha256"], k)
        check(int(row["relocations"]) == int(ref["code"])+int(ref["other"]), k)
        text = listing(row)
        put(dest+k, text)
        pairs[k] = ref["source_sha256"], row["text_sha256"], row["object_sha256"]
        values = [k, row["object_sha256"], ref["source_sha256"], row["text_sha256"],
                  row["text_bytes"], ref["code"], ref["other"]]
        report.append("\t".join(values)+"\n")
    put(dest+"RELOCATIONS.tsv", "".join(report).encode("utf-8"))
    done = set(pairs) | {"RELOCATIONS.tsv"}
    if which == "Elan":
        put(dest+"ELAN.tsv", replace_plan(local("ELAN.tsv"), pairs))
        done.add("ELAN.tsv")
    for k in sorted(old):
        if k.startswith(prefix) and k[len(prefix):] not in done:
            check(not k.endswith(".s"), k)
            put(dest+k[len(prefix):], original(k))


def libraries(records, original, listing, put):
    data = original("link-reloc.json")
    check(digest(data) == LIBRARIES, "Windows library profile")
    prior = json.loads(data)
    body = original("MEMBERS.tsv")
    check(prior["members_sha256"] == digest(body) and prior["schema"] == 2, "members")
    source = csv.DictReader(StringIO(body.decode("ascii")), delimiter="\t")
    names = source.fieldnames
    lines = ["\t".join(names)+"\n"]
    inputs, count = {}, Counter()
    routine = iter(records)
    for key, rec in prior["inputs"].items():
        name = rec["source"]
        data = original(WIN+"Link-Sources/"+name)
        check(digest(data) == rec["source_sha256"], name)
        old = BytesIO(data)
        out = BytesIO()
        out.write(old.readline())
        counts = Counter()
        for _ in range(sum(rec["members"].values())):
            row = next(source)
            head = old.readline().decode("ascii").rstrip("\n").split(" ", 3)
            check(row["input"] == key and head == [".member", f"{int(row['bytes']):08x}",
                  f"{int(row['text']):08x}", row["member"]], row)
            text = old.read(int(row["text"]))
            check(digest(text) == row["text_sha256"], key)
            kind = row["kind"]
            counts[kind] += 1
            if kind == "import":
                check(text.startswith(b".import "), key)
            else:
                item = next(routine)
                check(text.startswith(b".reloc64 COFF\n"), key)
                check(item["object_sha256"] == row["object_sha256"] and
                      item["object_bytes"] == row["bytes"] and int(item["relocations"]) ==
                      int(row["code"])+int(row["other"]), key)
                text = listing(item)
                row.update(text=str(len(text)), text_sha256=item["text_sha256"])
            head[2] = f"{len(text):08x}"
            out.write((" ".join(head)+"\n").encode("ascii"))
            out.write(text)
            lines.append("\t".join(row[k] for k in names)+"\n")
        check(counts == rec["members"] and old.read() == b".end\n", name)
        count.update(counts)
        out.write(b".end\n")
        data = out.getvalue()
        check(len(data) <= 128 << 20 and b"\n.reloc64 " not in data, name)
        put("Link-Sources/"+name, data)
        inputs[key] = dict(rec, source_sha256=digest(data), source_bytes=len(data))
    check(next(routine, None) is None and next(source, None) is None, "member order")
    check(len(inputs) == 32 and count == {"import": 10371, "code": 3041, "data": 589}, count)
    table = "".join(lines).encode("ascii")
    put("MEMBERS.tsv", table)
    result = dict(inputs=inputs, members_sha256=digest(table), schema=3)
    put("link-fields.json", (json.dumps(result, indent=2, sort_keys=True)+"\n").encode())
    put("Libraries.txt", original("Libraries.txt"))


def convert(folder, old_root, output):
    which, rows = catalog(folder, INDEX_FIELDS, FIELDS)
    old = previous(old_root, which)
    windows = which == "Windows"
    check(not any(output.resolve().is_relative_to(p.resolve()) for p in (old_root, folder)),
          "choose a separate directory")
    output.mkdir()
    files, used = {}, set()

    def put(k, data):
        check(k not in files, k)
        save(output/filename(k), data)
        files[k] = digest(data)

    def original(k):
        return verified(old_root/k, old[k])

    def listing(row):
        k = row["key"]
        check(k not in used, k)
        used.add(k)
        data = verified(folder/row["path"], row["text_sha256"])
        check(data.startswith(b".field64 COFF\n" if windows else b".field64 ELF\n")
              and len(data) == int(row["text_bytes"]) and b"\t.hex " not in data, k)
        return data

    def group(name):
        return [r for r in rows if r["key"].startswith(name+"/")]

    if windows:
        libraries(group("Libraries"), original, listing, put)
        runtime("Elan", ELAN, "Elan/", group("ElanSupport"), old, original, listing, put)
    else:
        startup = original("Startup/Objects.txt")
        ids = {k: h for k, h in (line.split() for line in startup.decode().splitlines())}
        check(len(ids) == 3, "musl")
        for row in group("Startup"):
            check(ids.pop(Path(row["path"]).stem) == row["object_sha256"], "startup")
            put(row["path"], listing(row))
        check(not ids, "startup coverage")
        put("Startup/Objects.txt", startup)
        put("Startup/COPYRIGHT", original("Startup/COPYRIGHT"))
    runtime(which, RUNTIME if windows else "Runtime/", "Runtime/", group(which+"Support"),
            old, original, listing, put)
    src = (WIN if windows else "")+"Modules/"
    control = original(src+"ASSEMBLY.json")
    manifest = json.loads(control)
    check(manifest["format"] == "LeanAsm.reloc64.v1" and
          manifest["native"] == old[src+"NATIVE.json"], which)
    check((json.dumps(manifest, indent=2)+"\n").encode() == control, "catalog encoding")
    manifest["format"] = "LeanAsm.field64.v1"
    table = manifest["files"]
    check(len(table) == 12134, which)
    for k in ("NATIVE.json", "MODULES.tsv"):
        put("Modules/"+k, original(src+k))
    for k, h in table.items():
        check(h == old[src+k], k)
        if not k.startswith("src/"):
            put("Modules/"+k, original(src+k))
    modules = group(which)
    for i, row in enumerate(modules, 1):
        k = "src/"+row["name"]+".s"
        check(k in table, k)
        put("Modules/"+k, listing(row))
        table[k] = row["text_sha256"]
        if not i % 2000:
            print("Checked", which, i, flush=True)
    check(len(modules) == len([k for k in table if k.startswith("src/")]) == 12120, which)
    check(len(used) == TARGETS[which], "every listing used exactly once")
    put("Modules/ASSEMBLY.json", (json.dumps(manifest, indent=2)+"\n").encode())
    put("SHA256SUMS.txt", hashes(files))
    print("PASS", which, len(used), len(files), files["SHA256SUMS.txt"])


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("package", type=Path)
    p.add_argument("previous", type=Path, help="unpacked Windows 148 or Linux 147 full build")
    p.add_argument("output", type=Path, help="new directory")
    a = p.parse_args()
    convert(a.package, a.previous, a.output)
