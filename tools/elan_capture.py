#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Read an isolated trusted Elan capture, verify the reference and recreate the fixed layout."""
import argparse
from pathlib import Path
import tarfile

from elan_elf import generate as objects, require, sha
from elan_layout import ELAN, generate as layout


def regenerate(capture, output, view, objdump):
    with tarfile.open(capture, "r:*") as z:
        def read(name, limit):
            item = z.getmember(name)
            require(item.isfile() and 0 < item.size <= limit, name)
            return z.extractfile(item).read()

        image = read("out/bin/elan", 6 << 20)
        require(sha(image) == ELAN, "changed Elan executable, regenerate the profile separately")
        mapping = read("out/capture/Map", 32 << 20).decode("utf-8")
    output.mkdir(parents=True)
    folder = output/"Generated"
    objects(capture, folder, view.resolve(strict=True), objdump and objdump.resolve(strict=True))
    layout(folder, image, mapping, output/"Layout")
    require(sha((output/"Layout/Elan.emap").read_bytes()) ==
            "6be09aa5470e02b396bc21190f02b5d12632839944267457a5311b572bdf7737", "layout pin")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture", type=Path)
    p.add_argument("output", type=Path, help="new directory")
    p.add_argument("view", type=Path, help="native lean-elan-view")
    p.add_argument("--objdump", type=Path, help="compare every executable byte with GNU disassembly boundaries")
    regenerate(**vars(p.parse_args()))
