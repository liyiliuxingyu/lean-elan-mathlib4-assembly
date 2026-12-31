#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Bundle the field-based GUI rebuild kit and the small standalone desktop."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests/gui"
PINS = json.loads((TESTS / "pins.json").read_bytes())


def digest(data):
    return sha256(data).hexdigest()


def verify(key, data):
    if digest(data) != PINS[key]:
        raise ValueError(f"unexpected bytes for {key}")
    return data


def add_pin(match):
    return PINS[match[1]]


def build(inspect, examples, apps, linux, output):
    parent = "LeanAsm-GUI-Rebuild/"
    items = {}

    def add(key, data, pin=None):
        if key in items:
            raise ValueError(f"duplicate {key}")
        items[key] = verify(pin or key, data)

    verify("inspect", inspect.read_bytes())
    with zipfile.ZipFile(inspect) as original:
        for item in original.infolist():
            key = item.filename.removeprefix("LeanAsm-Field-Inspect/")
            if key in PINS:
                add(key, original.read(item))
    for name in ("Windows", "Linux"):
        add("Ready/examples/"+name+".o", (examples/(name+"-Basic.o")).read_bytes(), name+"/Basic.o")
    add("Ready/LeanFieldDesk.exe", (apps/"bin/LeanFieldDesk.exe").read_bytes(), "Windows/LeanFieldDesk.exe")
    for key in ("gui-link", "dialog-tool"):
        add("Linux/"+key+".s", (linux/(key+".s")).read_bytes())
    for name in ("LeanFieldBuild", "LeanFieldDesk", "LeanFieldStudio", "gui-link", "dialog-tool"):
        add("Windows/"+name+".s", (apps/"obj"/(name+".s")).read_bytes())
    for name in ("object.rc", "studio.rc", "application.manifest"):
        data = (ROOT/"windows"/name).read_bytes().replace(b"\r\n", b"\n")
        add("Resources/"+name, data)
    for name in ("LeanFieldDesk", "LeanFieldStudio"):
        key = "Windows/"+name+".s"
        if items[key] != (ROOT/"examples/gui"/key).read_bytes().replace(b"\r\n", b"\n"):
            raise ValueError(f"example and release must agree for {key}")
    expected = {k for k in PINS if k.startswith(("LICENSE", "Ready/", "Resources/"))
                or k.endswith((".s", "/lean-fields.exe", "/lean-link.exe", "/VerifyAssembly.exe",
                               "/lean-fields", "/lean-link-elf"))}
    expected -= {"Windows/studio.s", "Windows/object.s"}
    expected |= {"Ready/LeanFieldDesk.exe", "Ready/examples/Windows.o", "Ready/examples/Linux.o"}
    if set(items) != expected:
        raise ValueError(f"unexpected inventory {set(items) ^ expected}")
    for key in ("Win7-Test.cmd", "Build-Custom.cmd", "Build-Modern.cmd", "Linux.sh"):
        text = re.sub(r"@([A-Za-z0-9./-]+)@", add_pin, (TESTS/key).read_text("utf8"))
        if key.endswith(".cmd"):
            text = text.replace("\n", "\r\n")
        items[key] = text.encode("ascii")
    items["README.txt"] = (TESTS/"Readme.txt").read_text("utf8").replace("\n", "\r\n").encode("utf-8-sig")
    items["Pins.json"] = (TESTS/"pins.json").read_bytes().replace(b"\r\n", b"\n")
    items["SHA256SUMS.txt"] = "".join(digest(b)+"  "+k+"\n" for k, b in sorted(items.items())).encode()
    # The only intentionally editable file is outside the static input manifest.
    title = "汇编与机器码".encode()
    if items["Resources/object.rc"].count(title) != 1:
        raise ValueError("expected one dialog title")
    items["Custom.rc"] = items["Resources/object.rc"].replace(title, "我的汇编窗口".encode())
    with zipfile.ZipFile(output, "x") as z:
        for name, raw in sorted(items.items()):
            f = zipfile.ZipInfo(parent+name, (2026, 1, 1, 0, 0, 0))
            f.create_system = 3
            exe = name.endswith((".cmd", ".sh", ".exe")) or name in ("Linux/lean-fields", "Linux/lean-link-elf")
            f.external_attr = (0o100755 if exe else 0o100644) << 16
            z.writestr(f, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    print("PASS", len(items), digest(output.read_bytes()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("inspect", "examples", "apps", "linux", "output"):
        parser.add_argument(arg, type=Path)
    build(**vars(parser.parse_args()))
