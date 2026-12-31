#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a read-only Win64 checker with the released package hashes built in."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile

from audit import inspect
from build import coff, ROOT, WIN
from rebuild_sdk import digest, require

PROFILE = WIN / "verify-packages.json"
PROGRAM = "VerifyAssembly.exe"


def records(meta):
    """Fixed-size records for verify.s. Paths come only from a pinned release list."""
    require(meta.keys() == {"schema", "packages"} and meta["schema"] == 1 and
            0 < len(meta["packages"]) < 256, "invalid release catalog")
    lines = ['.section .rdata,"dr"']
    groups = {"archives": [], "manifests": []}
    seen = set()

    def row(where, title, size, h, files=0, sources=0, paired=0, listing=0, lean=0, c=0, modules=0, libraries=0):
        require(type(size) is int and 0 < size < 1 << 63 and
                re.fullmatch("[0-9a-f]{64}", h) and h not in seen, "invalid or repeated digest")
        seen.add(h)
        groups[where].extend([f".quad {size}, {title}",
                              f".long {files}, {sources}, {paired}, {listing}",
                              ".byte " + ",".join(str(x) for x in bytes.fromhex(h)),
                              f".long {lean}, {c}, {modules}, {libraries}"])

    basic = {"archive", "bytes", "label", "sha256"}
    kits = basic | {"folder", "manifest", "files", "sources", "paired", "list_bytes", "list_sha256"}
    for i, item in enumerate(meta["packages"]):
        require((item.keys() == basic or kits <= item.keys() <= kits | {"programs", "objects", "lean_files", "c_files", "module_files", "libraries"})
                and re.fullmatch(r"[-A-Za-z0-9.]+", item["archive"])
                and re.fullmatch(r"[-a-zA-Z0-9. ]{1,64}", item["label"]), "invalid archive entry")
        label = f"package{i}"
        lines.append(label + ": .asciz " + json.dumps(item["label"]))
        row("archives", label, item["bytes"], item["sha256"])
        if "manifest" in item:
            paths = {"LeanAsm": "SHA256SUMS.txt", "Lean-Rebuild": "SHA256SUMS",
                     "Elan-Rebuild": "SHA256SUMS.txt"}
            for kit in ("LeanAsm-From-C", "LeanAsm-Mathlib-C", "LeanAsm-Add8", "LeanAsm-Pairs", "LeanAsm-Signs",
                        "LeanAsm-Kernel", "LeanAsm-Theorems", "LeanAsm-Examples", "LeanAsm-Assembly-Build",
                        "LeanAsm-Cast", "LeanAsm-Ctz", "LeanAsm-MathChars", "LeanAsm-Span",
                        "LeanAsm-Functions", "LeanAsm-Function-Index", "LeanAsm-Closed", "LeanAsm-Extern", "LeanAsm-216",
                        "LeanAsm-Propext", "LeanAsm-Axioms", "LeanAsm-Edges", "LeanAsm-ELF-Build",
                        "LeanAsm-Fixed", "LeanAsm-Fixed-Build", "LeanAsm-Fixed-Linux", "LeanAsm-Xor3"):
                paths[kit] = "SHA256SUMS.txt"
            lean, c = item.get("lean_files", 0), item.get("c_files", 0)
            modules, libraries = item.get("module_files", 0), item.get("libraries", 0)
            for key in ("lean_files", "c_files", "module_files", "libraries"):
                if key in item:
                    require(type(item[key]) is int and 0 < item[key] < 2**31, "invalid source count")
            objects = item.get("objects", 0)
            require(type(objects) is int and 0 <= objects < 1 << 24 and
                    ("objects" not in item or objects > 0), "invalid object count")
            programs = item.get("programs", 0)
            require(type(programs) is int and 0 <= programs < 2**31 and
                    ("programs" not in item or programs > 0), "invalid program count")
            require(all(type(item[k]) is int for k in ("sources", "files", "list_bytes")), "invalid count")
            total = programs + objects + item["sources"] + lean + c + modules + libraries
            require(item["folder"] in paths and paths[item["folder"]] == item["manifest"] and
                    type(item["paired"]) is bool and (not item["paired"] or item["folder"] == "LeanAsm") and
                    0 <= item["sources"] <= item["files"] and
                    (item["folder"] in ("LeanAsm-Functions", "LeanAsm-Function-Index") or total > 0) and
                    0 <= total <= item["files"] and
                    68 * item["files"] <= item["list_bytes"] <= 16 << 20,
                    "invalid directory entry")
            row("manifests", label, item["list_bytes"], item["list_sha256"],
                item["files"], item["sources"], int(item["paired"]) | (programs << 1),
                (objects << 8) | (1 if item["manifest"].endswith(".txt") else 2),
                lean, c, modules, libraries)
    for name, entries in groups.items():
        lines.extend([".balign 8", name + ":", *entries, ".zero 80"])
    return "\n".join(lines) + "\n"


