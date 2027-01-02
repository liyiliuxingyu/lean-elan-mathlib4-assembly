#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit five result sets, replay policy transitions and rebuild the native report stream."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from struct import pack
import zipfile

HERE = Path(__file__).resolve().parent
STAGES = (155, 157, 158, 159, 164)
CHECKED, CONDITIONAL, UNSUPPORTED, REJECTED = (
    b"checked", b"conditional-propext", b"unsupported", b"rejected")
STATUS = (CHECKED, CONDITIONAL, UNSUPPORTED, REJECTED)
REFERENCE = b"module\ttheorem\tassembly\tofficial_axioms\n"


def require(ok, context):
    if not ok:
        raise ValueError(context)


def write(path, data):
    with path.open("xb") as f:
        f.write(data)


def stream_hash(f):
    h = sha256()
    for block in iter(lambda: f.read(1 << 20), b""):
        h.update(block)
    return h.hexdigest()


def verify_archive(reader, spec):
    pins = spec["pins"]
    info = spec["archive"]
    require(len(reader.infolist()) == len(pins) == info["files"], "file count")
    require(set(reader.namelist()) == set(pins), "unexpected names")
    require(sum(pair[0] for pair in pins.values()) == info["unpacked"], "unpacked total")
    for key, (size, pin) in pins.items():
        entry = reader.getinfo(key)
        require(entry.file_size == size and entry.compress_type == 8 and
                (entry.external_attr >> 28) == 8, key)
        with reader.open(entry) as f:
            require(stream_hash(f) == pin, key)


def rows(blob, modules, strict):
    # Validate the unit and module boundary rows in addition to individual statuses.
    expected = (CHECKED, UNSUPPORTED, REJECTED) if strict else (CHECKED, UNSUPPORTED, REJECTED, CONDITIONAL)
    source = BytesIO(blob)
    for i, (package, name) in enumerate(modules):
        path = name.replace(b".", b"/") + b".olean"
        require(source.readline() == b"unit\t%d\t%s\n" % (i, path), ("unit", i))
        seen = set()
        counts = Counter()
        for line in source:
            require(line.endswith(b"\n") and b"\0" not in line and b"\r" not in line, name)
            parts = line[:-1].split(b"\t")
            kind = parts[0]
            if kind == b"module":
                want = [len(seen)] + [counts[x] for x in expected]
                require(parts[1:] == [str(v).encode() for v in want], ("summary", i))
                break
            require(kind in expected and len(parts) == (2 if kind in STATUS[:2] else 5), ("tag", i))
            require(all(parts) and parts[1] not in seen, ("name", i, parts[1]))
            if kind in STATUS[2:]:
                require(parts[2] in (b"type", b"proof"), ("position", i))
            if kind == REJECTED:
                require(parts[2:] == [b"proof", b"kernel", b"-"], ("diagnosis", i))
            counts[kind] += 1
            seen.add(parts[1])
            yield i, parts
        else:
            raise ValueError(("incomplete unit", name))
    require(not source.read(1), "trailing rows")


def named_result(line, package, module, name, status):
    # Printed names retain # on numeric components. The command line uses decimal.
    query = re.sub(rb"(^|\.)#([0-9]+)(?=\.|$)", rb"\1\2", name)
    code = b"0" if status == CHECKED else b"4"
    require(line == b"\t".join((package, module, name, status, query, code))+b"\n", (module, name))


def compare_stage(reader, seq, modules, prev, first, failed, expect):
    direct = reader.read(f"{seq}/Direct.tsv")
    strict = reader.read(f"{seq}/Strict.tsv")
    require(direct == reader.read(f"{seq}/Packed.tsv"), ("packed input", seq))
    named = None if seq == 155 else BytesIO(reader.read(f"{seq}/Named.tsv"))
    by_package = defaultdict(Counter)
    hist, statuses, strict_counts, reasons = (Counter() for _ in range(4))
    seen = bytearray()
    identity = sha256()
    additions = 0
    rejects = []
    both = zip(rows(direct, modules, False), rows(strict, modules, True), strict=True)
    for i, ((j, d), (k, s)) in enumerate(both):
        require(j == k and d[1] == s[1], ("strict key", i))
        identity.update(pack("<II", j, len(d[1])))
        identity.update(d[1])
        package, mod = modules[j]
        kind, theorem = d[:2]
        if kind == CONDITIONAL:
            require(s[0] == UNSUPPORTED and s[3:] == [b"axiom", b"propext"], ("propext", i))
        elif kind == UNSUPPORTED:
            require(s[0] == UNSUPPORTED, ("scope", i))
            reasons[d[3].decode()] += 1
        else:
            require(d == s, ("policy", i))
        if kind == REJECTED:
            rejects.append([mod.decode(), theorem.decode()])
            failed.add(i)
        code = STATUS.index(kind)
        seen.append(code)
        if prev is not None:
            old = prev[i]
            require(old >= 2 or old == code, ("lost or changed result", mod, theorem))
            hist[(old, code)] += 1
        if code < 2 and (prev is None or prev[i] >= 2):
            if named is not None:
                named_result(named.readline(), package, mod, theorem, kind)
            first[i] = seq
            additions += 1
        by_package[package][code] += 1
        statuses[code] += 1
        strict_counts[s[0]] += 1
    require(named is None or not named.read(1), ("trailing individual results", seq))
    labels = [x.decode() for x in STATUS]
    counts = {labels[k]: v for k, v in statuses.items()}
    trans = {labels[a]+"->"+labels[b]: v for (a, b), v in hist.items()}
    groups = {k.decode(): {labels[c]: v for c, v in data.items()} for k, data in by_package.items()}
    require(counts == expect["status"] and groups == expect["groups"], ("counts", seq))
    require(dict(reasons) == expect["limits"] and rejects == expect["rejected"], ("diagnostics", seq))
    require(trans == expect["transition"] and additions == expect["gains"], ("changes", seq))
    require({k.decode(): v for k, v in strict_counts.items()} == expect["strict_status"], ("strict", seq))
    print("PASS", seq, len(seen), "declarations,", additions, "accepted since previous checkpoint", flush=True)
    return seen, identity.digest(), direct, strict


