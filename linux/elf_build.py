#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Produce the portable ELF sources and compare with GNU as, ar and ld."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT/"linux/elf-plan.txt"
SEEDS = ("lean-object-scalar", "lean-assemble-scalar", "lean-link-elf")
BUNDLES = {"lean": ("lean4", ["lean-command.o", "auto-main.o", "core-frontend/lexer.o",
                              "core-frontend/core.o", "prop-bundle.o", "u64-bundle.o",
                              "liblean-asm-standalone.a"]),
           "lean-cache-check": ("", ["lean4/cache-check.o", "mathlib4/lean-cache-reader.o",
                                     "lean4/liblean-asm-standalone.a"])}
ALIASES = ("lean", "lake", "leanc", "leanchecker", "leanmake", "leanpkg", "elan-init")


def check(ok, why):
    if not ok:
        raise ValueError(why)


def sha(p):
    return sha256(p.read_bytes()).hexdigest()


def put(p, data, exe=False):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("xb") as f:
        f.write(data)
    if exe:
        p.chmod(0o755)


def run(cwd, *args):
    res = subprocess.run(args, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
    check(res.returncode == 0, (args[:6], res.returncode, res.stderr[:320]))
    return res.stdout


def rows():
    files = set()
    objects = set()
    result = []
    for line in PLAN.read_text(encoding="ascii").splitlines():
        if not line or line.startswith("#"):
            continue
        name, entry, *args = line.split()
        for x in [name, entry, *args]:
            check(re.fullmatch(r"[a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)*", x)
                  and ".." not in x and not x.startswith("."), x)
        check(args and name not in files, name)
        files.add(name)
        for x in args:
            if x.endswith(".o"):
                objects.add(x)
            elif x.endswith(".a"):
                check(x in files and x != name, x)
            else:
                check(x in ("--group", "--end-group", "-", "u64_", "prop_"), x)
        if entry == "-":
            check(name.startswith("lean4/") and name.endswith(".a"), name)
        else:
            check(name.startswith("bin/") and entry in ("_start", "export_entry"), name)
        result.append((name, entry, args))
    check(len(objects) == 177 and len(files) == 40, "expected 177 inputs, two archives and 38 programs")
    return sorted(objects), result


def gnu(build, dest, entry, args):
    # Independent reference: keep the three GNU ld -r / objcopy intermediates
    # in the comparison, and out of the shipped assembly and link plan.
    if entry == "-":
        run(build, "ar", "rcsD", dest, *args)
        check(dest.read_bytes() == (build/"lean4"/dest.name).read_bytes(), dest.name)
        return
    if dest.name in BUNDLES:
        root, names = BUNDLES[dest.name]
        args = [Path(root)/k for k in names]
    run(build, "ld", "-m", "elf_x86_64", "-static", "--no-undefined", "-e", entry,
        "--build-id=none", "-s", "-o", dest, *args)


def export(build, out, work):
    objects, plan = rows()
    out.mkdir(parents=True)
    reader, assembler, linker = (build/"lean4"/k for k in SEEDS)
    log, commands = [], []
    for name in objects:
        o = build/name
        src = (out/"Sources/ELF"/name).with_suffix(".s")
        src.parent.mkdir(parents=True, exist_ok=True)
        again = work/name
        again.parent.mkdir(parents=True, exist_ok=True)
        run(build, reader, "--image", o, src)
        check(src.read_bytes().startswith(b".image64 ELF\n"), name)
        run(build, assembler, src, again)
        check(o.read_bytes() == again.read_bytes(), name)
        log.append(f"{sha(o)}  {name}\n")
    print("Reassembled 177 leaf objects", flush=True)
    (work/"bin").mkdir()
    (work/"gnu").mkdir()
    for name, entry, args in plan:
        dest = work/name
        ref = work/"gnu"/dest.name
        gnu(build, ref, entry, args)
        h = sha(ref)
        if entry == "-":
            run(work, linker, "--archive-expect", h, name, *args)
        else:
            run(work, linker, "--expect", h, entry, name, *args)
        check(dest.read_bytes() == ref.read_bytes(), name)
        commands.append(" ".join([name, h, entry, *args]) + "\n")
        if dest.name in SEEDS:
            check((build/"lean4"/dest.name).read_bytes() == dest.read_bytes(), name)
            put(out/"Linux"/dest.name, dest.read_bytes(), True)
    put(out/"Expected/Objects.txt", "".join(log).encode())
    put(out/"Expected/Links.txt", "".join(commands).encode())
    put(out/"Expected/Aliases.txt", ("\n".join(ALIASES)+"\n").encode())
    put(out/"Expected/Plan.txt", PLAN.read_bytes())
    put(out/"LICENSE.txt", (ROOT/"LICENSE").read_bytes())
    for name in ("LICENSE-APACHE", "LICENSE-MIT", "LICENSE-UNICODE"):
        put(out/"LICENSES/Elan"/name, (ROOT/"elan"/name).read_bytes())
    notice = (ROOT/"mathlib4/zstd_dict.s").read_text(encoding="utf-8").splitlines()[:5]
    put(out/"LICENSES/Dictionary.txt", ("\n".join(notice)+"\n").encode())
    put(out/"Linux.sh", (ROOT/"linux/rebuild-elf.sh").read_bytes(), True)
    put(out/"Examples/BitPack.lean", (ROOT/"tests/uint64/modules/bit-pack.lean").read_bytes())
    put(out/"Examples/Identity.lean", b"theorem myId (p : Prop) (h : p) : p := h\n")
    put(out/"Examples/Invalid.lean", b"theorem myInvalid (p q : Prop) (h : p) : q := h\n")
    check(len(list((out/"Linux").iterdir())) == 3, "Linux seed count")
    checks = "".join(f"{sha(p)}  {p.relative_to(out).as_posix()}\n"
                     for p in sorted(out.rglob("*")) if p.is_file())
    put(out/"ELF.sha256", checks.encode())
    print("PASS - two indexed archives and 38 static executables match the GNU reference", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True, help="new directory on an executable filesystem")
    a = p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        export(a.build.resolve(strict=True), a.out.resolve(), Path(tmp))


if __name__ == "__main__":
    main()
