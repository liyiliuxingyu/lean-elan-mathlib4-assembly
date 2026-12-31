#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Export a verified stage 151 Windows or Linux object collection as readable listings."""
from argparse import ArgumentParser
from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path, PurePosixPath
from struct import pack
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests" / "fieldview"))
from project import project, records, require

INDEXES = {
    "Windows": ("1c1f114bcb3536203cd3befd2abce674a3b76a11fa62823afb32f46854d6dc73", 16709),
    "Linux": ("65cc17c89531ec6d15e0abd8a7e89faba94982c26ce96e76a207a5a0b1dfa9be", 12295),
}
VIEWERS = {
    "68071624860eb38362e727f3afcd3db54f89fe0bde1d7bfab9d6b63f3cfd22df",
    "eb8832c6471f73985fbd28da364e7e592df900e52175142f724a6425cb816c0e",
}
NOTICES = "51d1b4b00905b9f927358757f25aabe7d51512eb52656cc463988ffc740243aa"
LICENSE = "8b28515ffffc5c0fe2807d8ae3735b00b324d9b7ce807dd63ff6ac8922fbce7e"
COUNTS = ("sections", "bytes", "instructions", "directives", "strings", "fixups")
COLUMNS = ("key", "target", "group", "name", "path", *COUNTS, "object_bytes", "object_sha256",
           "field_bytes", "field_sha256", "view_bytes", "view_sha256")


def digest(data):
    return sha256(data).hexdigest()


def verified(path, expected):
    body = path.read_bytes()
    require(digest(body) == expected, str(path))
    return body


def catalog(fields, target):
    expected, count = INDEXES[target]
    raw = verified(fields / "Catalog.tsv", expected)
    rows = list(csv.DictReader(StringIO(raw.decode()), delimiter="\t"))
    require(len(rows) == count == len({p["path"].casefold() for p in rows}), "catalog size")
    require(all(p["target"] == target for p in rows), "platform")
    return rows


def chunks(rows):
    batch, size = [], 0
    for row in rows:
        n = int(row["text_bytes"])
        if batch and (len(batch) == 192 or n + size > 48 << 20):
            yield batch
            batch, size = [], 0
        batch.append(row)
        size += n
    if batch:
        yield batch


def native(viewer, scratch, bodies):
    with TemporaryDirectory(dir=scratch) as directory:
        src = Path(directory) / "input"
        dst = Path(directory) / "result"
        with src.open("xb") as f:
            f.write(pack("<8sII", b"LEANOBJS", len(bodies), 0))
            for body in bodies:
                f.write(pack("<I", len(body)))
                f.write(body)
        subprocess.run([viewer, "list-all", src, dst], cwd=directory, stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, check=True)
        return dst.read_bytes()


class Export:
    def __init__(self, out, fields, target):
        self.out = out
        self.target = target
        self.rows = catalog(fields, target)
        self.entries = {}
        self.manifest = {}
        self.total = Counter()
        self.groups = Counter()
        out.mkdir()
        for name, pin in [("LICENSE", LICENSE), ("Notices.zip", NOTICES)]:
            self.save(name, verified(fields / name, pin))

    def save(self, name, data):
        p = self.out / name
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("xb") as stream:
            require(stream.write(data) == len(data), "short write")
        self.manifest[name] = digest(data)

    def append(self, row, view, stats):
        key = row["key"]
        require(key not in self.entries and row["target"] == self.target, key)
        path = PurePosixPath(row["path"]).with_suffix(".txt").as_posix()
        self.save(path, view)
        entry = {k: row[k] for k in ("key", "target", "group", "name", "object_bytes", "object_sha256")}
        entry.update(path=path, field_bytes=row["text_bytes"], field_sha256=row["text_sha256"],
                     view_bytes=len(view), view_sha256=self.manifest[path])
        for name in COUNTS:
            value = stats[name]
            self.total[name] += value
            entry[name] = value
        self.entries[key] = entry
        self.groups[row["group"]] += 1
        self.total["objects"] += 1
        self.total["text"] += len(view)
        if not stats["sections"]:
            self.total["no_code"] += 1

    def finish(self):
        require(len(self.entries) == len(self.rows), "incomplete collection")
        table = StringIO()
        writer = csv.DictWriter(table, fieldnames=COLUMNS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(self.entries[row["key"]] for row in self.rows)
        self.save("Catalog.tsv", table.getvalue().encode())
        report = dict(target=self.target, format="LEANVIEW", groups=dict(self.groups), totals=dict(self.total),
                      catalog=self.manifest["Catalog.tsv"], fields=INDEXES[self.target][0])
        self.save("Summary.json", (json.dumps(report, indent=2, sort_keys=True) + "\n").encode())
        self.save("Data.sha256", "".join(v + "  " + k + "\n" for k, v in sorted(self.manifest.items())).encode())
        print("PASS", self.target, self.manifest["Data.sha256"], dict(self.total), flush=True)


def run(target, fields, objects, viewer, output):
    require(digest(viewer.read_bytes()) in VIEWERS, "unexpected field viewer")
    report = Export(output, fields, target)
    for n, batch in enumerate(chunks(report.rows), 1):
        bodies = [verified(objects / PurePosixPath(row["path"]).with_suffix(".o"),
                           row["object_sha256"]) for row in batch]
        packed = native(viewer, output, bodies)
        for row, raw, view in zip(batch, bodies, records(packed), strict=True):
            source = verified(fields / row["path"], row["text_sha256"])
            expected, counts = project(raw, source)
            require(expected == view, row["key"])
            report.append(row, view, counts)
        if n % 8 == 0:
            print("Checked", len(report.entries), "of", len(report.rows), flush=True)
    report.finish()


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("target", choices=INDEXES)
    for k in ["fields", "objects", "viewer", "output"]:
        cli.add_argument(k, type=Path)
    a = cli.parse_args()
    run(a.target, *(p.absolute() for p in (a.fields, a.objects, a.viewer, a.output)))
