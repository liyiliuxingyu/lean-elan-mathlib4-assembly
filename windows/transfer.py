#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Split the verified Stage 143 archive for transport on a volume with a file size limit."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
NAME = "LeanAsm-Windows-Complete-x64"
CHUNK = 1900 * 1024 * 1024
BLOCK = 4 * 1024 * 1024
CHECKER = "19217e4527ff67bbf9b86b725e095509a916d19fe5f80f49c1e41ec1d33eb969"


def sha(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def transport(source, destination):
    catalog = json.loads((HERE / "verify-packages.json").read_bytes())
    entry, = [x for x in catalog["packages"] if x["label"] == "Complete 143"]
    archive, verifier = source / (NAME + ".zip"), source / "VerifyAssembly.exe"
    if archive.stat().st_size != entry["bytes"] or sha(verifier) != CHECKER:
        raise ValueError("wrong archive length or verifier")
    destination.mkdir(parents=True)
    joined = hashlib.sha256()
    with archive.open("rb") as src:
        for n in range(1, 4):
            left = min(CHUNK, entry["bytes"] - (n - 1) * CHUNK)
            if left <= 0:
                raise ValueError("unexpected part count")
            with (destination / f"{NAME}.part{n}").open("xb") as dst:
                while left:
                    data = src.read(min(BLOCK, left))
                    if not data:
                        raise ValueError("incomplete input")
                    joined.update(data)
                    dst.write(data)
                    left -= len(data)
        if src.read(1) or joined.hexdigest() != entry["sha256"]:
            raise ValueError("changed archive")
    for key, name in (("Join.cmd", "Join.cmd"), ("Transfer.txt", "README.txt")):
        text = (HERE / "distribution" / key).read_text("utf-8")
        with (destination / name).open("xb") as output:
            output.write(text.replace("\n", "\r\n").encode("ascii" if key.endswith(".cmd") else "utf-8-sig"))
    shutil.copyfile(HERE.parent / "LICENSE", destination / "LICENSE")
    with verifier.open("rb") as src, (destination / "VerifyAssembly.exe").open("xb") as dst:
        shutil.copyfileobj(src, dst)
    joined = hashlib.sha256()
    rows = []
    for path in sorted(destination.iterdir()):
        piece = hashlib.sha256()
        with path.open("rb") as stream:
            while data := stream.read(BLOCK):
                piece.update(data)
                if path.suffix.startswith(".part"):
                    joined.update(data)
        if path.name == "VerifyAssembly.exe" and piece.hexdigest() != CHECKER:
            raise ValueError("changed verifier")
        rows.append(f"{piece.hexdigest()}  {path.name}\n")
    if joined.hexdigest() != entry["sha256"]:
        raise ValueError("reread of parts failed")
    with (destination / "SHA256SUMS.txt").open("xb") as dst:
        dst.write("".join(rows).encode())
    print("PASS - three parts and verifier checked", joined.hexdigest())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path, help="directory with the ZIP and the independent verifier")
    cli.add_argument("destination", type=Path, help="fresh directory for all three parts")
    args = cli.parse_args()
    transport(args.source, args.destination)
