#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Combine a successful Windows field rebuild with the pinned offline module data."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import zipfile

ARCHIVE = "1bf3449f51ef83a83e1b3cc3a8adfe8c20defb6f0863853c39b52dd0b18b6a1a"
INVENTORY = "60a216e4d968624ca6508d529c9812d7da6eff125ac25ec97d3c6ba7bf950194"
MATCH = "b7d37440ddcbb9e37f59dd08b5caf78624424228ed75431d0b3cc1ca57208b69"
FIELDS = "e7d965226973c2114a87bf8256f04849fc304da4df0f36156915520573afb63c"
ROOT = "LeanAsm/"
GROUPS = {"Lean-4.39", "Lean-Builder", "Elan-4.2.4"}


def check(ok, context):
    if not ok:
        raise ValueError(str(context))


def plain(p):
    for q in (p, *p.parents):
        st = q.lstat()
        check(not stat.S_ISLNK(st.st_mode) and not getattr(st, "st_file_attributes", 0)
              & stat.FILE_ATTRIBUTE_REPARSE_POINT, "indirect path " + str(q))
    check(p.is_file() or p.is_dir(), p)
    return p


def sha(f, dest=None):
    m = hashlib.sha256()
    for part in iter(lambda: f.read(4 << 20), b""):
        m.update(part)
        if dest is not None:
            check(dest.write(part) == len(part), "short write")
    return m.hexdigest()


def digest(p):
    with p.open("rb") as f:
        return sha(f)


def unique_run(boot, key):
    runs = [p for p in plain(boot / key).glob("Run-*") if p.is_dir()]
    check(len(runs) == 1, "select a single successful Boot directory")
    return plain(runs[0])


def rebuilt(boot, files):
    check(digest(plain(boot / "MATCH.txt")) == MATCH, "incomplete field rebuild")
    lean, elan = unique_run(boot, "Lean"), unique_run(boot, "Elan")
    tools = plain(boot / "Second/bin")
    new = {}
    for key in files:
        name = PurePosixPath(key).name
        src = None
        if key.startswith("Lean-4.39/bin/"):
            src = lean / name
        elif key.startswith("Elan-4.2.4/bin/"):
            src = elan / "elan.exe"
        elif key.startswith("Lean-Builder/lib/"):
            src = lean / ("Native" if name == "libLeanAsm.a" else "Support") / name
        elif key.startswith("Lean-Builder/llvm/lib/") and (
                "/clang/" not in key or name == "libclang_rt.builtins-x86_64.a"):
            src = boot / "Libraries" / name
        elif key in ("Lean-Builder/lean-object.exe", "Lean-Builder/lean-assemble.exe"):
            src = tools / name
        if src is not None:
            new[key] = plain(src)
    check(len(new) == 49, "rebuilt inventory")
    new["Lean-Builder/lean-fields.exe"] = plain(tools / "lean-fields.exe")
    files["Lean-Builder/lean-fields.exe"] = FIELDS
    return new


def build(old, boot, out):
    plain(old)
    plain(boot)
    plain(out.parent)
    check(not os.path.lexists(out), "output already exists")
    check(digest(old) == ARCHIVE, "wrong complete Windows archive")
    print("Verified complete Windows archive", flush=True)
    with zipfile.ZipFile(old) as z:
        raw = z.read(ROOT + "SHA256SUMS.txt")
        check(hashlib.sha256(raw).hexdigest() == INVENTORY, "wrong inventory")
        files = {}
        for line in raw.decode().splitlines():
            h, key = line.split("  ", 1)
            if key.split("/", 1)[0] in GROUPS:
                check("\\" not in key and ":" not in key and ".." not in key.split("/")
                      and key not in files and not key.startswith("/"), key)
                files[key] = h
        check(len(files) == 74038 and len({key.casefold() for key in files}) == len(files),
              "inconsistent archive inventory")
        new = rebuilt(boot, files)
        out.mkdir()
        plain(out)
        total = 0
        for count, key in enumerate(sorted(files, key=lambda k: (k not in new, k)), 1):
            p = out / key
            p.parent.mkdir(parents=True, exist_ok=True)
            with (new[key].open("rb") if key in new else z.open(ROOT + key)) as f, p.open("xb") as dest:
                check(sha(f, dest) == files[key], "bad input " + key)
            check(digest(p) == files[key], "bad copy " + key)
            total += p.stat().st_size
            if count == len(new) or count % 5000 == 0:
                print("Verified", count, "files", total, "bytes", flush=True)
    manifest = dict(base=ARCHIVE, match=MATCH, files=len(files), bytes=total,
                    material={key: p.relative_to(boot).as_posix() for key, p in sorted(new.items())},
                    modules=12120, olean=sum(k.endswith(".olean") for k in files))
    data = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    with (out / "ORIGIN.json").open("xb") as dst:
        dst.write(data)
    files["ORIGIN.json"] = hashlib.sha256(data).hexdigest()
    with (out / "SDK.sha256").open("xb") as dst:
        dst.write("".join(h + "  " + k + "\n" for k, h in sorted(files.items())).encode())
    print("PASS", len(new), "files from field rebuild,", len(files), "verified entries", flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "boot", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    build(*[p.absolute() for p in (args.archive, args.boot, args.output)])
