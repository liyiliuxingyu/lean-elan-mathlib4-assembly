#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Package a verified field SDK and five drivers. Includes only named inputs."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import zipfile

from field_sdk import check, digest, plain, sha

SRC = Path(__file__).resolve().parent.parent
INDEX = "cd03382ec85de08b7d20bb694d7772cc1df3e440aa9acd98c0639b4727df3339"
BINS = {
    "lean-field-link.exe": "cf046068003b69f9df99e9c70d4d7d53fd86bd170b3de936796195de7a739fa6",
    "lean-fieldview.exe": "68071624860eb38362e727f3afcd3db54f89fe0bde1d7bfab9d6b63f3cfd22df",
    "LeanFieldBuild.exe": "672bf9377acd87cbcd310417286b789d28cf8a85fb1bd053b41e0ddbdf5ef57c",
    "LeanFieldInspect.exe": "2037b0d118171e7c850b1be6c1eadc7d67dc4895ea3997f9012b06d2b31591c9",
    "LeanFieldStudio.exe": "50812ba81558e71000fae32a9809be9f0b06ec17e09c98dd19185ee18321c4c0",
}
VERIFY = "19217e4527ff67bbf9b86b725e095509a916d19fe5f80f49c1e41ec1d33eb969"


def listing(d):
    return "".join(h + "  " + k + "\n" for k, h in sorted(d.items())).encode()


def canonical(root):
    old = (root / "SDK.sha256").read_bytes()
    rows = {k: h for h, k in (s.split("  ", 1) for s in old.decode().splitlines())}
    check(len(rows) == len(old.splitlines()) == 74040, "SDK inventory")
    raw = (root / "ORIGIN.json").read_bytes()
    check(rows["ORIGIN.json"] == sha256(raw).hexdigest(), "origin record")
    meta = json.loads(raw)
    for k, v in meta["material"].items():
        meta["material"][k] = re.sub(r"^(Lean|Elan)/Run-[0-9A-Fa-f]+-[0-9A-Fa-f]+/", r"\1/Run-*/", v)
    origin = (json.dumps(meta, sort_keys=True, indent=2) + "\n").encode()
    rows["ORIGIN.json"] = sha256(origin).hexdigest()
    normalized = listing(rows)
    return rows, origin, normalized


def text(path, windows=False, bom=False):
    s = plain(SRC / path).read_text(encoding="utf8").replace("\r\n", "\n")
    return (s.replace("\n", "\r\n") if windows else s).encode("utf-8-sig" if bom else "utf8")


def wrapper(name):
    flag = "--batch" if name == "Field-Test.cmd" else "--smoke"
    return ('@echo off\r\nsetlocal EnableExtensions DisableDelayedExpansion\r\n'
            'pushd "%~dp0Lean-Builder" || exit /b 2\r\n'
            'if /i "%~1"=="' + flag + '" (call ' + name + ' ' + flag + ') else (call ' + name + ')\r\nset "rc=%errorlevel%"\r\npopd\r\nexit /b %rc%\r\n').encode()


def build(sdk, drivers, verifier, target):
    for p in [drivers, verifier, target.parent, sdk / "SDK.sha256", sdk / "ORIGIN.json"]:
        plain(p)
    rows, origin, normalized = canonical(sdk)
    check(sha256(normalized).hexdigest() == INDEX, "wrong SDK")
    extra = {
        "ORIGIN.json": origin, "SDK.sha256": normalized,
        "LICENSE": text("LICENSE"),
        "README.txt": text("tests/fieldview/Studio.txt", True, True),
        "Open.cmd": wrapper("Field-Open.cmd"),
        "Test.cmd": wrapper("Field-Test.cmd"),
        "Lean-Builder/examples/ConditionDemo.lean": text("examples/ConditionDemo.lean"),
        "Lean-Builder/examples/Truth.txt": text("tests/fieldview/Truth.txt"),
        "Lean-Builder/Field-Open.cmd": text("windows/Field-Open.cmd", True),
        "Lean-Builder/Field-Test.cmd": text("windows/Field-Test.cmd", True),
    }
    for name, pin in {**BINS, "VerifyAssembly.exe": VERIFY}.items():
        raw = plain(verifier if pin == VERIFY else drivers / name).read_bytes()
        check(sha256(raw).hexdigest() == pin, name)
        extra["Lean-Builder/" + name] = raw
    check(set(extra) & set(rows) == {"ORIGIN.json"}, "name collision")
    rows.update({key: sha256(data).hexdigest() for key, data in extra.items()})
    check(len({k.casefold() for k in rows}) == len(rows) == 74055, "package inventory")
    extra["SHA256SUMS.txt"] = listing(rows)
    rows["SHA256SUMS.txt"] = sha256(extra["SHA256SUMS.txt"]).hexdigest()
    # Validate ancestor directories once per source folder, including Windows junctions.
    folders = set()
    with zipfile.ZipFile(target, "x", allowZip64=True) as z:
        for i, key in enumerate(sorted(rows), 1):
            if key in extra:
                src = io.BytesIO(extra[key])
            else:
                p = sdk / key
                if p.parent not in folders:
                    plain(p.parent)
                    folders.add(p.parent)
                st = p.lstat()
                check(p.is_file() and not p.is_symlink() and
                      not (getattr(st, "st_file_attributes", 0) & 0x400), key)
                src = p.open("rb")
            info = zipfile.ZipInfo("LeanAsm/" + key, (2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (0o100755 if key.endswith((".cmd", ".exe")) else 0o100644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            info._compresslevel = 3
            with src, z.open(info, "w", force_zip64=True) as out:
                check(sha(src, out) == rows[key], "source changed " + key)
            if i % 5000 == 0:
                print("Packed", i, key, flush=True)
    print("PASS", len(rows), rows["SHA256SUMS.txt"], target.stat().st_size, digest(target), flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("sdk", "drivers", "verifier", "output"):
        cli.add_argument(arg, type=Path)
    a = cli.parse_args()
    build(*(p.absolute() for p in (a.sdk, a.drivers, a.verifier, a.output)))
