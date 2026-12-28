#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Stage a self-contained Windows directory, then test and audit its exact bytes."""
import argparse
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

from audit import audit
from build import ROOT, WIN, ALIASES
from fixtures import fixture
from object_fixture import SOURCE, sample

sys.path.insert(0, str(ROOT / "tools"))
from elan_fixture import write as write_elan_example
from pack_fixture import expected as expected_pack, write_example, write_images
from image_fixture import reference as image_source, vector_sample, write_vectors

LEAN = b"lean-asm (partial Lean 4.19.0 port, Windows x86-64)\n"
TOOLCHAIN = "assembly/lean:v4.19.0"
FIXTURE_ZIP = "cbeced6eeacec1f4fdde40dfb932ae1e8ad9d36c4a2745d894995bff55fad95f"


def run(*args, **opts):
    return subprocess.run([str(v) for v in args], check=True, timeout=120, **opts)


def table(work, tests):
    # Reserve each label plus the longest failure line (including two
    # 8-digit error codes and TIMEOUT), the two native cases and footer.
    chars = 2048 + sum(len(label.encode("ascii")) + 64 for label, *_ in tests)
    if chars > 32767:
        raise ValueError("WinCheck report too large for a single dialog")
    lines = [f".equ WC_REPORT_CHARS,{chars}", ".balign 8", "case_table:"]
    for i, (_, _, code, answer) in enumerate(tests):
        lines += [f".quad .Lcmd{i}, .Llabel{i}, .Lanswer{i}", f".long {len(answer)}, {code}"]
    lines += [".quad 0", ".Lcase_bytes:"]
    payload = bytearray()
    for i, (label, command, _, answer) in enumerate(tests):
        # The exact byte count is checked as well as the expected exit status.
        # Including binary files also covers embedded zeroes and raw stdout.
        for kind, data in (("label", label.encode()+b"\0"), ("cmd", command.encode()+b"\0"),
                           ("answer", answer)):
            lines.append(f".set .L{kind}{i}, .Lcase_bytes+{len(payload)}")
            payload.extend(data)
    # One contiguous include also keeps zero-length replies at their exact offsets.
    (work / "cases.bin").write_bytes(payload)
    lines.append('.incbin "cases.bin"')
    (work / "cases.inc").write_bytes(("\n".join(lines) + "\n").encode("ascii"))


def gui(exe, source, work, objects=(), libs=(), *, file_test=False):
    obj = work / (exe.stem + ".o")
    args = ["-I", ROOT/"tests/uint64", "--defsym", "TEST_UI_FILES=1"] if file_test else []
    run("as", "--64", "-I", WIN, "-I", ROOT / "examples", "-I", work, *args, "-o", obj, WIN / source, cwd=work)
    run("ld", "-m", "i386pep", "--subsystem", "windows:6.1", "--major-os-version", "6",
        "--minor-os-version", "1", "--no-insert-timestamp", "--dynamicbase", "--nxcompat",
        "--disable-high-entropy-va", "-s", "-e", "win_start", "-o", exe, obj,
        *objects, "-lkernel32", "-luser32", "-lshell32", *libs, cwd=work)


def desktop_files(work, res, lean, examples):
    """Drive the editor's real save and reopen paths with a noninteractive file picker."""
    sandbox = work / "editor files"
    (sandbox/"bin").mkdir(parents=True)
    (sandbox/"examples").mkdir()
    shutil.copyfile(lean, sandbox/"bin/lean.exe")
    shutil.copyfile(examples/"Mix.o", sandbox/"examples/Mix.o")
    kept = sandbox/"已有 文件.exe"
    kept.write_bytes(b"keep")
    exe = sandbox/"EditorTest.exe"
    gui(exe, "desktop.s", work, (res,), ("-lgdi32", "-lcomdlg32"), file_test=True)
    env = dict(os.environ, TEMP=str(sandbox), TMP=str(sandbox), PATH=os.environ["SystemRoot"]+r"\System32")
    run(exe, "--smoke", cwd=work, env=env)
    edited = (examples/"Mix.lean").read_bytes().replace(b"* 3", b"* 5")
    raw = {}
    for flag in ("--compile-u64", "--compile-u64-o", "--compile-u64-exe"):
        args = [lean, flag, "-"] + ([] if flag == "--compile-u64" else ["-"])
        raw[flag] = run(*args, input=edited, cwd=work, env=env, stdout=subprocess.PIPE).stdout
    for name, flag in [("编辑 汇编.s", "--compile-u64"), ("编辑 目标.o", "--compile-u64-o"),
                       ("编辑 程序.exe", "--compile-u64-exe")]:
        if (sandbox/name).read_bytes() != raw[flag]:
            raise ValueError("Desktop output differs from compiler: " + name)
    if kept.read_bytes() != b"keep" or list(sandbox.glob("LAS*.tmp")):
        raise ValueError("Desktop overwrite or cleanup failure")
    if run(sandbox/"编辑 程序.exe", "7", "2", cwd=work, env=env, stdout=subprocess.PIPE).stdout != b"32\n":
        raise ValueError("Incorrect result from edited assembly")
    print("Desktop: saved edited .s and .o, reopened .s, linked EXE returned 32, kept existing file", flush=True)


def fixture_data(archive):
    """Reuse only the proof samples in the exact stage 88 Windows release."""
    with archive.open("rb") as stream:
        data = stream.read(32 << 20)
        if sha256(data).hexdigest() != FIXTURE_ZIP or stream.read(1):
            raise ValueError("need the unchanged stage 88 LeanAsm-Windows-x64.zip")
    with zipfile.ZipFile(BytesIO(data)) as z:
        prefix = "LeanAsm-Windows-x64/examples/"
        suffixes = (".lean", ".olean", ".olean.private", ".olean.server")
        # Use only as a data source. Select output paths from our own list.
        return {name[len(prefix):]: z.read(name) for name in z.namelist()
                if name.startswith(prefix) and name.endswith(suffixes)}


def same_source(saved, key, current):
    if saved[key].replace(b"\r\n", b"\n") != current.replace(b"\r\n", b"\n"):
        raise ValueError("fixture source changed, rebuild with a copied toolchain: " + key)


