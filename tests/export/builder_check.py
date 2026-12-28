#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test a staged Windows builder without relying on the developer's PATH."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "windows"))
import builder
from assembly_export import normalize


def check(ok, *why):
    if not ok:
        raise ValueError(why)


def exercise(folder, out, everything=False):
    manifest = builder.verify(folder)
    folder = folder.resolve(strict=True)
    kit = folder.parent / builder.SDK
    out = out.resolve()
    check(not out.exists() and not out.is_relative_to(folder) and not out.is_relative_to(kit),
          "select a new scratch folder outside both packages")
    out.mkdir(parents=True)
    env = {key: os.environ[key] for key in ("SystemRoot", "WINDIR", "COMSPEC") if key in os.environ}
    scratch = out / "临时 文件"
    scratch.mkdir()
    env.update(PATH="", LEAN_SYSROOT=str(out / "unused"), LEAN_PATH=str(out / "missing"),
               ELAN_HOME=str(out / "unused"), HOME=str(scratch), USERPROFILE=str(scratch),
               TEMP=str(scratch), TMP=str(scratch), TMPDIR=str(scratch))
    tool = folder / "LeanAsmBuild.exe"
    calls = []

    def run(label, exe, *args, status=0, required=b""):
        result = subprocess.run([exe, *args], cwd=out, env=env, input=b"", capture_output=True,
                                creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS,
                                timeout=5400)
        check(result.returncode == status and required in result.stdout + result.stderr, label,
              result.returncode, result.stdout[-500:], result.stderr[-500:])
        calls.append({"test": label, "exit": status})
        print(label, result.returncode, flush=True)
        return result.stdout

    def same_object(path):
        obj = (path / "Program.o").read_bytes()
        direct = (path / "Direct.obj").read_bytes()
        check(normalize(obj, "windows") == normalize(direct, "windows"), "independent COFF mismatch")
        listing = (path / "Program.disasm.txt").read_bytes()
        check(b"coff-x86-64" in listing and b"Disassembly of section" in listing,
              "no instructions in listing")
        return obj

    examples = folder / "examples"
    run("help", tool, "--help", required=b"--object-only")
    run("unknown option", tool, "--unknown", "x", "y", status=2, required=b"--object-only")
    run("missing input", tool, "missing.lean", "absent", status=1)
    check(not (out / "absent").exists(), "created output for absent input")
    theory = out / "证明 1"
    run("no main", tool, "--object-only", examples / "Identity.lean", theory, required=b"MATCH")
    check(not (theory / "Program.exe").exists(), "unexpected executable")
    run("handwritten checker", folder / "lean-v5-check.exe", theory / "Program.olean", "--all",
        required=b"checked\tcheck_id\nmodule\t1\t1\t0\t0")
    run("wrong proof", tool, "--object-only", examples / "Rejected.lean", "bad", status=1,
        required=b"Type mismatch")
    check(not (out / "bad/Program.o").exists(), "unexpected output after rejection")

    if "examples/Solver.lean" in manifest["files"]:
        trial = out / "solver"
        run("build solver", tool, examples / "Solver.lean", trial, required=b"MATCH")
        same_object(trial)
        text = run("native solver", trial / "Program.exe")
        check(text.replace(b"\r\n", b"\n") == b"UNSAT SAT SAT UNSAT\n", "unexpected solver result")
    stem = "Everything" if everything else "Probe"
    source = out / "源码 & 演示 (1).lean"
    input_bytes = (examples / (stem + ".lean")).read_bytes()
    source.write_bytes(input_bytes)
    target = out / "程序 & 空格"
    run("Lean to EXE", tool, source, target, required=b"MATCH")
    check(source.read_bytes() == (target / "Program.lean").read_bytes() == input_bytes,
          "source changed")
    obj = same_object(target)
    outputs = {f.name: builder.hash_path(f) for f in target.iterdir() if f.is_file()}
    check({"Program.c", "Program.s", "Program.o", "Direct.obj", "Program.disasm.txt",
           "Program.olean", "Program.ilean", "Program.exe"} <= outputs.keys(), "missing output")
    run("reject existing target", tool, source, target, status=1)
    check(outputs == {f.name: builder.hash_path(f) for f in target.iterdir() if f.is_file()},
          "existing target changed")
    run("from C", tool, "--from-c", target / "Program.c", "c", required=b"MATCH")
    run("from assembly", tool, "--assemble", target / "Program.s", "asm", required=b"LINK")
    check(normalize(same_object(out / "c"), "windows") == normalize(obj, "windows"), "C round trip")
    run("from object", tool, "--disassemble", target / "Program.o", "dump", required=b"DUMP")
    comparisons = ["c", "asm", "dump"]
    routes = [("Lean", target), ("C", out / "c"), ("ASM", out / "asm")]
    if manifest.get("recovery") == 1:
        rec = out / "恢复 & 重组"
        run("recover COFF", tool, "--recover", target / "Program.o", rec, required=b"MATCH")
        check(normalize(same_object(rec), "windows") == normalize(obj, "windows")
              and (rec / "Direct.obj").read_bytes() == obj, "round-trip object differs")
        check({p.name for p in rec.iterdir()} ==
              {"Direct.obj", "Program.o", "Program.s", "Program.disasm.txt"}, "bad recovery layout")
        restored = (rec / "Program.s").read_bytes()
        check(b".intel_syntax" in restored and b".Lbranch" in restored and b".incbin" not in restored,
              "missing symbolic assembly")
        run("refuse existing folder", tool, "--recover", target / "Program.o", rec, status=1)
        check((rec / "Program.s").read_bytes() == restored, "overwrote prior result")
        run("link recovered", tool, "--assemble", rec / "Program.s", "relinked", required=b"LINK")
        comparisons += [rec.name, "relinked"]
        routes.append(("recovered", out / "relinked"))
        run("recover theory", tool, "--recover", theory / "Direct.obj", "theory_rec", required=b"MATCH")
        same_object(out / "theory_rec")
        for i, invalid in enumerate((b"", obj[:19], obj[:-1], b"\x7fELF" + obj[4:],
                                     obj[:8] + b"\xff"*4 + obj[12:],
                                     obj[:12] + b"\xff"*4 + obj[16:])):
            bad = out / "invalid.obj"
            bad.write_bytes(invalid)
            path = out / ("rejected" + str(i))
            run("reject invalid object " + str(i), tool, "--recover", bad, path, status=1)
            check(bad.read_bytes() == invalid and not (path / "Program.o").exists(), "invalid object")
    via_result = None
    native_listing = manifest.get("native_listing") == 1
    native_folders = set()
    native_reference = None
    if manifest.get("via_object") == 1:
        # The converted object, not the original Direct.obj, must feed the linker.
        via = out / "经过目标文件 & 汇编"
        log = run("Lean via direct COFF", tool, "--via-object", source, via, required=b"MATCH")
        steps = (b"LEAN   ", b"CLANG  Program.c -> Direct.obj", b"READ   Direct.obj -> Program.s",
                 b"WRITE  Program.s -> Program.o", b"MATCH  AMD64",
                 b"LIST   " if native_listing else b"DUMP   ", b"LINK   Program.o")
        order = [log.index(step) for step in steps]
        check(order == sorted(order) and b"ASM    " not in log, "unexpected compilation route")
        via_obj = same_object(via)
        check(via_obj == normalize(obj, "windows") and via_obj[4:8] == bytes(4),
              "handwritten path emitted a different object")
        check((via / "Program.lean").read_bytes() == input_bytes == source.read_bytes(),
              "changed original Lean input")
        check((via / "Program.c").read_bytes() == (target / "Program.c").read_bytes(),
              "C translation differs")
        check((via / "Program.s").read_bytes() == (out / "恢复 & 重组/Program.s").read_bytes(),
              "portable and LLVM recovery differ")
        comparisons.append(via.name)
        routes.append(("via-object", via))
        via_theory = out / "定理 & 复核"
        run("via object, no main", tool, "--via-object-only", examples / "Identity.lean", via_theory,
            required=b"WRITE  Program.s -> Program.o")
        check(not (via_theory / "Program.exe").exists() and
              same_object(via_theory) == normalize((theory / "Program.o").read_bytes(), "windows"),
              "object-only path differs")
        run("check theory via object", folder / "lean-v5-check.exe", via_theory / "Program.olean",
            "--all", required=b"checked\tcheck_id\nmodule\t1\t1\t0\t0")
        run("reject bad Lean via object", tool, "--via-object", examples / "Rejected.lean",
            "bad-via", status=1, required=b"Type mismatch")
        check(not any((out / "bad-via" / k).exists() for k in
                      ("Program.exe", "Program.o", "Program.s", "Direct.obj")), "bad Lean advanced")
        run("refuse existing via target", tool, "--via-object", source, via, status=1)
        # This directory contains only the three EXEs. It has no LLVM or Lean installation.
        isolated = out / "仅限三个程序"
        isolated.mkdir()
        for exe in (tool, folder / "lean-object.exe"):
            shutil.copyfile(exe, isolated / exe.name)
        driver = isolated / tool.name
        run("no assembler fallback", driver, "--roundtrip", via / "Direct.obj", "missing-writer",
            status=1, required=b"Could not start")
        check((out / "missing-writer/Program.s").is_file() and
              not (out / "missing-writer/Program.o").exists(), "missing tool fallback")
        shutil.copyfile(folder / "lean-assemble.exe", isolated / "lean-assemble.exe")
        isolated_out = out / "独立恢复 & 汇编"
        run("three executables only", driver, "--roundtrip", via / "Direct.obj", isolated_out,
            required=b"MATCH")
        check({p.name for p in isolated_out.iterdir()} == {"Direct.obj", "Program.o", "Program.s"}
              and all((isolated_out / k).read_bytes() == (via / k).read_bytes()
                      for k in ("Direct.obj", "Program.o", "Program.s")), "wrong round trip")
        if native_listing:
            from native_listing_check import check_listing
            listed = out / "带位置的清单"
            run("inspect without LLVM", driver, "--inspect", via / "Direct.obj", listed, required=b"LIST ")
            same_object(listed)
            obj, asm, text = [(listed / k).read_bytes() for k in
                              ("Program.o", "Program.s", "Program.disasm.txt")]
            coverage = check_listing(obj, asm, text)
            check(coverage["instructions"] > 0 and coverage["relocations"] > 0, "empty native listing")
            native_reference = builder.hash_path(listed / "Program.disasm.txt")
            native_folders.add(via)
            check(text == (via / "Program.disasm.txt").read_bytes(), "different via-object listing")
            run("reject existing inspect", driver, "--inspect", via / "Direct.obj", listed, status=1)
        run("reject existing round trip", driver, "--roundtrip", via / "Direct.obj", isolated_out,
            status=1)
        run("reject invalid COFF", driver, "--roundtrip", via / "Program.s", "bad-round",
            status=1, required=b"Cannot recover")
        check(not (out / "bad-round/Program.o").exists(), "output from invalid COFF")
        via_result = dict(assembly=builder.hash_path(via / "Program.s"),
                          object=builder.hash_path(via / "Program.o"),
                          executable=builder.hash_path(via / "Program.exe"),
                          converters={k: manifest["files"][k] for k in
                                      ("lean-object.exe", "lean-assemble.exe")})
        if manifest.get("studio") == 1:
            studio = folder / "LeanAsmStudio.exe"
            gui = out / "离线窗口 & 预览"
            run("studio build and preview", studio, "--smoke", gui)
            check(not (gui / "Program.exe").exists() and same_object(gui) ==
                  (via_theory / "Program.o").read_bytes(), "wrong studio output")
            for name in ("Program.lean", "Program.c", "Program.s", "Program.disasm.txt"):
                check((gui / name).read_bytes() == (via_theory / name).read_bytes(), name)
            run("studio refuses existing directory", studio, "--smoke", gui, status=2)
            run("no test switches in distribution", studio, "--test", "0", source,
                out / "disabled", status=2)
            check(not (out / "disabled").exists(), "test mode enabled")
            c_obj = out / "C 经目标文件"
            log = run("C via direct COFF", tool, "--from-c-via-object", via / "Program.c",
                      c_obj, required=b"MATCH")
            check(b"LEAN   " not in log and b"ASM    " not in log and
                  all(step in log for step in steps[1:]) and same_object(c_obj) == via_obj and
                  (c_obj / "Program.s").read_bytes() == (via / "Program.s").read_bytes(),
                  "unexpected route from C")
            asm_obj = out / "手写汇编器 & 链接"
            log = run("native writer then link", tool, "--assemble-native", c_obj / "Program.s",
                      asm_obj, required=b"LINK   Program.o")
            check(b"WRITE  " in log and b"MATCH" not in log and b"ASM    " not in log and
                  (asm_obj / "Program.o").read_bytes() == via_obj, "unexpected native route")
            if native_listing:
                native_folders.add(c_obj)
            comparisons += [c_obj.name, asm_obj.name]
            routes += [("C via COFF", c_obj), ("native assembly", asm_obj)]
            for i, (flag, src, stage) in enumerate((
                    ("--from-c-only", via / "Program.c", b"ASM    "),
                    ("--from-c-via-object-only", via / "Program.c", b"WRITE  "),
                    ("--assemble-only", target / "Program.s", b"ASM    "),
                    ("--assemble-native-only", via / "Program.s", b"WRITE  "))):
                path = out / ("未链接 " + str(i))
                log = run(flag, driver if i == 3 else tool, flag, src, path, required=stage)
                check(b"LINK   " not in log and not (path / "Program.exe").exists() and
                      (b"MATCH" in log) == (i < 2) and
                      normalize((path / "Program.o").read_bytes(), "windows") == via_obj,
                      "bad object-only route", flag)
                if i < 2:
                    same_object(path)
                if i == 1 and native_listing:
                    native_folders.add(path)
                if i == 3:
                    check({p.name for p in path.iterdir()} == {"Program.s", "Program.o"} and
                          (path / "Program.o").read_bytes() == via_obj, "native only output")
                else:
                    comparisons.append(path.name)
            invalid = out / "invalid.s"
            invalid.write_bytes(b"not supported\n")
            run("native writer refuses invalid input", driver, "--assemble-native-only",
                invalid, "bad-native", status=1)
            check(not (out / "bad-native/Program.o").exists(), "rejected input produced an object")
            run("native writer refuses overwrite", driver, "--assemble-native-only",
                via / "Program.s", asm_obj, status=1)
            check((asm_obj / "Program.o").read_bytes() == via_obj, "existing target changed")
            via_result["studio"] = manifest["files"][studio.name]
            via_result["linked_routes"] = len(routes)
    for path in [out / mode for mode in comparisons]:
        run("compare " + path.name, tool, "--compare", target / "Program.o", path / "Program.o",
            required=b"MATCH")
        # Both readers must agree on the COFF bytes above. Compare listing text
        # with the exact reference for the formatter used on this route.
        expected = native_reference if path in native_folders else outputs["Program.disasm.txt"]
        check(expected == builder.hash_path(path / "Program.disasm.txt"), "listing differs", path)
    args = [str(n) for n in (*range(256), 256, 257, 65535, 1 << 32, 1 << 63, 2**64-1)]
    oracle = run("bundled native reference", kit / "bin/Everything.exe", *args)
    check(len(oracle.splitlines()) == len(args), "reference row count")
    for mode, path in routes:
        check(run("native " + mode, path / "Program.exe", *args) == oracle, mode)
        check(builder.hash_path(path / "Program.exe") == outputs["Program.exe"], "EXE differs", mode)
    run("invalid program argument", target / "Program.exe", "bad", status=2)

    # Force a read beyond the first 64 KiB even if the program is small.
    large = obj + bytes(131072)
    sample, changed = out / "base.obj", out / "changed.o"
    sample.write_bytes(large)
    for i in (4, 5, 6, 7, 0, 3, 8, 16, 65535, 65536, len(large)-1):
        data = bytearray(large)
        data[i] ^= 1
        changed.write_bytes(data)
        run("compare byte " + str(i), tool, "--compare", sample, changed,
            status=0 if 4 <= i < 8 else 1)
        check(changed.read_bytes() == data, "comparison changed bytes")
    for label, data in [("short header", b""), ("wrong length", large[:-1]), ("extra bytes", large+b"x")]:
        changed.write_bytes(data)
        run(label, tool, "--compare", sample, changed, status=1)
    check(sample.read_bytes() == large, "left operand changed")
    report = dict(tests=calls, program=stem, runtime_inputs=len(args), files=outputs,
                  exe_bytes=(target / "Program.exe").stat().st_size,
                  normalized_coff_sha256=hashlib.sha256(normalize(obj, "windows")).hexdigest(),
                  reference_sha256=hashlib.sha256(oracle).hexdigest(),
                  builder_sha256=manifest["files"][tool.name])
    if via_result is not None:
        report["via_object"] = via_result
    (out / "TESTS.json").write_bytes(builder.canonical(report))
    print(len(calls), "processes passed,", len(args), "inputs per native route")
    print(stem, len(calls), len(args), report["exe_bytes"], report["normalized_coff_sha256"],
          outputs["Program.exe"], report["reference_sha256"], sep="\t")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--everything", action="store_true", help="use import Mathlib instead of two modules")
    a = p.parse_args()
    exercise(a.folder.resolve(strict=True), a.out, a.everything)
