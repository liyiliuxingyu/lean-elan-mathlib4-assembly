# SPDX-License-Identifier: Apache-2.0
"""Optional differential traversal of the complete pinned .olean file set."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
from pathlib import Path
import subprocess
import sys


def summarize(rows):
    body = "".join(f"{name}\t" + "\t".join(map(str, row)) + "\n" for name, row in rows)
    digest = hashlib.sha256(body.encode()).hexdigest()
    totals = tuple(map(sum, zip(*(row for _, row in rows))))
    t, n, calls, changed, substituted, abstracted = totals
    print(f"{len(rows)} modules, {t} theorem records, {n} unique nodes within modules")
    print(f"{12*n} shifts, {6*n} substitutions, {2*n} abstractions, {20*n} comparisons")
    print(f"Changed roots: {changed}, {substituted}, {abstracted}")
    print(f"SHA-256 {digest}")
    if len(rows) != 1471 or digest != "d1de18a75da04784243603bd2318b00f2b6e88a22939ea781ce73062cf23ba86":
        raise ValueError("unexpected module set or observation counts")
    return body


def main(exe, root, output, jobs):
    lib = Path(root)
    modules = sorted(lib.rglob("*.olean"))
    if len(modules) != 1471 or jobs < 1:
        raise ValueError("expected the 1,471 official Linux modules and a positive job count")

    def check(path):
        p = subprocess.run([exe, path], capture_output=True, text=True)
        if p.returncode or len(p.stdout.splitlines()) != 1:
            raise RuntimeError(f"{path} ({p.returncode}): {p.stderr}\n{p.stdout}")
        values = tuple(map(int, p.stdout.split()))
        _, n, c, h, s, a = values
        if min(values) < 0 or c != 18*n or h > 12*n or s > 6*n or a > 2*n:
            raise ValueError(f"{path}: invalid comparison counts {values}")
        return path.relative_to(lib).as_posix(), values

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        rows = sorted(pool.map(check, modules))
    Path(output).write_text(summarize(rows), encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:4], int(sys.argv[4]))
