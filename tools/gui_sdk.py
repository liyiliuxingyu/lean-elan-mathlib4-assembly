#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compose a new offline Windows SDK from the verified SDK, GUI kit and rebuilt UI."""
from argparse import ArgumentParser
from hashlib import sha256
import io
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASE = "a16c9c73bcba0a249998ec6d861e7e4cad81c4f18185e5461b8ccd7d3691c86c"
KIT = "297541af04b2a44b594c54548eb5c8c06629d8570c30b4491c3ade49c54d1479"
WINDOW = "17ede1eefdf560ef951ba8d6d3df0762e46ec217f2329260c79c332fa4d9ee17"


def stream(f, dst=None):
    h = sha256()
    while True:
        part = f.read(2**21)
        if not part:
            return h.hexdigest()
        if dst:
            dst.write(part)
        h.update(part)


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def compose(base, kit, window, output):
    for path, pin in [(base, BASE), (kit, KIT), (window, WINDOW)]:
        with path.open("rb") as f:
            require(stream(f) == pin, path)
    scripts = ROOT / "tests/gui"
    with zipfile.ZipFile(base) as sdk, zipfile.ZipFile(kit) as tools:
        prefix = "LeanAsm/"
        manifest = "SHA256SUMS.txt"
        original = sdk.read(prefix+manifest)
        rows = {p: h for h, p in (x.split("  ", 1) for x in original.decode().splitlines())}
        require(len(rows) == 74055 and len(sdk.infolist()) == 74056, "SDK inventory")
        require(rows["Lean-Builder/LeanFieldStudio.exe"] ==
                "50812ba81558e71000fae32a9809be9f0b06ec17e09c98dd19185ee18321c4c0", "previous UI")
        docs = (scripts/"Studio.txt").read_text("utf8").replace("\n", "\r\n")
        open_cmd = (scripts/"Open-Objects.cmd").read_text("ascii").replace("\n", "\r\n")
        changes = {"Lean-Builder/LeanFieldStudio.exe": window.read_bytes(),
                   "README.txt": docs.encode("utf-8-sig"), "Open-Objects.cmd": open_cmd.encode("ascii")}
        require(sha256(changes["Lean-Builder/LeanFieldStudio.exe"]).hexdigest() == WINDOW, "new UI")
        modes = {}
        for info in tools.infolist():
            name = info.filename
            require(name.startswith("LeanAsm-GUI-Rebuild/") and name not in rows and name not in changes, name)
            changes[name] = tools.read(info)
            modes[name] = info.external_attr >> 16
        require(len(changes) == 47, "missing GUI files")
        rows.update({p: sha256(b).hexdigest() for p, b in changes.items()})
        index = "".join(h+"  "+p+"\n" for p, h in sorted(rows.items())).encode()
        changes[manifest] = index
        rows[manifest] = sha256(index).hexdigest()
        require(len(rows) == len({p.casefold() for p in rows}) == 74101, "combined inventory")
        with zipfile.ZipFile(output, "x", allowZip64=True) as dst:
            for i, (name, h) in enumerate(sorted(rows.items()), 1):
                f = zipfile.ZipInfo(prefix+name, (2026, 1, 1, 0, 0, 0))
                f.create_system = 3
                mode = modes.get(name, 0o100755 if name.endswith((".cmd", ".exe")) else 0o100644)
                f.external_attr = mode << 16
                f.compress_type = zipfile.ZIP_DEFLATED
                f._compresslevel = 3
                src = io.BytesIO(changes[name]) if name in changes else sdk.open(prefix+name)
                with src, dst.open(f, "w", force_zip64=True) as writer:
                    require(stream(src, writer) == h, name)
                if i % 10000 == 0:
                    print("Checked and packed", i, flush=True)
        with output.open("rb") as f:
            print("PASS", len(rows), rows[manifest], output.stat().st_size, stream(f), flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for word in ("base", "kit", "window", "output"):
        cli.add_argument(word, type=Path)
    compose(**vars(cli.parse_args()))
