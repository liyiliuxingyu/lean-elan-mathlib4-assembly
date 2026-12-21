#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build an offline search page. No server, npm packages or network required."""
import argparse
import csv
import json
from pathlib import Path


def js(obj):
    return (json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
            .replace("\u2028", r"\u2028").replace("\u2029", r"\u2029"))


def build(root):
    buckets = root/"data"
    buckets.mkdir()
    manifest, group, count, total = [], [], 0, 0
    stats = {"modules": 0, "declarations": 0, "theorems": 0, "placeholders": 0}
    libs = set()

    def flush():
        nonlocal count, group
        if not group:
            return
        n = len(manifest)
        manifest.append([group[0][0], [item[1] for item in group]])
        file = buckets / f"{n}.js"
        file.write_text("acceptChunk(" + str(n) + "," + js([item[2] for item in group]) + ");\n",
                        encoding="utf-8", newline="")
        group, count = [], 0

    with (root/"MODULES.tsv").open(encoding="utf-8", newline="") as mod:
        for row in csv.DictReader(mod, delimiter="\t"):
            if row["view"] == "full":
                libs.add(row["library"])
                stats["modules"] += 1
                stats["declarations"] += int(row["declarations"])
                stats["theorems"] += int(row["theorem"])
    with (root/"DECLARATIONS.tsv").open(encoding="utf-8", newline="") as f:
        reader = csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        if next(reader) != ["library", "module", "name", "public", "full"]:
            raise ValueError("unexpected declarations header")
        for lib, module, name, public, full in reader:
            if not group or group[-1][:2] != [lib, module]:
                if group and (count >= 12000 or lib != group[-1][0]):
                    flush()
                group.append([lib, module, []])
            group[-1][2].append([name, public, full])
            stats["placeholders"] += int(public == "axiom" and full == "theorem")
            count += 1
            total += 1
    flush()
    page = Path(__file__).with_name("browse.html").read_text(encoding="utf-8")
    page = page.replace("/*DATA*/null", js([manifest, sorted(libs)]))
    for tag, value in stats.items():
        page = page.replace("{{" + tag + "}}", f"{value:,}")
    with (root/"index.html").open("x", encoding="utf-8", newline="") as f:
        f.write(page)
    print(f"Index: {total} distinct (library, module, name) rows, {len(manifest)} chunks", stats)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="completed corpus.py output")
    build(parser.parse_args().root)