def baseline(toolchain, examples, checker, saved=None):
    env = dict(os.environ, LEAN_PATH=str(examples), TEMP=str(examples), TMP=str(examples))
    if saved is None:
        env.update(LEAN_PATH=str(examples) + ";" + str(toolchain / "lib/lean"), LEAN_SYSROOT=str(toolchain))
        lean = toolchain / "bin/lean.exe"
        if run(lean, "--githash", env=env, cwd=examples, stdout=subprocess.PIPE).stdout.strip() != (
                b"6caaee842e9495688c1567e78c0e68dbb96942aa"):
            raise ValueError("--lean419 must point to the official 4.19.0 Windows distribution")
    stems = ("CacheImportLeaf", "CacheImportMiddle", "CacheImportRoot",
             "RecordTests", "RecordForward", "RelationTests", "RelationForward",
             "BranchTests", "BranchForward", "WitnessTests", "WitnessForward",
             "DecisionTests", "DecisionForward", "NullaryTests", "NullaryForward",
             "SingletonTests", "SingletonForward", "ProductTests", "ProductForward",
             "DependentTests", "DependentForward", "PeanoTests", "PeanoForward",
             "VariantTests", "VariantForward", "OperationTests", "OperationForward",
             "DualTests", "DualForward", "AlternativeTests", "AlternativeForward", "OrderTests", "OrderForward")
    for stem in stems:
        original = "c"+stem[1:] if stem.startswith("Cache") else stem
        shutil.copyfile(ROOT / ("tests/core-check/" + original + ".lean"), examples / (stem+".lean"))
        if saved is None:
            run(lean, "-j1", "-o", stem+".olean", stem+".lean", cwd=examples, env=env)
        else:
            same_source(saved, stem + ".lean", (examples / (stem + ".lean")).read_bytes())
            (examples / (stem + ".olean")).write_bytes(saved[stem + ".olean"])
    for label in ("direct", "transitive", "transitiveLevel"):
        run(checker, "CacheImportRoot.olean", "CacheImportRoot." + label,
            "CacheImportMiddle=CacheImportMiddle.olean", "CacheImportLeaf=CacheImportLeaf.olean", cwd=examples)
    run(checker, "RecordForward.olean", "throughRecord", "--lean-path", cwd=examples, env=env)
    run(checker, "RelationForward.olean", "chained", "--lean-path", cwd=examples, env=env)
    run(checker, "BranchForward.olean", "flipChoice", "--lean-path", cwd=examples, env=env)
    run(checker, "WitnessForward.olean", "acrossMap", "--lean-path", cwd=examples, env=env)
    run(checker, "DecisionForward.olean", "acrossFlag", "--lean-path", cwd=examples, env=env)
    run(checker, "NullaryForward.olean", "acrossBeta", "--lean-path", cwd=examples, env=env)
    run(checker, "SingletonForward.olean", "acrossField", "--lean-path", cwd=examples, env=env)
    run(checker, "ProductForward.olean", "acrossEta", "--lean-path", cwd=examples, env=env)
    run(checker, "DependentForward.olean", "acrossSecond", "--lean-path", cwd=examples, env=env)
    run(checker, "PeanoForward.olean", "importedStep", "--lean-path", cwd=examples, env=env)
    run(checker, "VariantForward.olean", "acrossFold", "--lean-path", cwd=examples, env=env)
    run(checker, "OperationForward.olean", "acrossWrap", "--lean-path", cwd=examples, env=env)
    run(checker, "DualForward.olean", "foreignRec", "--lean-path", cwd=examples, env=env)
    run(checker, "AlternativeForward.olean", "importedField", "--lean-path", cwd=examples, env=env)
    run(checker, "OrderForward.olean", "localInduct", "--lean-path", cwd=examples, env=env)
    print(f"Lean 4.19.0: checked {len(stems)} local proof fixtures", flush=True)


def nat_cases(directory, examples):
    target = examples/"Nat"
    (target/"Init").mkdir(parents=True)
    files = ["SmallNat.lean", "Lean-LICENSE.txt", "Lean-NOTICES.txt", "report.tsv"]
    for suffix in (".olean", ".olean.server", ".olean.private"):
        files.extend(["SmallNat"+suffix, "Init/Prelude"+suffix])
    for rel in files:
        shutil.copyfile(directory/rel, target/rel)
    if (target/"SmallNat.lean").read_bytes() != (ROOT/"tests/v5/SmallNat.lean").read_bytes():
        raise ValueError("regenerate the SmallNat sample from this checkout")
    names = "z o t bound applyCount applyCell countRec cellRec countBeta cellBeta neutral neutralPoly".split()
    report = (target/"report.tsv").read_bytes()
    want = [b"checked\tSmallNat."+n.encode() for n in names]
    want += [b"unsupported\tSmallNat.over\ttype\tliteral\t-"]
    if (not report.endswith(b"module\t13\t12\t1\t0\n") or
            sorted(report.splitlines()[:-1]) != sorted(want)):
        raise ValueError("incorrect SmallNat reference")
    prefix = "bin/lean-v5-check.exe --explain examples/Nat/SmallNat.olean "
    suffix = " Init.Prelude=examples/Nat/Init/Prelude.olean"
    cases = [("4.39 / SmallNat."+n, prefix+"SmallNat."+n+suffix, 0, b"") for n in names]
    cases.append(("4.39 / SmallNat.over (65)", prefix+"SmallNat.over"+suffix, 1,
                  b"issue\ttype\tliteral\t-\nlean-v5-check: unsupported or malformed term\n"))
    cases.append(("4.39 / SmallNat complete report", prefix+"--all"+suffix, 1, report))
    return cases


