#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a single offline HTML file from the independently replayed tables."""
import argparse
import base64
import gzip
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def render(tables, dest):
    spec = json.loads((HERE/"history.json").read_bytes())
    units = (tables/"Modules.tsv").read_bytes()
    data = (tables/"Declarations.tsv").read_bytes()
    if (sha256(units).hexdigest() != spec["pins"]["Modules.tsv"][1] or
            sha256(data).hexdigest() != "2e1b1b975a7758212cdf4d4bf78410e2ddbcfee8fd156f511d864547ebdd3aff"):
        raise ValueError("wrong evidence")
    repairs = json.loads((tables/"Repairs.json").read_bytes())
    if sha256((tables/"Repairs.json").read_bytes()).hexdigest() != \
            "a1f44d00bf37016f15b46b62448da50904d243fb28f40297a57a279b767f6316":
        raise ValueError("wrong rejection history")
    old = spec["history"]["158"]["rejected"]
    ids = [i for i, mod, key in repairs if [mod, key] in old]
    if len(ids) != 3:
        raise ValueError("wrong stage counts")
    doc = (HERE/"Index.html.in").read_text("utf8")
    js = (HERE/"Review.js").read_text("utf8").replace("/* REJECTS */", json.dumps(ids))
    css = (HERE/"Review.css").read_text("utf8")
    body = units + b"\n" + data
    packed = bytearray(gzip.compress(body, compresslevel=6, mtime=0))
    packed[9] = 255
    for key, value in [("APP", js.rstrip()), ("STYLE", css.rstrip()),
                       ("BASE64", base64.b64encode(packed).decode("ascii"))]:
        marker = "/* "+key+" */"
        if doc.count(marker) != 1:
            raise ValueError(marker)
        doc = doc.replace(marker, value)
    with dest.open("xb") as f:
        f.write(doc.encode("utf8"))
    print("PASS", len(units.splitlines()), len(data.splitlines()), sha256(dest.read_bytes()).hexdigest())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("tables", type=Path)
    cli.add_argument("dest", type=Path)
    render(**vars(cli.parse_args()))
