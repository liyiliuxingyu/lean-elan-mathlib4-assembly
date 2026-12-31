#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Prepare the fixed Windows and Linux tool inputs for elan_kit.py."""
import argparse
import json
import os
from pathlib import Path
import subprocess

from elan_elf import require, sha, write
from elan_kit import TEMPLATES, TOOLS


def support(windows, linux, cross, out):
    """cross contains Windows/ and Linux/ with the seven fixed bootstrap binaries."""
    pins = json.loads((TEMPLATES/"pins.json").read_bytes())
    out.mkdir(parents=True)
    for name in ("Windows", "Linux", "COFF", "ELF", "Expected"):
        (out/name).mkdir()
    for name in pins:
        if name.startswith(("Windows/", "Linux/")):
            b = (cross/name).read_bytes()
            require(sha(b) == pins[name], name)
            write(out/name, b)
    for platform, folder, suffix in (("COFF", windows, ".exe"), ("ELF", linux, "")):
        for tool in TOOLS:
            name = tool+suffix
            data = (folder/name).read_bytes()
            require(sha(data) == pins["Expected/"+name], name)
            write(out/"Expected"/name, data)
    win = os.name == "nt"
    view = out/("Windows/lean-fieldview.exe" if win else "Linux/lean-fieldview")
    for kind, folder in (("COFF", windows), ("ELF", linux)):
        for stem in sorted(set(sum(TOOLS.values(), []))):
            name = kind+"/"+stem+".s"
            subprocess.run([view, "dump", folder/(stem+".o"), out/name],
                           check=True, timeout=120, stdin=subprocess.DEVNULL)
    for key, digest in pins.items():
        require(sha((out/key).read_bytes()) == digest, key)
    print("PASS", len(pins), "pinned bootstrap files, tool sources and reference programs")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for item in ("windows", "linux", "cross", "out"):
        cli.add_argument(item, type=Path)
    support(**vars(cli.parse_args()))