def confirm_native(folder, binary, tools, native):
    """Round trip both x64 objects and check the complete PE against GNU ld."""
    native.mkdir(parents=True)
    checks = []
    objects = []
    for name in ("verify", "hash"):
        original = folder/(name+".o")
        assembly = native/(name+".s")
        copy = native/(name+".o")
        before = original.read_bytes()
        subprocess.run([tools/"lean-object.exe", "--image", original, assembly], check=True)
        subprocess.run([tools/"lean-assemble.exe", "--expect", digest(before), assembly, copy], check=True)
        require(copy.read_bytes() == before, "different object " + name)
        checks.append(name+" "+digest(before)+"\n")
        objects.append(copy)
    rebuilt = native/PROGRAM
    subprocess.run([tools/"lean-link.exe", "--expect", digest(binary), "win_start", rebuilt, *objects],
                   check=True)
    require(rebuilt.read_bytes() == binary, "different native checker")
    (native/"OBJECTS.txt").write_bytes("".join(checks).encode())
    (native/"IMAGE.txt").write_bytes((digest(binary)+"\n").encode())
    print("PASS - native verifier rebuilt from two x86-64 assembly files")


def build(output, catalog, *, tools=None, native=None):
    table = records(catalog)
    require((tools is None) == (native is None), "provide --tools and --native together")
    if native is not None:
        require(not native.exists() and not native.is_symlink(), "use a new native folder")
        require(output != native and not output.is_relative_to(native), "separate outputs")
        tools = tools.resolve(strict=True)
    require(not output.exists(), "use a new file for the checker")
    output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        folder = Path(temp)
        (folder / "verify-catalog.inc").write_bytes(table.encode("ascii"))
        text = "\n".join(coff(ROOT / "mathlib4/sha256.s")) + "\n"
        (folder / "hash.s").write_bytes(text.encode("utf-8"))
        for name, source in (("hash", "hash.s"), ("verify", WIN / "verify.s")):
            subprocess.run(["as", "--64", source, "-o", name + ".o"], cwd=folder, check=True)
        subprocess.run(["ld", "-m", "i386pep", "--subsystem", "console:6.1",
                        "--major-os-version", "6", "--minor-os-version", "1",
                        "--stack", "33554432,4194304", "--dynamicbase", "--nxcompat", "--disable-high-entropy-va",
                        "--no-insert-timestamp", "-s", "-e", "win_start",
                        "verify.o", "hash.o", "-lkernel32", "-lshell32", "-o", PROGRAM],
                       cwd=folder, check=True)
        data = (folder / PROGRAM).read_bytes()
        kind, imports = inspect(data)
        require(kind == "console" and set(imports) == {"kernel32.dll", "shell32.dll"},
                "unexpected verification program")
        if native is not None:
            confirm_native(folder, data, tools, native)
        with output.open("xb") as fp:
            fp.write(data)
        require(output.read_bytes() == data, "checker copy mismatch")
        print(PROGRAM, len(data), digest(data), sum(len(v) for v in imports.values()), "imports")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True, help="new output EXE")
    p.add_argument("--tools", type=Path, help="directory with the three native assembly tools")
    p.add_argument("--native", type=Path, help="new directory for assembly sources, objects and the PE")
    args = p.parse_args()
    build(args.out.resolve(), json.loads(PROFILE.read_bytes()), tools=args.tools,
          native=args.native.resolve() if args.native else None)
