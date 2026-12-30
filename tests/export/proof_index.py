#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Join the pinned v5 full-graph proof report to both native module indices."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import zipfile

INDICES = {
    "Windows": "639b73427e316a57ee6f4dd80b9af489251fabb57e453248fbc0dd1b7bbf87ac",
    "Linux": "5153454f63a6c8d5e61c5654e825e302f4aa5df722c2fca3226b845be13506d0",
}
REPORT = "065826760cf9be0c549538033aa8bbf2f31972ef7a160dd13b0b757c42e5af9a"
CATALOG = "3874176f02b57da733b9799976c3386d16a0780aa70d9a3b0504b02b1bc799b6"
REDUCTIONS_REPORT = "676e7715f26960e15792c0e25f4685a673d35497e58991552159b1f898cf773e"
REDUCTIONS_CATALOG = "c009d13bf410f0620340b66643035b019a7df76c64bdc06ecfaad731234834ab"
HISTORY_REPORT = "bded2ba3a4ab741f7a2874c491dc03444b32c1688b7df886dea71cf9dc23ae48"
HISTORY_CATALOG = "8466ddf6e8c1a073adf498bd0bbd6a1b84a5f6ed64735dcc3dec1b2c6d7fb2a4"
ASSOCIATIVE_REPORT = "d334beb9c0559a83fbb91856f13826496a12397b98415ef4d1af8079efeb1360"
ASSOCIATIVE_CATALOG = "83967017c59eaab23cdbaed394bbc5e5b36e9d2bb92c5db55ec34c0259447764"
OLD_REPORT = "362722c3cbad70e6e661452a148907dcf7654322455fd267edf582c65764432a"
OLD_CATALOG = "a63df16adeefe3b744c5ff73a839cc373ae2bff446bed3ab10333054fbf20f3f"
SNAPSHOTS = {
    REPORT: (CATALOG, 15077, 51663760),
    REDUCTIONS_REPORT: (REDUCTIONS_CATALOG, 13996, 51749139),
    HISTORY_REPORT: (HISTORY_CATALOG, 13739, 51803958),
    ASSOCIATIVE_REPORT: (ASSOCIATIVE_CATALOG, 13437, 51662015),
    OLD_REPORT: (OLD_CATALOG, 13218, 51673073),
}


def require(condition, why):
    if not condition:
        raise ValueError(why)


def index(archive, host):
    entry = "LeanAsm-Modules-" + host + "-x64/INDEX.tsv"
    with zipfile.ZipFile(archive) as z:
        info, = [i for i in z.infolist() if i.filename == entry]
        require(0 < info.file_size <= 8 << 20, "unexpected index size")
        raw = z.read(info)
    require(sha256(raw).hexdigest() == INDICES[host], "unrecognized " + host + " module index")
    records = {}
    for row in raw.splitlines()[1:]:
        fields = row.split(b"\t")
        name, key = fields[0], fields[-1].rsplit(b"/", 1)[-1]
        require(len(fields) == 12 and name not in records and name and key, "bad module row")
        records[name] = key, fields[9], fields[10]
    require(len(records) == len({v[0] for v in records.values()}) == 12120, "duplicate key")
    return records


def make(raw, win, linux):
    report = sha256(raw).hexdigest()
    require(report in SNAPSHOTS, "expected a stage 124, 117, 114 or 110 full import report")
    require(len(win) == 12120 and win.keys() == linux.keys(), "different module sets")
    seen = set()
    totals = Counter()
    counts = None
    out = bytearray()
    for line in raw.splitlines():
        op, *args = line.split(b"\t")
        if op == b"unit":
            require(counts is None and int(args[0]) == len(seen), "unit order")
            path = args[1]
            require(path.endswith(b".olean"), "bad module suffix")
            name = path[:-6].replace(b"/", b".")
            require(name in win and name not in seen, "unexpected or repeated module")
            wid, wi, wr = win[name]
            lid, li, lr = linux[name]
            require(wid == lid, "module IDs differ")
            # File order and report unit number are not the module ID.
            line = b"\t".join([op, wid, name, wi, li, wr, lr])
            seen.add(name)
            counts = Counter()
        elif op == b"module":
            require(counts is not None and list(map(int, args)) == [
                sum(counts.values()), counts[b"checked"], counts[b"unsupported"], 0
            ], "invalid module totals")
            totals.update(counts)
            counts = None
        else:
            require(counts is not None and op in (b"checked", b"unsupported"), "unknown verdict")
            require(len(args) == (1 if op == b"checked" else 4) and args[0], "bad theorem row")
            counts[op] += 1
        require(len(line) <= 512 and b"\0" not in line, "overlong or binary record")
        out.extend(line)
        out.append(10)
    require(counts is None and seen == win.keys(), "incomplete report")
    expected, count, size = SNAPSHOTS[report]
    require(len(raw) == size, "unexpected report length")
    require(totals == {b"checked": count, b"unsupported": 585804-count}, "unexpected totals")
    require(sha256(out).hexdigest() == expected, "catalog bytes changed")
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--windows", type=Path, required=True)
    p.add_argument("--linux", type=Path, required=True)
    p.add_argument("--report", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    require(a.report.stat().st_size in {size for _, _, size in SNAPSHOTS.values()},
            "unexpected report size")
    raw = make(a.report.read_bytes(), index(a.windows, "Windows"), index(a.linux, "Linux"))
    with a.out.open("xb") as f:
        f.write(raw)
    print("Verified 12120 modules and 585804 theorem records", len(raw), sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