def stage(out, root, work, lean419, nightly, saved=None, nat_fixtures=None):
    root.mkdir(parents=True, exist_ok=True)
    if any(root.iterdir()):
        raise ValueError("Use an empty package directory")
    examples = root / "examples"
    examples.mkdir()
    for name in ("Mix", "Six", "JoinBytes", "Proof", "Reject", "Core"):
        shutil.copyfile(ROOT / "examples" / (name+".lean"), examples / (name+".lean"))
    shutil.copyfile(ROOT / "LICENSE", root / "LICENSE.txt")
    (examples / "Demo.o").write_bytes(sample())
    (examples / "Demo.s").write_bytes(SOURCE)
    (examples / "Image.s").write_bytes(image_source(sample(), True))
    write_vectors(examples)
    pair = write_example("windows", examples / "Library")
    write_images("windows", examples / "Images")
    write_elan_example(examples / "Elan")
    shutil.copyfile(WIN / "lean-math.s", examples / "LeanMath.s")
    shutil.copyfile(ROOT / "tests/export/leaf.s", examples / "LeanMathTest.s")
    for folder, files in (
        ("bin", "lean lean-check lean-core-check lean-u64-compile lean-cache-check lean-v5-check lean-runtime-check lean-math-check lean-object lean-assemble lean-pack selftest "
                "export-lean mathlib-pairing mathlib-olean mathlib-v5 mathlib-lgz mathlib-ltar mathlib-catalog".split()),
        ("elan", ["elan", "elan-asm-descriptor", "elan-asm-proxy", "elan-asm-run", *ALIASES]),
    ):
        (root / folder).mkdir()
        for name in files:
            path = Path(folder) / (name + ".exe")
            shutil.copyfile(out / path, root / path)

    # A portable, clearly separate default. No existing .elan directory is used.
    home = root / "elan/home"
    tool = home / "toolchains/assembly--lean---v4.19.0/bin"
    tool.mkdir(parents=True)
    (home / "settings.toml").write_bytes(
        f'default_toolchain = "{TOOLCHAIN}"\ntelemetry = false\nversion = "12"\n'.encode())
    lean = root / "bin/lean.exe"
    shutil.copyfile(lean, tool / "lean.exe")
    tiny = fixture(work, "ltar_payload_fixture", ["ltar_payload"])["ltar_payload"]
    (examples / "Tiny.ltar").write_bytes(tiny)
    run(root / "bin/mathlib-ltar.exe", "--restore", work / "extract", examples / "Tiny.ltar")
    shutil.copyfile(work / "extract/lib/Tiny.olean", examples / "Tiny.olean")
    for name in ("Mix", "Six", "JoinBytes"):
        asm = run(lean, "--compile-u64", examples / (name + ".lean"), stdout=subprocess.PIPE).stdout
        obj = examples / (name + ".o")
        (examples / (name + ".s")).write_bytes(asm)
        run(lean, "--compile-u64-o", examples / (name + ".lean"), obj)
        run(lean, "--link-u64-o", obj, examples / (name + ".exe"))
        probe = work / (name + ".exe")
        run(lean, "--compile-u64-exe", examples / (name + ".lean"), probe)
        if probe.read_bytes() != (examples / (name + ".exe")).read_bytes():
            raise ValueError("Linked program differs from direct compilation")
        if run("nm", "-u", obj, stdout=subprocess.PIPE).stdout:
            raise ValueError("Unexpected undefined reference")
    run("objcopy", "--redefine-sym", "lean_u64_eval=check_six", examples / "Six.o", work / "six-test.o")
    cases = [
        ("Lean command", "bin/lean.exe --version", 0, LEAN),
        ("Proof / accept", "bin/lean.exe examples/Proof.lean", 0, b""),
        ("Proof / reject wrong type", "bin/lean.exe examples/Reject.lean", 1,
         b"lean-check:1:41: proof type mismatch\n"),
        ("Dependent types", "bin/lean-core-check.exe examples/Core.lean", 0, b""),
        ("Closure calls and thunk evaluation", "bin/lean-runtime-check.exe", 0, b""),
        ("UTF-8 strings and shared edits", "bin/lean-runtime-check.exe strings", 0, b""),
        ("Lean SDK + Mathlib / 12 functions", "bin/lean-math-check.exe", 0,
         b"PASS: 12 functions, 133136 results (Lean SDK + Mathlib)\n"),
        ("COFF / symbols and machine instructions", "bin/lean-object.exe examples/Demo.o -", 0, SOURCE),
        ("COFF / reject wrong format", "bin/lean-object.exe examples/Proof.lean -", 1,
         b"Cannot recover this object. Expected a supported Lean AMD64 COFF module.\r\n"),
        ("Assembler / identical object", "bin/lean-assemble.exe --check examples/Demo.s examples/Demo.o", 0,
         b"MATCH: identical except for any COFF timestamp.\r\n"),
        ("Assembler / different object", "bin/lean-assemble.exe --check examples/Demo.s examples/Mix.o", 1,
         b"MISMATCH: assembled COFF differs from the reference.\r\n"),
        ("Assembler / reject noncanonical text", "bin/lean-assemble.exe --check examples/Mix.s examples/Mix.o", 1,
         b"Unsupported lean-object source or unresolved fixup near line 1\r\n"),
        ("Image / dump", "bin/lean-object.exe --image examples/Demo.o -", 0, image_source(sample(), True)),
        ("Image / exact", "bin/lean-assemble.exe --check examples/Image.s examples/Demo.o", 0,
         b"MATCH: identical object image.\r\n"),
        ("Vectors / COFF text", "bin/lean-object.exe --image examples/Vector.obj -", 0,
         vector_sample()[1]),
        ("Vectors / COFF bytes", "bin/lean-assemble.exe --check examples/Vector.s examples/Vector.obj", 0,
         b"MATCH: identical object image.\r\n"),
        ("Library / index and assemble two modules", "bin/lean-pack.exe --check examples/Library", 0,
         expected_pack(pair)),
        ("Library / reject missing manifest", "bin/lean-pack.exe --check examples", 1,
         b"Cannot read the complete input file.\nNATIVE.json\n"),
        ("Elan / rebuild libraries", "bin/lean-pack.exe --check-elan examples/Elan", 0,
         b"MATCH: Elan plan, sources, COFF objects, library indexes and link.rsp verified.\n"),
        ("Elan / missing plan", "bin/lean-pack.exe --check-elan examples", 1,
         b"Cannot read the complete input file.\nELAN.tsv\n"),
        ("UInt64 / stream EXE", "bin/lean.exe --compile-u64-exe examples/Mix.lean -", 0,
         (examples/"Mix.exe").read_bytes()),
        ("UInt64 / stream linked EXE", "bin/lean.exe --link-u64-o examples/Six.o -", 0,
         (examples/"Six.exe").read_bytes()),
        ("UInt64 / assemble Mix", "bin/lean.exe --assemble-u64 examples/Mix.s -", 0,
         (examples/"Mix.o").read_bytes()),
        ("UInt64 / assemble Six", "bin/lean.exe --assemble-u64 examples/Six.s -", 0,
         (examples/"Six.o").read_bytes()),
        ("UInt64 / reject Demo.s", "bin/lean.exe --assemble-u64 examples/Demo.s -", 1,
         b"lean: expected canonical native UInt64 assembly\n"),
        ("UInt64 / hex octal binary", "bin/lean.exe --compile-u64-o examples/JoinBytes.lean -", 0,
         (examples/"JoinBytes.o").read_bytes()),
        ("UInt64 / join bytes", "examples/JoinBytes.exe 18 52", 0, b"4660\n"),
        ("UInt64 / mask both bytes", "examples/JoinBytes.exe 4660 43981", 0, b"13517\n"),
        ("UInt64 / run linked EXE", "examples/Mix.exe 7 2", 0, b"22\n"),
        ("UInt64 / wraparound", "examples/Mix.exe 2 3", 0, b"18446744073709551615\n"),
        ("UInt64 / six inputs", "examples/Six.exe 2 3 5 7 11 13", 0, b"184\n"),
        ("UInt64 / overflow", "examples/Mix.exe 18446744073709551616 0", 2,
         b"expected 2 decimal UInt64 arguments\n"),
        ("UInt64 / wrong arity", "examples/Six.exe 1 2 3 4 5", 2,
         b"expected 6 decimal UInt64 arguments\n"),
        ("UInt64 / GNU assembly", "bin/lean.exe --compile-u64 examples/Mix.lean", 0, (examples/"Mix.s").read_bytes()),
        ("UInt64 / native COFF", "bin/lean.exe --compile-u64-o examples/Mix.lean -", 0, (examples/"Mix.o").read_bytes()),
        ("UInt64 / disassemble object", "bin/lean.exe --disassemble-u64-o examples/Mix.o", 0,
         (examples/"Mix.s").read_bytes()),
        ("Six arguments / disassemble object", "bin/lean.exe --disassemble-u64-o examples/Six.o", 0,
         (examples/"Six.s").read_bytes()),
        ("Six arguments / assembly", "bin/lean-u64-compile.exe examples/Six.lean", 0, (examples/"Six.s").read_bytes()),
        ("Nat.succ_injective", "bin/selftest.exe", 0, b""),
        ("Nat.fib 100", "bin/mathlib-pairing.exe fib 100", 0, b"354224848179261915075\n"),
        ("Archive / binary read", "bin/mathlib-ltar.exe --cat examples/Tiny.ltar tiny.bin", 0, b"\0\n\xff\\\0"),
        ("Archive / theorem", "bin/mathlib-ltar.exe --lookup examples/Tiny.ltar cacheStageSix", 0, b"theorem\tcacheStageSix\n"),
        ("Object / proof term", "bin/mathlib-olean.exe --term examples/Tiny.olean cacheStageSix", 0,
         b"type\t304\nproof\t440\nexpr\t304\tconst\tTrue\t0\nexpr\t440\tconst\tTrue.intro\t0\n"),
        ("Elan / descriptor", "elan/elan-asm-descriptor.exe parse leanprover/lean4:v4.19.0", 0,
         b"remote leanprover/lean4 v4.19.0\n"),
        ("Elan / local proxy", "elan/lean.exe +" + TOOLCHAIN + " --version", 0, LEAN),
    ]
    if lean419 or saved is not None:
        baseline(lean419.resolve() if lean419 else None, examples, root / "bin/lean-cache-check.exe", saved)
        root_check = "bin/lean-cache-check.exe examples/CacheImportRoot.olean CacheImportRoot.transitive "
        middle = "CacheImportMiddle=examples/CacheImportMiddle.olean"
        leaf = "CacheImportLeaf=examples/CacheImportLeaf.olean"
        rel = "bin/lean-cache-check.exe examples/RelationTests.olean RelationTests."
        branch = "bin/lean-cache-check.exe examples/BranchTests.olean BranchTests."
        witness = "bin/lean-cache-check.exe examples/WitnessTests.olean WitnessTests."
        decision = "bin/lean-cache-check.exe examples/DecisionTests.olean DecisionTests."
        zero = "bin/lean-cache-check.exe examples/NullaryTests.olean NullaryTests."
        unique = "bin/lean-cache-check.exe examples/SingletonTests.olean SingletonTests."
        product = "bin/lean-cache-check.exe examples/ProductTests.olean ProductTests."
        dep = "bin/lean-cache-check.exe examples/DependentTests.olean DependentTests."
        peano = "bin/lean-cache-check.exe examples/PeanoTests.olean PeanoTests."
        variant = "bin/lean-cache-check.exe examples/VariantTests.olean VariantTests."
        operation = "bin/lean-cache-check.exe examples/OperationTests.olean OperationTests."
        dual = "bin/lean-cache-check.exe examples/DualTests.olean DualTests."
        alt = "bin/lean-cache-check.exe examples/AlternativeTests.olean AlternativeTests."
        order = "bin/lean-cache-check.exe examples/OrderTests.olean OrderTests."
        cases += [
            ("4.19 / transitive proof", root_check + middle + " " + leaf, 0, b""),
            ("4.19 / reject missing dependency", root_check + middle, 1,
             b"lean-cache-check: unsupported or malformed term\n"),
            ("4.19 / import graph", root_check.rstrip()+"Level --lean-path", 0, b""),
            ("4.19 / projection", "bin/lean-cache-check.exe examples/RecordTests.olean RecordTests.swap", 0, b""),
            ("4.19 / definition", "bin/lean-cache-check.exe examples/RecordTests.olean RecordTests.useIdent", 0, b""),
            ("4.19 / imported structure", "bin/lean-cache-check.exe examples/RecordForward.olean throughRecord --lean-path", 0, b""),
            ("4.19 / reject axiom", "bin/lean-cache-check.exe examples/RecordTests.olean RecordTests.viaAxiom", 1,
             b"lean-cache-check: unsupported or malformed term\n"),
            ("4.19 / implication field", rel+"combine", 0, b""),
            ("4.19 / symmetry", rel+"symm", 0, b""),
            ("4.19 / substitution", rel+"reduce", 0, b""),
            ("4.19 / empty elimination", rel+"impossible", 0, b""),
            ("4.19 / singleton reduction", rel+"unitBeta", 0, b""),
            ("4.19 / heterogeneous equality", rel+"acrossBeta", 0, b""),
            ("4.19 / imported transitivity",
             "bin/lean-cache-check.exe examples/RelationForward.olean chained --lean-path", 0, b""),
            ("4.19 / reject unchecked relation", rel+"viaAxiom", 1,
             b"lean-cache-check: unsupported or malformed term\n"),
            ("4.19 / dependent alternatives", branch+"dependent", 0, b""),
            ("4.19 / first reduction", branch+"lowBeta", 0, b""),
            ("4.19 / nested reduction", branch+"nested", 0, b""),
            ("4.19 / imported second reduction",
             "bin/lean-cache-check.exe examples/BranchForward.olean useHigh --lean-path", 0, b""),
            ("4.19 / reject wrong constructor", branch+"wrongShape", 1,
             b"lean-cache-check: unsupported or malformed term\n"),
            ("4.19 / map a witness", witness+"map", 0, b""),
            ("4.19 / dependent witness", witness+"dep", 0, b""),
            ("4.19 / dependent fields", witness+"twoBeta", 0, b""),
            ("4.19 / import witness",
             "bin/lean-cache-check.exe examples/WitnessForward.olean acrossWitness --lean-path", 0, b""),
            ("4.19 / reject third field", witness+"extra", 1,
             b"lean-cache-check: unsupported or malformed term\n"),
            ("4.19 / negative choice", decision+"noBeta", 0, b""),
            ("4.19 / positive choice", decision+"yesBeta", 0, b""),
            ("4.19 / dependent projection", decision+"second", 0, b""),
            ("4.19 / nested choice", decision+"nested", 0, b""),
            ("4.19 / import decision",
             "bin/lean-cache-check.exe examples/DecisionForward.olean acrossChoice --lean-path", 0, b""),
            ("4.19 / empty family", zero+"eliminate", 0, b""),
            ("4.19 / two universe levels", zero+"twoLevels", 0, b""),
            ("4.19 / singleton data", zero+"concrete", 0, b""),
            ("4.19 / nested elimination", zero+"nested", 0, b""),
            ("4.19 / equality of applications", rel+"compound", 0, b""),
            ("4.19 / proof endpoints", rel+"proofEnds", 0, b""),
            ("4.19 / heterogeneous conversion", rel+"acrossCompound", 0, b""),
            ("4.19 / singleton eta", zero+"unitEta", 0, b""),
            ("4.19 / two neutral terms", zero+"bothVars", 0, b""),
            ("4.19 / pointwise eta", zero+"etaArrow", 0, b""),
            ("4.19 / eta under levels", zero+"levelsEta", 0, b""),
            ("4.19 / imported eta",
             "bin/lean-cache-check.exe examples/NullaryForward.olean acrossEta --lean-path", 0, b""),
            ("4.19 / import singleton",
             "bin/lean-cache-check.exe examples/NullaryForward.olean acrossUnique --lean-path", 0, b""),
            ("4.19 / proof projection", unique+"Unique.all", 0, b""),
            ("4.19 / distinct levels", unique+"levels", 0, b""),
            ("4.19 / custom relation", unique+"second", 0, b""),
            ("4.19 / proof record reduction", unique+"beta", 0, b""),
            ("4.19 / imported field",
             "bin/lean-cache-check.exe examples/SingletonForward.olean acrossField --lean-path", 0, b""),
            ("4.19 / product levels", product+"levels", 0, b""),
            ("4.19 / product eta", product+"equalLevels", 0, b""),
            ("4.19 / neutral projection", product+"neutralSecond", 0, b""),
            ("4.19 / nested lift", product+"nested", 0, b""),
            ("4.19 / lift recursor", product+"recRaise", 0, b""),
            ("4.19 / imported product",
             "bin/lean-cache-check.exe examples/ProductForward.olean acrossEta --lean-path", 0, b""),
            ("4.19 / dependent pair", dep+"second", 0, b""),
            ("4.19 / dependent levels", dep+"levels", 0, b""),
            ("4.19 / dependent reduction", dep+"neutral", 0, b""),
            ("4.19 / subtype proof", dep+"property", 0, b""),
            ("4.19 / subtype eta", dep+"filteredEta", 0, b""),
            ("4.19 / imported pair",
             "bin/lean-cache-check.exe examples/DependentForward.olean acrossSecond --lean-path", 0, b""),
            ("4.19 / none branch", variant+"absent", 0, b""),
            ("4.19 / some branch", variant+"present", 0, b""),
            ("4.19 / list induction", variant+"seqInd", 0, b""),
            ("4.19 / recursive fold", variant+"mapped", 0, b""),
            ("4.19 / neutral tail", variant+"neutral", 0, b""),
            ("4.19 / sum branch", variant+"right", 0, b""),
            ("4.19 / proof sum", variant+"general", 0, b""),
            ("4.19 / imported fold",
             "bin/lean-cache-check.exe examples/VariantForward.olean acrossFold --lean-path", 0, b""),
            ("4.19 / reject reversed fields", variant+"reversed", 1,
             b"lean-cache-check: unsupported or malformed term\n"),
            ("4.19 / default at Prop", operation+"defaultAt", 0, b""),
            ("4.19 / binary operation", operation+"betaBinary", 0, b""),
            ("4.19 / relation eta", operation+"etaRel", 0, b""),
            ("4.19 / computed relation", operation+"computed", 0, b""),
            ("4.19 / predicate recursor", operation+"recPred", 0, b""),
            ("4.19 / boolean comparison", operation+"compareBeta", 0, b""),
            ("4.19 / natural measure", operation+"measureBeta", 0, b""),
            ("4.19 / neutral wrapper", operation+"wrapNeutral", 0, b""),
            ("4.19 / wrapper levels", operation+"wrapLevels", 0, b""),
            ("4.19 / imported wrapper",
             "bin/lean-cache-check.exe examples/OperationForward.olean acrossWrap --lean-path", 0, b""),
            ("4.19 / reject higher function", operation+"higher", 1,
             b"lean-cache-check: unsupported or malformed term\n"),
            ("4.19 / reject extra operation", operation+"extra", 1,
             b"lean-cache-check: unsupported or malformed term\n"),
            ("4.19 / membership projection", dual+"useMember", 0, b""),
            ("4.19 / scalar action", dual+"actBeta", 0, b""),
            ("4.19 / power", dual+"powBeta", 0, b""),
            ("4.19 / map eta", dual+"mapEta", 0, b""),
            ("4.19 / two maps", dual+"distinctMaps", 0, b""),
            ("4.19 / open parameter", dual+"underBinder", 0, b""),
            ("4.19 / cast of propositions", dual+"propCast", 0, b""),
            ("4.19 / output type", dual+"propOut", 0, b""),
            ("4.19 / neutral membership", dual+"neutral", 0, b""),
            ("4.19 / imported membership",
             "bin/lean-cache-check.exe examples/DualForward.olean foreignRec --lean-path", 0, b""),
            ("4.19 / reject reversed map", dual+"reverse", 1,
             b"lean-cache-check: unsupported or malformed term\n"),
            ("4.19 / reject extra field", dual+"extra", 1,
             b"lean-cache-check: unsupported or malformed term\n"),
            ("4.19 / third alternative", branch+"third", 0, b""),
            ("4.19 / enum left", alt+"west", 0, b""),
            ("4.19 / enum middle", alt+"center", 0, b""),
            ("4.19 / enum right", alt+"east", 0, b""),
            ("4.19 / left payload", alt+"pos", 0, b""),
            ("4.19 / right payload", alt+"neg", 0, b""),
            ("4.19 / neutral payload", alt+"neutralSigned", 0, b""),
            ("4.19 / nested alternatives", alt+"useBoth", 0, b""),
            ("4.19 / ordering field", alt+"cmpBeta", 0, b""),
            ("4.19 / imported payload",
             "bin/lean-cache-check.exe examples/AlternativeForward.olean importedField --lean-path", 0, b""),
            ("4.19 / reject different fields", alt+"rejectMixed", 1,
             b"lean-cache-check: unsupported or malformed term\n"),
            ("4.19 / reject four constructors", alt+"rejectFour", 1,
             b"lean-cache-check: unsupported or malformed term\n"),
            ("4.19 / order base", order+"start", 0, b""),
            ("4.19 / order step", order+"next", 0, b""),
            ("4.19 / dependent order", order+"dependent", 0, b""),
            ("4.19 / transitive order", order+"trans", 0, b""),
            ("4.19 / lift order", order+"lift", 0, b""),
            ("4.19 / order induction", order+"fromZero", 0, b""),
            ("4.19 / parallel order", order+"parallel", 0, b""),
            ("4.19 / indexed copy", order+"viaCopy", 0, b""),
            ("4.19 / reverse induction", order+"backward", 0, b""),
            ("4.19 / imported order",
             "bin/lean-cache-check.exe examples/OrderForward.olean localInduct --lean-path", 0, b""),
            ("4.19 / reject changed index", order+"skip", 1,
             b"lean-cache-check: unsupported or malformed term\n"),
            ("4.19 / reject successor alias", order+"aliasCtor", 1,
             b"lean-cache-check: unsupported or malformed term\n"),
            ("4.19 / induction", peano+"induction", 0, b""),
            ("4.19 / recursive base", peano+"base", 0, b""),
            ("4.19 / recursive step", peano+"step", 0, b""),
            ("4.19 / two successors", peano+"twice", 0, b""),
            ("4.19 / dependent recursion", peano+"dependentStep", 0, b""),
            ("4.19 / nested recursion", peano+"nested", 0, b""),
            ("4.19 / imported induction",
             "bin/lean-cache-check.exe examples/PeanoForward.olean importedStep --lean-path", 0, b""),
            ("4.19 / reject binary tree", peano+"binary", 1,
             b"lean-cache-check: unsupported or malformed term\n"),
            ("4.19 / reject unrelated field", dep+"wrong", 1,
             b"lean-cache-check: unsupported or malformed term\n"),
            ("4.19 / reject swapped fields", product+"wrong", 1,
             b"lean-cache-check: unsupported or malformed term\n"),
            ("4.19 / reject wrong universe", product+"high", 1,
             b"lean-cache-check: unsupported or malformed term\n"),
            ("4.19 / reject reversed relation", unique+"wrongOrder", 1,
             b"lean-cache-check: unsupported or malformed term\n"),
            ("4.19 / reject axiom relation", unique+"axiomField", 1,
             b"lean-cache-check: unsupported or malformed term\n"),
            ("4.19 / reject recursive constructor", zero+"unsupportedRec", 1,
             b"lean-cache-check: unsupported or malformed term\n"),
            ("4.19 / reject untrusted field", decision+"axiomField", 1,
             b"lean-cache-check: unsupported or malformed term\n"),
        ]
    if nightly or saved is not None:
        if saved is None:
            tc = nightly.resolve()
            env = dict(os.environ, LEAN_PATH=str(tc / "lib/lean"), LEAN_SYSROOT=str(tc),
                       TEMP=str(work), TMP=str(work), HOME=str(work), ELAN_HOME=str(work/"home"))
            fixture_lean = tc / "bin/lean.exe"
            if run(fixture_lean, "--githash", env=env, cwd=work, stdout=subprocess.PIPE).stdout.strip() != (
                    b"d633083e56e123dccdbeb6ca4e392fa47ad54e5a"):
                raise ValueError("--nightly must point to the copied 2026-12-19 Windows development build")
            shutil.copyfile(examples / "Mix.lean", work / "Mix.lean")
            run(fixture_lean, "-j1", "-o", "Mix.olean", "Mix.lean", cwd=work, env=env)
            shutil.copyfile(work / "Mix.olean", examples / "Mix-v5.olean")
            shutil.copyfile(ROOT / "tests/v5/PartExample.lean", work / "PartExample.lean")
            run(fixture_lean, "-j1", "-o", "PartExample.olean", "PartExample.lean", cwd=work, env=env)
            for ext in ("lean", "olean", "olean.server", "olean.private"):
                src = work / ("PartExample." + ext)
                shutil.copyfile(src, examples / src.name)
        else:
            same_source(saved, "Mix.lean", (examples / "Mix.lean").read_bytes())
            same_source(saved, "PartExample.lean", (ROOT / "tests/v5/PartExample.lean").read_bytes())
            for name in ("Mix-v5.olean", "PartExample.lean", "PartExample.olean",
                         "PartExample.olean.server", "PartExample.olean.private"):
                (examples / name).write_bytes(saved[name])
        split = "examples/PartExample.olean AssemblyV5.flipEquality"
        sys.path.insert(0, str(ROOT/"tests/v5"))
        from proof_fixtures import PACKAGE, PARTS, prepare, source
        proofs = work/"proofs-v5"
        stems = (*PACKAGE, "CacheImportLeaf", "CacheImportMiddle", "CacheImportRoot",
                 "BranchTests", "BranchForward", "WitnessTests", "WitnessForward",
                 "DecisionTests", "DecisionForward", "NullaryTests", "NullaryForward",
                 "SingletonTests", "SingletonForward", "ProductTests", "ProductForward",
                 "DependentTests", "DependentForward", "PeanoTests", "PeanoForward",
                 "VariantTests", "VariantForward", "OperationTests", "OperationForward",
                 "DualTests", "DualForward", "AlternativeTests", "AlternativeForward", "OrderTests", "OrderForward")
        if saved is None:
            prepare(tc, proofs, stems)
        (examples/"v5").mkdir()
        for stem in stems:
            if saved is not None:
                same_source(saved, "v5/" + stem + ".lean", source(stem))
            for suffix in PARTS:
                target = examples / "v5" / (stem + suffix)
                if saved is None:
                    shutil.copyfile(proofs / target.name, target)
                else:
                    target.write_bytes(saved["v5/" + target.name])
        # Fixed expected names and order, independent of the checker under test.
        imports = examples/"v5"
        direct = (b"checked\tCacheImportRoot.transitiveLevel\nchecked\tCacheImportRoot.transitive\n"
                  b"checked\tCacheImportRoot.direct\nmodule\t3\t3\t0\t0\n")
        (imports/"modules.nul").write_bytes(b"CacheImportRoot\0RelationForward\0")
        (imports/"library.tsv").write_bytes(
            b"unit\t0\tCacheImportRoot.olean\n"+direct+
            b"unit\t1\tRelationForward.olean\nchecked\tforwardTransport\nchecked\tbackward\n"
            b"checked\tchained\nchecked\treverse\nmodule\t4\t4\t0\t0\n")
        (imports/"closure.tsv").write_bytes(
            b"unit\t0\t-\n"+direct+
            b"unit\t1\tCacheImportMiddle.olean\nchecked\tCacheImportMiddle.throughMiddle\n"
            b"checked\tCacheImportMiddle.throughLevel\nmodule\t2\t2\t0\t0\n"
            b"unit\t2\tCacheImportLeaf.olean\nchecked\tCacheImportLeaf.abstractLevel\n"
            b"checked\tCacheImportLeaf.keep\nmodule\t2\t2\t0\t0\n")
        command = "bin/lean-v5-check.exe examples/v5/"
        rel = command+"RelationTests.olean RelationTests."
        branch = command+"BranchTests.olean BranchTests."
        witness = command+"WitnessTests.olean WitnessTests."
        decision = command+"DecisionTests.olean DecisionTests."
        zero = command+"NullaryTests.olean NullaryTests."
        unique = command+"SingletonTests.olean SingletonTests."
        product = command+"ProductTests.olean ProductTests."
        dep = command+"DependentTests.olean DependentTests."
        peano = command+"PeanoTests.olean PeanoTests."
        variant = command+"VariantTests.olean VariantTests."
        operation = command+"OperationTests.olean OperationTests."
        dual = command+"DualTests.olean DualTests."
        alt = command+"AlternativeTests.olean AlternativeTests."
        order = command+"OrderTests.olean OrderTests."
        why = "bin/lean-v5-check.exe --explain examples/v5/"
        cases += [
            ("4.39 / unresolved theorem", why+"CacheImportRoot.olean --all", 1,
             b"unsupported\tCacheImportRoot.transitiveLevel\tproof\tunresolved\tCacheImportMiddle.throughLevel\n"
             b"unsupported\tCacheImportRoot.transitive\tproof\tunresolved\tCacheImportLeaf.keep\n"
             b"unsupported\tCacheImportRoot.direct\tproof\tunresolved\tCacheImportMiddle.throughMiddle\n"
             b"module\t3\t0\t3\t0\n"),
            ("4.39 / resolved theorem", why+"CacheImportRoot.olean --all "
             "CacheImportMiddle=examples/v5/CacheImportMiddle.olean "
             "CacheImportLeaf=examples/v5/CacheImportLeaf.olean", 0, direct),
            ("4.39 / named axiom", why+"RelationTests.olean RelationTests.viaAxiom", 1,
             b"issue\tproof\taxiom\tRelationTests.unverified\n"
             b"lean-v5-check: unsupported or malformed term\n"),
            ("4.39 / stored declaration", "bin/mathlib-olean.exe --v5-info examples/Mix-v5.olean mix", 0,
             b"stored-definition\tmix\n"),
            ("4.39 / imports", "bin/mathlib-olean.exe --v5-imports examples/Mix-v5.olean", 0,
             b"import\tInit.olean\nimport\tInit.olean\n"),
            ("4.19 / reject v5 as proof", "bin/lean-cache-check.exe examples/Mix-v5.olean mix", 2,
             b"lean-cache-check: bad input or incompatible Lean version\n"),
            ("4.39 / public placeholder", "bin/mathlib-v5.exe --public " + split, 0,
             b"stored-axiom\tAssemblyV5.flipEquality\n"),
            ("4.39 / full theorem", "bin/mathlib-v5.exe " + split, 0,
             b"stored-theorem\tAssemblyV5.flipEquality\n"),
            ("4.39 / expression graphs", "bin/mathlib-v5.exe --expr " + split, 0,
             b"stored-theorem\tAssemblyV5.flipEquality\t16\t0\t18\t0\n"),
            ("4.39 / private declaration",
             "bin/mathlib-v5.exe examples/PartExample.olean _private.PartExample.#0.AssemblyV5.keptOnlyHere", 0,
             b"stored-theorem\t_private.PartExample.#0.AssemblyV5.keptOnlyHere\n"),
            ("4.39 / proof from private part", command+"ChoiceProof.olean ChoiceProof.usesPrivate", 0, b""),
            ("4.39 / nested imax", command+"ChoiceProof.olean ChoiceProof.nested", 0, b""),
            ("4.39 / imax over max", command+"ChoiceProof.olean ChoiceProof.branch", 0, b""),
            ("4.39 / reject axiom", command+"ChoiceProof.olean ChoiceProof.usesAssumption", 1,
             b"lean-v5-check: unsupported or malformed term\n"),
            ("4.39 / dependent transport", command+"RelationTests.olean RelationTests.transport", 0, b""),
            ("4.39 / empty elimination", command+"RelationTests.olean RelationTests.impossible", 0, b""),
            ("4.39 / singleton reduction", command+"RelationTests.olean RelationTests.unitBeta", 0, b""),
            ("4.39 / heterogeneous equality", command+"RelationTests.olean RelationTests.acrossSame", 0, b""),
            ("4.39 / cross-module proof", command+"RelationForward.olean chained "
             "RelationTests=examples/v5/RelationTests.olean", 0, b""),
            ("4.39 / four checked roots", command+"RelationForward.olean --all "
             "RelationTests=examples/v5/RelationTests.olean", 0,
             b"checked\tforwardTransport\nchecked\tbackward\nchecked\tchained\nchecked\treverse\nmodule\t4\t4\t0\t0\n"),
            ("4.39 / refuse v2", "bin/lean-v5-check.exe examples/Tiny.olean x", 2,
             b"lean-v5-check: bad input, incomplete module or incompatible Lean version\n"),
            ("4.39 / dependent alternatives", branch+"dependent", 0, b""),
            ("4.39 / second reduction", branch+"highBeta", 0, b""),
            ("4.39 / nested reduction", branch+"nested", 0, b""),
            ("4.39 / imported alternatives", command+"BranchForward.olean flipChoice "
             "BranchTests=examples/v5/BranchTests.olean", 0, b""),
            ("4.39 / reject wrong constructor", branch+"wrongShape", 1,
             b"lean-v5-check: unsupported or malformed term\n"),
            ("4.39 / dependent witness", witness+"preserve", 0, b""),
            ("4.39 / dependent fields", witness+"dep", 0, b""),
            ("4.39 / nested witness", witness+"lift", 0, b""),
            ("4.39 / import witness", command+"WitnessForward.olean acrossMap "
             "WitnessTests=examples/v5/WitnessTests.olean", 0, b""),
            ("4.39 / reject third field", witness+"extra", 1,
             b"lean-v5-check: unsupported or malformed term\n"),
            ("4.39 / decision cases", decision+"cases", 0, b""),
            ("4.39 / reflected proof", decision+"second", 0, b""),
            ("4.39 / decision reduction", decision+"computed", 0, b""),
            ("4.39 / nested choice", decision+"nested", 0, b""),
            ("4.39 / import decision", command+"DecisionForward.olean acrossRecord "
             "DecisionTests=examples/v5/DecisionTests.olean", 0, b""),
            ("4.39 / empty type", zero+"monoVoid", 0, b""),
            ("4.39 / singleton at Prop", zero+"atProp", 0, b""),
            ("4.39 / dependent data", zero+"twoLevels", 0, b""),
            ("4.39 / neutral major", zero+"stuck", 0, b""),
            ("4.39 / equality of applications", rel+"compound", 0, b""),
            ("4.39 / proof endpoints", rel+"proofEnds", 0, b""),
            ("4.39 / heterogeneous conversion", rel+"acrossCompound", 0, b""),
            ("4.39 / singleton eta", zero+"unitEta", 0, b""),
            ("4.39 / two neutral terms", zero+"bothVars", 0, b""),
            ("4.39 / pointwise eta", zero+"etaArrow", 0, b""),
            ("4.39 / eta under levels", zero+"levelsEta", 0, b""),
            ("4.39 / imported eta",
             command+"NullaryForward.olean acrossEta "
             "NullaryTests=examples/v5/NullaryTests.olean", 0, b""),
            ("4.39 / import singleton", command+"NullaryForward.olean acrossBeta "
             "NullaryTests=examples/v5/NullaryTests.olean", 0, b""),
            ("4.39 / proof projection", unique+"Unique.all", 0, b""),
            ("4.39 / distinct levels", unique+"levels", 0, b""),
            ("4.39 / custom relation", unique+"second", 0, b""),
            ("4.39 / proof record reduction", unique+"beta", 0, b""),
            ("4.39 / imported field",
             command+"SingletonForward.olean acrossRec SingletonTests=examples/v5/SingletonTests.olean", 0, b""),
            ("4.39 / product levels", product+"levels", 0, b""),
            ("4.39 / product eta", product+"equalLevels", 0, b""),
            ("4.39 / neutral projection", product+"neutralSecond", 0, b""),
            ("4.39 / nested lift", product+"nested", 0, b""),
            ("4.39 / lift recursor", product+"recRaise", 0, b""),
            ("4.39 / imported product",
             command+"ProductForward.olean acrossEta ProductTests=examples/v5/ProductTests.olean", 0, b""),
            ("4.39 / dependent pair", dep+"second", 0, b""),
            ("4.39 / dependent levels", dep+"levels", 0, b""),
            ("4.39 / dependent reduction", dep+"neutral", 0, b""),
            ("4.39 / subtype proof", dep+"property", 0, b""),
            ("4.39 / subtype eta", dep+"filteredEta", 0, b""),
            ("4.39 / imported pair",
             command+"DependentForward.olean acrossSecond DependentTests=examples/v5/DependentTests.olean", 0, b""),
            ("4.39 / none branch", variant+"absent", 0, b""),
            ("4.39 / some branch", variant+"present", 0, b""),
            ("4.39 / list induction", variant+"seqInd", 0, b""),
            ("4.39 / recursive fold", variant+"mapped", 0, b""),
            ("4.39 / neutral tail", variant+"neutral", 0, b""),
            ("4.39 / sum branch", variant+"right", 0, b""),
            ("4.39 / proof sum", variant+"general", 0, b""),
            ("4.39 / imported fold",
             command+"VariantForward.olean acrossFold VariantTests=examples/v5/VariantTests.olean", 0, b""),
            ("4.39 / reject reversed fields", variant+"reversed", 1,
             b"lean-v5-check: unsupported or malformed term\n"),
            ("4.39 / default at Prop", operation+"defaultAt", 0, b""),
            ("4.39 / binary operation", operation+"betaBinary", 0, b""),
            ("4.39 / relation eta", operation+"etaRel", 0, b""),
            ("4.39 / computed relation", operation+"computed", 0, b""),
            ("4.39 / predicate recursor", operation+"recPred", 0, b""),
            ("4.39 / boolean comparison", operation+"compareBeta", 0, b""),
            ("4.39 / natural measure", operation+"measureBeta", 0, b""),
            ("4.39 / neutral wrapper", operation+"wrapNeutral", 0, b""),
            ("4.39 / wrapper levels", operation+"wrapLevels", 0, b""),
            ("4.39 / imported wrapper",
             command+"OperationForward.olean acrossWrap OperationTests=examples/v5/OperationTests.olean", 0, b""),
            ("4.39 / reject higher function", operation+"higher", 1,
             b"lean-v5-check: unsupported or malformed term\n"),
            ("4.39 / reject extra operation", operation+"extra", 1,
             b"lean-v5-check: unsupported or malformed term\n"),
            ("4.39 / membership projection", dual+"useMember", 0, b""),
            ("4.39 / scalar action", dual+"actBeta", 0, b""),
            ("4.39 / power", dual+"powBeta", 0, b""),
            ("4.39 / map eta", dual+"mapEta", 0, b""),
            ("4.39 / two maps", dual+"distinctMaps", 0, b""),
            ("4.39 / open parameter", dual+"underBinder", 0, b""),
            ("4.39 / cast of propositions", dual+"propCast", 0, b""),
            ("4.39 / output type", dual+"propOut", 0, b""),
            ("4.39 / neutral membership", dual+"neutral", 0, b""),
            ("4.39 / imported membership",
             command+"DualForward.olean foreignRec DualTests=examples/v5/DualTests.olean", 0, b""),
            ("4.39 / reject reversed map", dual+"reverse", 1,
             b"lean-v5-check: unsupported or malformed term\n"),
            ("4.39 / reject extra field", dual+"extra", 1,
             b"lean-v5-check: unsupported or malformed term\n"),
            ("4.39 / third alternative", branch+"third", 0, b""),
            ("4.39 / enum left", alt+"west", 0, b""),
            ("4.39 / enum middle", alt+"center", 0, b""),
            ("4.39 / enum right", alt+"east", 0, b""),
            ("4.39 / left payload", alt+"pos", 0, b""),
            ("4.39 / right payload", alt+"neg", 0, b""),
            ("4.39 / neutral payload", alt+"neutralSigned", 0, b""),
            ("4.39 / nested alternatives", alt+"useBoth", 0, b""),
            ("4.39 / ordering field", alt+"cmpBeta", 0, b""),
            ("4.39 / imported payload",
             command+"AlternativeForward.olean importedField AlternativeTests=examples/v5/AlternativeTests.olean", 0, b""),
            ("4.39 / reject different fields", alt+"rejectMixed", 1,
             b"lean-v5-check: unsupported or malformed term\n"),
            ("4.39 / reject four constructors", alt+"rejectFour", 1,
             b"lean-v5-check: unsupported or malformed term\n"),
            ("4.39 / order base", order+"start", 0, b""),
            ("4.39 / order step", order+"next", 0, b""),
            ("4.39 / dependent order", order+"dependent", 0, b""),
            ("4.39 / transitive order", order+"trans", 0, b""),
            ("4.39 / lift order", order+"lift", 0, b""),
            ("4.39 / order induction", order+"fromZero", 0, b""),
            ("4.39 / parallel order", order+"parallel", 0, b""),
            ("4.39 / indexed copy", order+"viaCopy", 0, b""),
            ("4.39 / reverse induction", order+"backward", 0, b""),
            ("4.39 / imported order",
             command+"OrderForward.olean localInduct OrderTests=examples/v5/OrderTests.olean", 0, b""),
            ("4.39 / reject changed index", order+"skip", 1,
             b"lean-v5-check: unsupported or malformed term\n"),
            ("4.39 / reject successor alias", order+"aliasCtor", 1,
             b"lean-v5-check: unsupported or malformed term\n"),
            ("4.39 / induction", peano+"induction", 0, b""),
            ("4.39 / recursive base", peano+"base", 0, b""),
            ("4.39 / recursive step", peano+"step", 0, b""),
            ("4.39 / two successors", peano+"twice", 0, b""),
            ("4.39 / dependent recursion", peano+"dependentStep", 0, b""),
            ("4.39 / nested recursion", peano+"nested", 0, b""),
            ("4.39 / imported induction",
             command+"PeanoForward.olean importedStep PeanoTests=examples/v5/PeanoTests.olean", 0, b""),
            ("4.39 / reject binary tree", peano+"binary", 1,
             b"lean-v5-check: unsupported or malformed term\n"),
            ("4.39 / reject unrelated field", dep+"wrong", 1,
             b"lean-v5-check: unsupported or malformed term\n"),
            ("4.39 / reject swapped fields", product+"wrong", 1,
             b"lean-v5-check: unsupported or malformed term\n"),
            ("4.39 / reject wrong universe", product+"high", 1,
             b"lean-v5-check: unsupported or malformed term\n"),
            ("4.39 / reject reversed relation", unique+"wrongOrder", 1,
             b"lean-v5-check: unsupported or malformed term\n"),
            ("4.39 / reject axiom relation", unique+"axiomField", 1,
             b"lean-v5-check: unsupported or malformed term\n"),
            ("4.39 / reject recursive constructor", zero+"unsupportedRec", 1,
             b"lean-v5-check: unsupported or malformed term\n"),
            ("4.39 / reject untrusted field", decision+"axiomField", 1,
             b"lean-v5-check: unsupported or malformed term\n"),
        ]
    if nat_fixtures:
        cases.extend(nat_cases(nat_fixtures, examples))
    table(work, cases)
    gui(root / "WinCheck.exe", "wincheck.s", work, (examples / "Mix.o", work / "six-test.o"))
    res = work / "desktop-res.o"
    run("windres", "--codepage=65001", "--target=pe-x86-64", "-i", "desktop.rc", "-O", "coff",
        "-o", res, cwd=WIN)
    shutil.copyfile(examples / "Mix.s", work / "Mix-reference.s")
    gui(root / "LeanAsm.exe", "desktop.s", work, (res,), ("-lgdi32", "-lcomdlg32"))
    env = dict(os.environ, TEMP=str(work), TMP=str(work))
    run(root / "LeanAsm.exe", "--smoke", cwd=work, env=env)
    desktop_files(work, res, root / "bin/lean.exe", examples)
    print("Desktop: checked both outputs, valid and invalid proofs and dependent example", flush=True)
    print(f"WinCheck: {len(cases)+2} cases", flush=True)


