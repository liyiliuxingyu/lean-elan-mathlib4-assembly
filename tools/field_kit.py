#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Package the dual-host self-test or the complete Linux x86-64 field build."""
from argparse import ArgumentParser
import json
from pathlib import Path
import zipfile

from field_inputs import previous
from field_package import FRAME_PAGE
from repack_package import ROOT, check, digest, file_hash, filename, hashes, verified

TEST = ROOT/"tests/fieldlink"
SEED_PLAN = "28caa87b84f7d8e72abffc33cfe516ce7044551459518c080db5e63225d5f392"
BOUND = {
    "Windows": "b64bf63048601ad13ec47341be2e565e3b55195d1d28c63e59cd5fcde53e5572",
    "Linux": "c577c1c3997705f4cf45e263a7f515d3fd0c7ec9b053c7aeae3d991bb1ab0dd5",
}
SAMPLE = {
    "Windows": "77dca2d818d1a9e83e22b762aa54866b1b3ad9c5c96b3e903e02d6c1c7d351d5",
    "Linux": "68b74a8db63b3975dfb303a5f4b7ff729cefb4cc96c6b5bf30edf6add837381c",
}


def package(a):
    old = previous(a.old, "Linux")
    name = "LeanAsm-Fields-Complete-Linux-x64" if a.full else "LeanAsm-Fields-Test"
    plan = verified(a.tools/"tools.json", SEED_PLAN)
    kits = json.loads(plan)
    folders = {"Windows": a.windows, "Linux": a.linux}
    inventory, table = {}, {}
    for target, folder in folders.items():
        rows = verified(folder/"SHA256SUMS.txt", BOUND[target]).decode("ascii").splitlines()
        inventory[target] = {filename(k): h for h, k in (s.split("  ", 1) for s in rows)}

    def source(target, key):
        return verified(folders[target]/key, inventory[target][key])

    def prior(k):
        return verified(a.old/k, old[k])

    def add(k, data, run=False):
        check(k not in table, k)
        info = zipfile.ZipInfo(name+"/"+filename(k), (2026, 12, 31, 0, 0, 0))
        info.create_system = 3
        info.external_attr = (0o100755 if run else 0o100644) << 16
        if k.endswith(".s"):
            head = b".library " if k.startswith("Library/") else b".field64 "
            check(data.startswith(head) and b"\t.hex " not in data and
                  b"\n.reloc64 " not in data, k)
        z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=5)
        table[k] = digest(data)

    def sample(t):
        prefix = "Sample/"+t+"/"
        doc = json.loads(prior(prefix+"ASSEMBLY.json"))
        check(doc["native"] == old[prefix+"NATIVE.json"], t)
        doc["format"] = "LeanAsm.field64.v1"
        for k in ("MODULES.tsv", "NATIVE.json"):
            add(prefix+k, prior(prefix+k))
        for k in doc["files"]:
            body = source(t, "Modules/"+k)
            if not k.endswith(".s"):
                check(body == prior(prefix+k), k)
            doc["files"][k] = digest(body)
            add(prefix+k, body)
        body = (json.dumps(doc, indent=2)+"\n").encode()
        check(digest(body) == SAMPLE[t], t)
        add(prefix+"ASSEMBLY.json", body)

    with zipfile.ZipFile(a.output, "x", allowZip64=True) as z:
        for k in ("Win7-Test.cmd", "Linux.sh", "README.txt"):
            body = (TEST/k).read_bytes().replace(b"\r\n", b"\n")
            add(k, body if k.endswith(".sh") else body.replace(b"\n", b"\r\n"), k.endswith(".sh"))
        add("LICENSE", (ROOT/"LICENSE").read_bytes())
        add("Frames.html", verified(a.frames, FRAME_PAGE))
        add("tools.json", plan)
        objects, programs = [], []
        for t in ("Windows", "Linux"):
            tools = kits[t]
            for app in tools["seeds"]:
                add(t+"/"+app, verified(a.tools/t/app, tools["programs"][app]["sha256"]), True)
            for k, spec in sorted(tools["objects"].items()):
                add("Sources/"+t+"/"+k+".s", verified(a.tools/t/(k+".s"), spec["source"]))
                objects.append(f"{t} {k} {spec['object']}\n")
            for k, spec in sorted(tools["programs"].items()):
                programs.append(f"{t} {k} {spec['sha256']} {' '.join(spec['units'])}\n")
            sample(t)
        check(len(objects) == 17 and len(programs) == 12, "tools")
        add("Objects.txt", "".join(objects).encode())
        add("Programs.txt", "".join(programs).encode())
        for k in sorted(inventory["Linux"]):
            if k.startswith("Startup/"):
                add(k, source("Linux", k))
        for k in ("MEMBERS.tsv", "link-fields.json", "Libraries.txt"):
            add(k, source("Windows", k))
        for line in source("Windows", "Libraries.txt").splitlines(keepends=True):
            _, _, lib = line.decode().split()
            text = source("Windows", "Link-Sources/"+lib+".s")
            add("Library/"+lib+".s", text)
            if lib == "crt2.o":
                old_note = b"REL32\t# __mingw_app_type"
                check(old_note in text and b".field64 COFF" in text, lib)
                add("Example.txt", line)
                add("Changed.txt", text.replace(old_note, b"REL32\t# __mingw_app_typE", 1))
                add("Legacy.txt", text.replace(b".field64 COFF", b".reloc64 COFF", 1))
        for k, pin in sorted(json.loads((ROOT/"windows/lean-rebuild.json").read_bytes())["licenses"].items()):
            check(k.startswith("LICENSES/"), k)
            add(k, verified(a.licenses/filename(k[9:]), pin))
        if a.full:
            keep = {"Full.cmd", "Full.sh", "Smoke.sh", "Cases.sha256", "Expected.txt",
                    "Lean-LICENSE.txt", "Lean-LICENSES.txt", "Names.txt", "Numbers.txt", "Shared.sha256"}
            for k in sorted(old):
                if k in keep or k.startswith(("Profiles/", "Example/", "Expected/")):
                    add(k, prior(k), k.endswith(".sh"))
            for line in prior("Cases.sha256").decode("ascii").splitlines():
                h, k = line.split("  ", 1)
                check(table[k] == h, k)
        add("Core.sha256", hashes({k: h for k, h in table.items() if not k.endswith(".layout")}))
        if a.full:
            for i, k in enumerate(sorted(inventory["Linux"])):
                if not k.startswith("Startup/"):
                    check(k.startswith(("Runtime/", "Modules/")), k)
                    add(k, source("Linux", k))
                if not (i+1) % 2048:
                    print("Packed", i+1, flush=True)
        add("SHA256SUMS.txt", hashes(table))
    count = sum(k.endswith(".s") for k in table)
    check(count == (12372 if a.full else 80) and len(table) == len(set(k.lower() for k in table)),
          "package inventory")
    with zipfile.ZipFile(a.output) as z:
        check(len(table) == len(z.namelist()), "zip entries")
        for k, h in table.items():
            check(digest(z.read(name+"/"+k)) == h, k)
    print("PASS", name, len(table), count, a.output.stat().st_size, file_hash(a.output))


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("--full", action="store_true", help="include the complete Linux link inputs")
    for name in ("old", "tools", "windows", "linux", "frames", "licenses", "output"):
        ap.add_argument("--"+name, type=Path, required=True)
    package(ap.parse_args())
