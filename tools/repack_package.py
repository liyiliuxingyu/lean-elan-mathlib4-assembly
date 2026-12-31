#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the two-host sample or the complete Linux kit, with only two seed programs per host."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TEST = ROOT / "tests/repack"
PROFILE = json.loads((TEST/"expected.json").read_bytes())
CATALOG = "8d280e2f18fd2dec888d174159709280e6e07c7dfc470fb23bf84daab3282c38"
RUNTIME = "a1798cca9cf180822adf50eed04118811d09a04d68497bf1fe395a7b185dae62"
PIE = "788930de83df552e0006c31be946bc02b09d2eeec1b9d33d8cc7cd9e303c00cf"
COPYRIGHT = "f9bc4423732350eb0b3f7ed7e91d530298476f8fec0c6c427a1c04ade22655af"
SEEDS = {"Windows": ("lean-reloc.exe", "lean-link.exe"), "Linux": ("lean-reloc", "lean-link-elf")}


def check(ok, label):
    if not ok:
        raise ValueError(str(label))


def digest(data):
    return sha256(data).hexdigest()


def file_hash(path):
    h = sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(4 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def filename(k):
    check(re.fullmatch(r"[a-zA-Z0-9_./+-]+", k) and
          all(v not in ("", ".", "..") for v in k.split("/")), k)
    return k


def hashes(files):
    return "".join(f"{files[k]}  {filename(k)}\n" for k in sorted(files)).encode("ascii")


def verified(path, pin):
    data = path.read_bytes()
    check(digest(data) == pin, path)
    return data


def numbers():
    values = [*range(256), 256, 257, 354, 65535, 2**32, 2**64-1, 2**64, 2**127+65]
    rows = []
    for k in values:
        x = k % 2**64
        c = x % 256
        alpha = (65 <= c <= 90 or 97 <= c <= 122)
        num = (48 <= c <= 57)
        even = x % 2 == 0
        carry = even and alpha
        xor = even ^ (alpha or num) ^ num
        rows.append(f"{x} {c} {alpha} {num} {carry} {xor}\n".lower())
    return (" ".join(map(str, values))+"\n").encode(), "".join(rows).encode()


def package(a):
    full = a.modules is not None
    check(all((p is not None) == full for p in (a.runtime, a.pie, a.bootstrap)), "incomplete inputs")
    name = "LeanAsm-Repack-Linux-x64" if full else "LeanAsm-Repack-Test"
    table = {}
    total = 0

    def add(k, body, run=False):
        nonlocal total
        check(k not in table and not k.endswith((".o", ".a", ".dll")), k)
        if k.endswith(".s"):
            check(body.startswith((b".reloc64 COFF\n", b".reloc64 ELF\n")), k)
        info = zipfile.ZipInfo(name+"/"+filename(k), (2026, 12, 31, 0, 0, 0))
        info.create_system = 3
        info.external_attr = (0o100755 if run else 0o100644) << 16
        z.writestr(info, body, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
        table[k] = digest(body)
        total += len(body)

    def script(k):
        data = (TEST/k).read_bytes().replace(b"\r\n", b"\n")
        if k.endswith((".cmd", ".txt")):
            data = data.replace(b"\n", b"\r\n")
        add(k, data, k.endswith(".sh"))

    def modules(prefix, src, pin, count):
        cat = verified(src/"ASSEMBLY.json", pin)
        db = json.loads(cat)
        check(db["format"] == "LeanAsm.reloc64.v1" and len(db["files"]) == count+14, pin)
        native = verified(src/"NATIVE.json", db["native"])
        add(prefix+"ASSEMBLY.json", cat)
        add(prefix+"NATIVE.json", native)
        add(prefix+"MODULES.tsv", verified(src/"MODULES.tsv", json.loads(native)["modules_sha256"]))
        for i, (k, h) in enumerate(sorted(db["files"].items())):
            add(prefix+k, verified(src/filename(k), h))
            if (i+1) % 2048 == 0:
                print("Compressed", i+1, flush=True)

    with zipfile.ZipFile(a.output, "x", allowZip64=True) as z:
        add("LICENSE", (ROOT/"LICENSE").read_bytes())
        for k in ("README.txt", "Win7-Test.cmd", "Linux.sh", "expected.json"):
            script(k)
        objects, programs, startup = [], [], []
        for target in SEEDS:
            src = a.tools/target
            tools = PROFILE["Tools"][target]
            for k in SEEDS[target]:
                add(f"{target}/{k}", verified(src/k, tools["programs"][k]["sha256"]), True)
            for k, row in sorted(tools["objects"].items()):
                add(f"Sources/{target}/{k}.s", verified(src/(k+".s"), row["source"]))
                objects.append(f"{target} {k} {row['object']}\n")
            for k, row in sorted(tools["programs"].items()):
                programs.append(f"{target} {k} {row['sha256']} {' '.join(row['units'])}\n")
            modules(f"Sample/{target}/", a.samples/target, PROFILE["samples"][target], 14)
        check(len(objects) == 17 and len(programs) == 12, "tool count")
        add("Objects.txt", "".join(objects).encode())
        add("Programs.txt", "".join(programs).encode())
        add("Startup/COPYRIGHT", verified(a.copyright, COPYRIGHT))
        for k, row in sorted(PROFILE["Startup"].items()):
            add("Startup/"+k+".s", verified(a.tools/"Startup"/(k+".s"), row["source"]))
            startup.append(f"{k} {row['object']}\n")
        add("Startup/Objects.txt", "".join(startup).encode())
        if full:
            for k in ("Full.cmd", "Full.sh", "Smoke.sh"):
                script(k)
            check(file_hash(a.pie) == PIE, "Stage 144 input")
            with zipfile.ZipFile(a.pie) as prior:
                base = "LeanAsm-PIE-Build/"
                entries = sorted(k for k in prior.namelist() if k.startswith(base+"Profiles/"))
                check(len(entries) == 15, "profiles")
                for k in entries:
                    add(k[len(base):], prior.read(k))
            starting = set(table) - {"Profiles/Targets.txt"}
            for k, h in sorted(PROFILE["Example"].items()):
                add(k, verified(a.bootstrap/filename(k), h))
            add("Shared.sha256", hashes(PROFILE["Shared"]))
            add("Names.txt", "".join(f"{k} {v}\n" for k, v in
                                     sorted(PROFILE["Programs"].items())).encode())
            args, expected = numbers()
            add("Numbers.txt", args)
            add("Expected.txt", expected)
            add("Cases.sha256", hashes({k: table[k] for k in set(table)-starting}))
        add("Core.sha256", hashes({k: h for k, h in table.items() if not k.endswith(".layout")}))
        if full:
            modules("Modules/", a.modules, CATALOG, 12120)
            runtime = {p.relative_to(a.runtime).as_posix(): file_hash(p)
                       for p in a.runtime.rglob("*") if p.is_file()}
            check(digest(hashes(runtime)) == RUNTIME, "Linux runtime inventory")
            for k, h in sorted(runtime.items()):
                add("Runtime/"+k, verified(a.runtime/k, h))
        add("SHA256SUMS.txt", hashes(table))
    count = sum(k.endswith(".s") for k in table)
    check(count == (12340 if full else 48), count)
    with zipfile.ZipFile(a.output) as z:
        check(len(z.infolist()) == len(table) == len(set(k.lower() for k in table)), "paths")
        for k, h in table.items():
            check(digest(z.read(name+"/"+k)) == h, k)
    print(a.output.name, len(table), "files", count, "assembly", total, "uncompressed",
          a.output.stat().st_size, "bytes", file_hash(a.output))


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    for field in ("output", "tools", "samples", "copyright"):
        ap.add_argument("--"+field, type=Path, required=True)
    for field in ("modules", "runtime", "pie", "bootstrap"):
        ap.add_argument("--"+field, type=Path)
    package(ap.parse_args())