def package(out, dest, archive, lean419, nightly, fixtures_from=None, nat_fixtures=None):
    if fixtures_from and (lean419 or nightly):
        raise ValueError("choose saved fixtures or local toolchains")
    saved = fixture_data(fixtures_from) if fixtures_from else None
    with tempfile.TemporaryDirectory(dir=out, prefix="kit-") as temp:
        work = Path(temp)
        stage(out, dest, work, lean419, nightly, saved, nat_fixtures)
        for name, encoding in (("Win7-Test.cmd", "ascii"), ("Object-To-Asm.cmd", "ascii"),
                               ("Asm-To-Object.cmd", "ascii"), ("Object-Image.cmd", "ascii"),
                               ("Build-Library.cmd", "ascii"),
                               ("Build-UInt64.cmd", "ascii"), ("QuickStart.txt", "utf-8-sig")):
            s = (WIN / name).read_text(encoding="utf-8")
            (dest / name).write_bytes(s.replace("\n", "\r\n").encode(encoding))
        report = audit(dest)
        (dest / "Win7-PE.txt").write_bytes(report.replace("\n", "\r\n").encode())
        result = subprocess.run([dest/"WinCheck.exe", "--batch"], cwd=work,
                                capture_output=True, timeout=3600)
        print(result.stdout.decode("ascii").strip().replace("\r\n", "\n"), flush=True)
        result.check_returncode()
        if not b"PASS   All tests passed" in result.stdout:
            raise RuntimeError("Missing WinCheck summary")
        print(next(s for s in report.splitlines() if s.startswith("PASS:")))
        if archive:
            with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
                for f in sorted(dest.rglob("*")):
                    if f.is_file():
                        z.write(f, dest.name + "/" + f.relative_to(dest).as_posix())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "build/windows")
    parser.add_argument("--dest", type=Path, required=True, help="empty directory")
    parser.add_argument("--zip", type=Path, help="new ZIP file")
    parser.add_argument("--lean419", type=Path, help="also generate the v2 cache proof fixtures")
    parser.add_argument("--nightly", type=Path, help="copied 2026-12-19 nightly root for an optional v5 fixture")
    parser.add_argument("--fixtures-from", type=Path, help="reuse proof data in the exact stage 88 Windows ZIP")
    parser.add_argument("--nat-fixtures", type=Path, help="optional directory exported by tests/v5/small_nat.py")
    options = parser.parse_args()
    package(options.out.resolve(), options.dest.resolve(), options.zip, options.lean419, options.nightly,
            options.fixtures_from, options.nat_fixtures)
