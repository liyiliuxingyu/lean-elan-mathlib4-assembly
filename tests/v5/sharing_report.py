#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Create a standalone, offline Chinese index of the added proofs."""
import argparse
import json
from pathlib import Path

from verify_sharing import targets, require


def report(path):
    page = (Path(__file__).parent/"sharing/Search.html.in").read_text(encoding="utf-8")
    rows = [list(item.values()) for item in targets().values()]
    marker = "/*ROWS*/null"
    require(page.count(marker) == 1, marker)
    require(all(len(r) == 9 and not any(c in (r[1]+r[7]) for c in '\\!%&"<>|\r\n') for r in rows),
            "unsupported command character")
    text = json.dumps(rows, separators=(",", ":"), ensure_ascii=True).replace("<", "\\u003c")
    with path.open("x", encoding="utf-8", newline="\n") as f:
        f.write(page.replace(marker, text))
    print("PASS", len(rows), "records in standalone page")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    report(cli.parse_args().output)
