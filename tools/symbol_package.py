#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the two-seed .typed64 exercise from the pinned binutils and module objects."""
from argparse import ArgumentParser
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import zipfile

from repack_package import ROOT, SEEDS, check, digest, filename, file_hash, hashes, verified
from symbol_demo import swap, verify

NAME = "LeanAsm-Symbols"
TEST = ROOT/"tests/symbols"


def package(a):
    host = "Windows" if os.name == "nt" else "Linux"
    suffix = ".exe" if host == "Windows" else ""
    config = (TEST/"expected.json").read_bytes().replace(b"\r\n", b"\n")
    plan = json.loads(config)
    programs = plan["tools"][host]["programs"]
    for k in ("lean-reloc"+suffix, "lean-symbol"+suffix):
        check(file_hash(a.tools/host/k) == programs[k]["sha256"], k)
    inputs = json.loads((ROOT/"windows/lean-rebuild.json").read_bytes())
    table = {}
    counts = Counter()

    def run(command, *args):
        exe = a.tools/host/(command+suffix)
        subprocess.run([exe, *args], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       check=True, timeout=180)

    def add(k, data, executable=False):
        check(k not in table, k)
        info = zipfile.ZipInfo(NAME+"/"+filename(k), (2026, 12, 31, 0, 0, 0))
        info.create_system = 3
        info.external_attr = (0o100755 if executable else 0o100644) << 16
        z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
        table[k] = digest(data)
        if k.endswith(".s"):
            counts[data.split(b" ", 1)[0]] += 1

    def emit(key, src, pin, boot=False):
        cmd = "lean-reloc" if boot else "lean-symbol"
        with TemporaryDirectory(dir=a.output.resolve().parent) as td:
            folder = Path(td)
            body, source = folder/"raw.o", folder/"out.s"
            body.write_bytes(verified(src, pin["object"]))
            run(cmd, "dump", body, source)
            text = verified(source, pin["source" if boot else "typed" if "typed" in pin else "source"])
            run(cmd, "build", source, folder/"again.o")
            check((folder/"again.o").read_bytes() == body.read_bytes(), key)
            add(key+".s", text)
            return text

    with zipfile.ZipFile(a.output, "x") as z:
        for k in ("Win7-Test.cmd", "Linux.sh", "README.txt"):
            data = (TEST/k).read_bytes().replace(b"\r\n", b"\n")
            add(k, data if k.endswith(".sh") else data.replace(b"\n", b"\r\n"), k.endswith(".sh"))
        add("LICENSE", (ROOT/"LICENSE").read_bytes())
        add("expected.json", config)
        add("Notices.zip", verified(a.notices, "51d1b4b00905b9f927358757f25aabe7d51512eb52656cc463988ffc740243aa"))
        add("Index.html", verified(a.view, "ba8f1d872b714bd0a98f08980dfcb5e205df3e8445bd1a2c0fe6e515a2bea899"))
        for k, h in sorted(inputs["licenses"].items()):
            check(k.startswith("LICENSES/"), k)
            add(k, verified(a.licenses/filename(k[9:]), h))
        objects, tools, samples, apps = [], [], [], []
        for t in SEEDS:
            folder = a.tools/t
            spec = plan["tools"][t]
            for k in SEEDS[t]:
                add(t+"/"+k, verified(folder/k, spec["programs"][k]["sha256"]), True)
            for k, pins in sorted(spec["objects"].items()):
                raw = folder/(k+".o")
                if k in ("sha256", "inflate", "symbol"):
                    emit(f"Boot/{t}/{k}", raw, pins, True)
                emit(f"Sources/{t}/{k}", raw, pins)
                objects.append(f"{t} {k} {pins['object']}\n")
            for k, item in sorted(spec["programs"].items()):
                tools.append(f"{t} {k} {item['sha256']} {' '.join(item['units'])}\n")
            demo = plan["demo"][t]
            pins = demo["files"]
            for k in ("Main", "Basic", "Original"):
                text = emit(t+"/"+k, a.demo/t/(k+".o"), pins[k])
                samples.append(f"{t}/{k} {pins[k]['object']}\n")
            other = swap(text)
            check(swap(other) == text and digest(other) == pins["Swapped"]["source"], t)
            with TemporaryDirectory(dir=a.output.resolve().parent) as td:
                source, output = Path(td)/"Swapped.s", Path(td)/"Swapped.o"
                source.write_bytes(other)
                run("lean-symbol", "build", source, output)
                changed = verified(output, pins["Swapped"]["object"])
                before = verified(a.demo/t/"Original.o", pins["Original"]["object"])
                check(verify(before, changed) == demo["edits"], t)
            add(t+"/Swapped.s", other)
            samples.append(f"{t}/Swapped {pins['Swapped']['object']}\n")
            if t == "Windows":
                check(b".coffsym 00000009 " in text and b"# lp_mathlib_Bool_xor3" in text, t)
                add("BadIndex.txt", text.replace(b".coffsym 00000009 ", b".coffsym 0000000a ", 1))
                add("BadNote.txt", text.replace(b"# lp_mathlib_Bool_xor3", b"# lp_mathlib_Bool_xor4", 1))
                add("Legacy.txt", text.replace(b".typed64 ", b".reloc64 ", 1))
                add("Truncated.txt", text[:text.index(b".coffsym ")+18]+b"\n")
            for k, item in sorted(demo["apps"].items()):
                app = k+".exe" if t == "Windows" else k
                apps.append(f"{t} {k} {app} {item['exe']} {item['mask']}\n")
        for k, pins in sorted(plan["examples"].items()):
            emit("Examples/"+k, a.samples/(k+".o"), pins)
            samples.append(f"Examples/{k} {pins['object']}\n")
        check((len(objects), len(tools), len(samples), len(apps)) == (13, 8, 24, 4), "counts")
        check(counts == {b".reloc64": 6, b".typed64": 37}, "coverage")
        for k, lines in [("Objects", objects), ("Programs", tools), ("Examples", samples),
                         ("Programs-Demo", apps)]:
            add(k+".txt", "".join(lines).encode("ascii"))
        add("Core.sha256", hashes(table))
        add("SHA256SUMS.txt", hashes(table))
    with zipfile.ZipFile(a.output) as z:
        check(len(table) == len(z.namelist()) == len({s.lower() for s in table}), "duplicates")
        for k, pin in table.items():
            check(digest(z.read(NAME+"/"+k)) == pin, k)
    print("PASS", len(table), "files", a.output.stat().st_size, file_hash(a.output))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for arg in ("output", "tools", "demo", "samples", "licenses", "notices", "view"):
        p.add_argument("--"+arg, type=Path, required=True)
    package(p.parse_args())
