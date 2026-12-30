#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Replay one proof-only change through Lean, Clang and both assembly readers."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess

from proofs import require
from propext import DIRECT, EXTRA, ITEMS, MODE, PIN

HERE = Path(__file__).resolve().parent
ORDER = "same ext first second refl composed reuse swap wrap mixed other Pretend.shadow".split()
TARGETS = {"Windows": "x86_64-w64-windows-gnu", "Linux": "x86_64-unknown-linux-gnu"}
OBJECTS = {"Windows": "07b616d4cc35c08494de8865763daf2ef15eb8bd71a2477e1d2ae85becf57646",
           "Linux": "27740616032375cf9fc3860150643d7d622504fc1302959695b0f20ae8b6237e"}
ORIGINAL = "propext (Iff.intro (fun p => p) (fun p => p))"


def expected(key, side):
    label = "'ExtProof."+key+"' "
    if key in DIRECT or (key == "same" and side == "Plain"):
        return label+"does not depend on any axioms"
    ax = "propext" if key in EXTRA else {
        "mixed": "propext, ExtProof.aliasExt", "other": "ExtProof.aliasExt",
        "Pretend.shadow": "ExtProof.Pretend.propext"}[key]
    return label+"depends on axioms: ["+ax+"]"


def validate(root):
    source = (HERE/"ExtProof.lean").read_text("utf-8")
    require(source.count(ORIGINAL) == 1 and set(ORDER) == ITEMS, "unexpected Lean example")
    data = {}
    for side in ("With", "Plain"):
        folder = root/side
        read = lambda k: (folder/k).read_bytes()
        require(read("ExtProof.lean") == (source if side == "With" else
                source.replace(ORIGINAL, "Eq.refl a")).encode(), side)
        require(read("Axioms.txt").decode().splitlines() == [expected(k, side) for k in ORDER],
                "official axiom report")
        lines = read("Conditional.tsv").decode().splitlines()
        require(("conditional-propext" if side == "With" else "checked")+"\tExtProof.same" in lines, side)
        require(lines[-1] == ("module\t12\t3\t3\t0\t6" if side == "With" else "module\t12\t4\t3\t0\t5"),
                lines[-1])
        for platform in TARGETS:
            direct = read(platform+"/Direct.o")
            require(direct == read(platform+"/Clang.o") == read(platform+"/Again.o") and
                    sha256(direct).hexdigest() == OBJECTS[platform], platform)
            require(b"initialize_ExtProof" in direct and b"ExtProof_same" not in direct,
                    "expected initialization code and erased proof")
            require(read(platform+"/Clang.s").replace(b"\r\n", b"\n") != read(platform+"/Code.s"),
                    "the two assembly texts unexpectedly agree")
        data[side] = {f.relative_to(folder).as_posix(): sha256(f.read_bytes()).hexdigest()
                      for f in folder.rglob("*") if f.is_file()}
    require(data["With"].keys() == data["Plain"].keys(), "unpaired files")
    changed = sorted(k for k, h in data["With"].items() if data["Plain"][k] != h)
    require(set(changed) == {"ExtProof.lean", "ExtProof.olean.private", "ExtProof.olean.server",
                            "Strict.tsv", "Conditional.tsv", "Axioms.txt"}, changed)
    return dict(sha256=data, changed=changed, objects=OBJECTS)


def make(a):
    kit, tools = a.kit.resolve(strict=True), a.tools.resolve(strict=True)
    out = a.out.resolve()
    out.mkdir()
    sdk, builder = kit/"Lean-4.39", kit/"Lean-Builder"
    lean, cc = sdk/"bin/lean.exe", builder/"llvm/bin/clang.exe"
    elf = kit/"LeanELF-Windows-x64/lean-elf.exe"
    env = dict(os.environ, TEMP=str(out), TMP=str(out), HOME=str(out), LEAN_NUM_THREADS="1",
               LEAN_SYSROOT=str(sdk), LEAN_SRC_PATH="", ELAN_HOME=str(out/"Unused"),
               PATH=os.pathsep.join(map(str, [cc.parent, lean.parent, Path(os.environ["SystemRoot"])/"System32"])))

    def call(work, *cmd, rc=0):
        r = subprocess.run(cmd, env=env, cwd=work, stdin=subprocess.DEVNULL, capture_output=True, timeout=1800)
        require(r.returncode == rc and not r.stderr, (cmd[0], r.returncode, r.stderr[:512], r.stdout[:256]))
        return r.stdout

    require(call(out, lean, "--githash").strip() == PIN, "use the pinned Lean 4.39 compiler")
    require(b"23.1.7" in call(out, cc, "--version"), "use the pinned Clang")
    initial = (HERE/"ExtProof.lean").read_text("utf-8")
    for side, source in [("With", initial), ("Plain", initial.replace(ORIGINAL, "Eq.refl a"))]:
        folder = out/side
        folder.mkdir()
        env.update(LEAN_PATH=os.pathsep.join(map(str, [folder, sdk/"lib/lean"])))
        (folder/"ExtProof.lean").write_bytes(source.encode())
        (folder/"Inspect.lean").write_bytes(("import ExtProof\n" +
                "".join("#print axioms ExtProof."+k+"\n" for k in ORDER)).encode())
        call(folder, lean, "-j1", "-o", "ExtProof.olean", "-c", "ExtProof.c", "ExtProof.lean")
        (folder/"Axioms.txt").write_bytes(call(folder, lean, "-j1", "Inspect.lean"))
        for flag, name in [("--explain", "Strict.tsv"), (MODE, "Conditional.tsv")]:
            result = call(folder, tools/"lean-v5-check.exe", flag, "ExtProof.olean",
                          "--all", "--lean-path", rc=1)
            (folder/name).write_bytes(result)
        for platform, target in TARGETS.items():
            path = folder/platform
            path.mkdir()
            shutil.copyfile(folder/"ExtProof.c", path/"input.c")
            more = []
            if platform == "Linux":
                more = ["-ffreestanding", "-fPIC", "-include", "target.h"]
                shutil.copyfile(kit/"Proof-Code/target.h", path/"target.h")
            flags = [cc, "--target="+target, "-O2", "-fno-ident", "-ffunction-sections",
                     "-fdata-sections", *more, "-I", builder/"include", "-ffile-prefix-map="+str(builder)+"=LeanSDK"]
            call(path, *flags, "-c", "input.c", "-o", "Direct.o")
            call(path, *flags, "-S", "-masm=intel", "input.c", "-o", "Clang.s")
            call(path, cc, "-cc1as", "-triple", target, "-filetype", "obj", "-target-cpu", "x86-64",
                 "-target-feature", "+fast-15bytenop", "Clang.s", "-o", "Clang.o")
            if platform == "Windows":
                call(path, tools/"lean-object.exe", "Direct.o", "Code.s")
                call(path, tools/"lean-object.exe", "--listing", "Direct.o", "Listing.txt")
                call(path, tools/"lean-assemble.exe", "Code.s", "Again.o")
            else:
                call(path, elf, "--recover", "Direct.o", "Code.s")
                call(path, elf, "--listing", "Direct.o", "Listing.txt")
                call(path, elf, "Code.s", "Again.o")
    (out/"Comparison.json").write_bytes((json.dumps(validate(out), sort_keys=True, indent=2)+"\n").encode())
    print("PASS - 24 official axiom answers, identical C, 12 matching objects across two target formats")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ("kit", "tools", "out"):
        parser.add_argument("--"+opt, type=Path, required=True)
    make(parser.parse_args())