def references(reader, targets, expect):
    found = {}
    hits = Counter()
    for group in sorted(expect["hits"]):
        with reader.open("Lean/"+group+".tsv") as f:
            for line in f:
                require(line.endswith(b"\n"), ("truncated export", group))
                unit, index, name, refs, deps = line[:-1].split(b"\t")
                key = unit, name
                if key in targets:
                    require(found.setdefault(key, deps) == deps, ("import disagreement", group, key))
                    hits[group] += 1
    require(hits == expect["hits"] and len(found) == len(targets) == expect["matched"], "reference coverage")
    out = bytearray(REFERENCE)
    for (mod, name), status in targets.items():
        deps = found[mod, name]
        require(deps == (b"" if status == CHECKED else b"propext"), ("axioms", mod, name, deps))
        out.extend(b"\t".join((mod, name, status, deps)) + b"\n")
    print("PASS", len(found), "accepted declarations agree with the Lean exports", flush=True)
    return bytes(out)


def audit(archive, out):
    spec = json.loads((HERE/"history.json").read_bytes())
    require(archive.stat().st_size == spec["archive"]["bytes"], "archive size")
    with archive.open("rb") as f:
        require(stream_hash(f) == spec["archive"]["sha256"], "archive SHA-256")
    out.mkdir(parents=True)
    with zipfile.ZipFile(archive) as reader:
        verify_archive(reader, spec)
        modules = [tuple(l.split(b"\t")) for l in reader.read("Modules.tsv").splitlines()]
        require(len(modules) == len({m for _, m in modules}) == spec["corpus"]["modules"], "module list")
        previous = None
        previous_order = None
        first, failed = {}, set()
        n = spec["corpus"]["declarations"]
        for seq in STAGES:
            previous, order, direct, strict = compare_stage(
                reader, seq, modules, previous, first, failed, spec["history"][str(seq)])
            require(len(previous) == n and previous_order in (None, order), ("declaration order", seq))
            previous_order = order
        supported = {}
        repaired = []
        # Compact lines support a self-contained, searchable offline reader.
        listing = bytearray()
        for i, (j, row) in enumerate(rows(direct, modules, False)):
            kind, name = row[:2]
            mod = modules[j][1]
            require(kind != REJECTED, ("unresolved rejection", i))
            if kind != UNSUPPORTED:
                supported[mod, name] = kind
            if i in failed:
                require(kind == CHECKED, ("previous rejection", i))
                repaired.append((i, mod.decode(), name.decode()))
            rec = (str(j).encode(), name, str(previous[i]).encode(), str(first.get(i, 0)).encode(),
                   b"1" if i in failed else b"0", *row[2:])
            listing.extend(b"\t".join(rec) + b"\n")
        require(len(first) == len(supported) and len(repaired) == 7, "history reconciliation")
        official = references(reader, supported, spec["reference"])
        require(sha256(official).hexdigest() == spec["official"]["sha256"], "official table ordering")
        review = pack("<4sIII", b"LPR1", len(direct), len(strict), len(official)) + direct + strict + official
        require(sha256(review).hexdigest() == spec["review"]["sha256"], "native input")
        write(out/"Review.bin", review)
        write(out/"Modules.tsv", reader.read("Modules.tsv"))
        write(out/"Declarations.tsv", listing)
        write(out/"Repairs.json", (json.dumps(repaired, ensure_ascii=False, indent=2)+"\n").encode())
        print("PASS rebuilt", len(review), "bytes", spec["review"]["sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("out", type=Path, help="new directory")
    audit(**vars(parser.parse_args()))
