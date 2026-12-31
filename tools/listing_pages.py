#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build an offline Windows or Linux browser archive or a combined local start page."""
import argparse
import base64
import json
from pathlib import Path
import zipfile

from listing_store import check, digest, inputs, pack, save, schedules, verify

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "tests/fieldview"
PARTS = {
    "Windows": "00419681441507ab94f1e97ced3b240ec33d6fe33906a6161a94a79de1910a06",
    "Linux": "0f7f4325280304afdba6425c09632c53ebba341b0eadedf38e41c9e5611e199f",
}
NAMES = {k: "LeanAsm-Listings-" + k + "-x64" for k in PARTS}


def data(source, combined=False):
    t, rows, extra = inputs(source)
    index = verify(source / "Parts.sha256", PARTS[t])
    extra["Parts.sha256"] = index
    pins = {k: h for h, k in (line.split("  ", 1) for line in index.decode().splitlines())}
    items, sample = [], None
    for i, (name, hdr, group) in enumerate(schedules(t, rows)):
        check(name in pins, name)
        for j, r in enumerate(group):
            item = [r[key] for key in ("name", "group", "path", "key", "view_sha256",
                                       "object_sha256", "field_sha256")]
            item += [int(r[key]) for key in ("bytes", "instructions", "fixups", "sections")]
            item += [i, j, int(r["view_bytes"])]
            items.append(item)
            if r["name"] == "Mathlib.Data.Bool.Basic":
                blob = verify(source / name, pins[name])
                sample = json.loads(blob[len(hdr):-3])[j]
    check(len(pins) == i + 1 and len(items) == len(rows) and sample is not None, "parts")
    import gzip
    original = gzip.decompress(base64.b64decode(sample, validate=True))
    pins2 = json.loads((ASSETS / "samples.json").read_bytes())
    check(digest(original) == pins2[t + "/Basic.txt"], "sample hash")
    at = 0x67f if t == "Windows" else 0xf0
    pattern = ("%08x\t0f44c2\tcmove\teax, edx\n" % at).encode()
    changed = original.replace(pattern, ("%08x\t0f45c2\tcmovne\teax, edx\n" % at).encode())
    check(digest(changed) == pins2[t + "/Modified.txt"], "comparison hash")
    demo = dict(original=sample, modified=base64.b64encode(pack(changed)).decode(),
                offset=at, size=len(changed), hash=digest(changed))
    prefix = "Listings-153/" + t + "/" if combined else ""
    model = dict(summary=json.loads(extra["Summary.json"]), rows=items, prefix=prefix, demo=demo)
    if combined:
        model.update(raw=prefix, fields="Fields-151/" + t + "/", objects="Objects-151/" + t + "/")
    extra["Samples/Basic.txt"] = original
    extra["Samples/Modified.txt"] = changed
    return t, model, extra, pins


def render(model):
    source = (ASSETS / "Viewer.html").read_text(encoding="utf8")
    check(source.count("@@JSON@@") == 1, "HTML data slot")
    raw = json.dumps(model, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return source.replace("@@JSON@@", raw).encode()


def combined(source, dest):
    result = {}
    for target in PARTS:
        t, model, _, _ = data(source / target, True)
        check(t == target, target)
        result[t] = model
    page = render(result)
    save(dest, page)
    print("PASS", len(page), digest(page), flush=True)


def archive(source, dest):
    t, model, extra, pins = data(source)
    extra["Index.html"] = render({t: model})
    extra["README.txt"] = (ASSETS / "Listings.txt").read_text(encoding="utf8").encode("utf-8-sig")
    extra["listing_store.py"] = (ROOT / "tools/listing_store.py").read_bytes()
    hashes = {k: digest(v) for k, v in extra.items()}
    hashes.update(pins)
    extra["SHA256SUMS.txt"] = "".join(h + "  " + k + "\n" for k, h in sorted(hashes.items())).encode()
    with zipfile.ZipFile(dest, "x") as z:
        for i, k in enumerate(sorted(set(extra) | set(pins))):
            raw = extra[k] if k in extra else verify(source / k, pins[k])
            entry = zipfile.ZipInfo(NAMES[t] + "/" + k, (2026, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=1)
    print("PASS", t, len(model["rows"]), i + 1, digest(extra["SHA256SUMS.txt"]), flush=True)


if __name__ == "__main__":
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("action", choices=["archive", "combined"])
    cmd.add_argument("source", type=Path)
    cmd.add_argument("output", type=Path)
    args = cmd.parse_args()
    (combined if args.action == "combined" else archive)(args.source, args.output)
