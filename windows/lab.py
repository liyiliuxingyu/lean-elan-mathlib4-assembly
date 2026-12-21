#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compile a local Lean example with the user's *copied* development tools.

All compiler processes use a fresh working folder in the copy. Results are
published separately. The original project, elan and leanc are never invoked.
"""
from argparse import ArgumentParser
from datetime import datetime
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent


def process(source, assets, results):
    source = source.resolve(strict=True)
    tc = assets / "tc"
    clang = assets / "clang64"
    ml = assets / "ml"
    lean = tc / "bin/lean.exe"
    cc = clang / "bin/clang.exe"
    dump = clang / "bin/llvm-objdump.exe"
    ext = source.suffix.lower()
    if ext not in (".lean", ".o", ".obj"):
        raise ValueError("请选择一个 .lean、.o 或 .obj 文件。")
    required = [dump] if ext != ".lean" else [lean, cc, dump, ml/".lake/build/lib/lean/Mathlib.olean"]
    for item in required:
        if not item.is_file():
            raise FileNotFoundError(f"缺少工作区工具链副本 {item}")
    if results == assets or assets in results.parents:
        raise ValueError("结果目录应与工具链副本分开。")
    paths = [ml/".lake/build/lib/lean", *sorted((ml/".lake/packages").glob("*/.lake/build/lib/lean")), tc/"lib/lean"]
    with tempfile.TemporaryDirectory(prefix="lab-", dir=assets) as folder:
        work = Path(folder)
        env = dict(os.environ, HOME=folder, ELAN_HOME=str(work/"home"), TEMP=folder, TMP=folder,
                   LEAN_CC=str(cc), LEAN_SYSROOT=str(tc), LEAN_PATH=os.pathsep.join(map(str, paths)),
                   PATH=os.pathsep.join([str(tc/"bin"), str(clang/"bin"),
                                         os.environ["SystemRoot"] + r"\System32", os.environ["SystemRoot"]]))
        log = []

        def execute(app, *args):
            p = subprocess.run([str(app), *map(str, args)], capture_output=True, cwd=work,
                               env=env, timeout=300, stdin=subprocess.DEVNULL)
            if p.stderr:
                msg = p.stderr.decode("utf-8", errors="replace").strip()
                print(msg)
                log.append(msg)
            if p.returncode:
                if p.stdout:
                    print(p.stdout.decode("utf-8", errors="replace").strip())
                raise RuntimeError(f"{app.name} 退出码 {p.returncode}")
            return p.stdout

        def disassemble(name):
            data = execute(dump, "-dr", "--x86-asm-syntax=intel", name)
            out = name.rsplit(".", 1)[0] + ".disasm.txt"
            (work / out).write_bytes(data)

        if ext == ".lean":
            shutil.copyfile(source, work/"Input.lean")
            version = execute(lean, "--version").decode().strip()
            log.append(version)
            print(version, flush=True)
            messages = execute(lean, "-j1", "-c", "Input.c", "-o", "Input.olean", "Input.lean")
            if messages:
                response = messages.decode("utf-8", errors="replace").strip()
                print(response)
                log.append(response)
            flags = ["-I", tc/"include", f"-ffile-prefix-map={tc}=LeanSDK",
                     "-O2", "-ffunction-sections", "-fdata-sections"]
            execute(cc, *flags, "-S", "-masm=intel", "Input.c", "-o", "Input.s")
            execute(cc, *flags, "-c", "Input.c", "-o", "Input.o")
            execute(cc, "-c", "Input.s", "-o", "Input.from-s.o")
            disassemble("Input.o")
            disassemble("Input.from-s.o")
            keep = ["Input.lean", "Input.c", "Input.olean", "Input.s", "Input.o", "Input.disasm.txt",
                    "Input.from-s.o", "Input.from-s.disasm.txt"]
        else:
            obj = "Input" + ext
            shutil.copyfile(source, work / obj)
            disassemble(obj)
            keep = [obj, "Input.disasm.txt"]
        results.mkdir(parents=True, exist_ok=True)
        dest = results / datetime.now().strftime("run-%Y%m%d-%H%M%S-%f")
        dest.mkdir()
        for name in keep:
            shutil.copyfile(work/name, dest/name)
        (dest/"Run.txt").write_text("\n".join([source.name, *log, *keep]) + "\n",
                                    encoding="utf-8-sig")
        return dest


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, help="one trusted .lean file or an object file")
    parser.add_argument("--batch", action="store_true", help="do not pause the CMD launcher")
    parser.add_argument("--copy", type=Path, default=HERE.parent.parent/"work/dev",
                        help="working copy with tc, clang64 and ml subdirectories")
    parser.add_argument("--results", type=Path, default=HERE/"Runs")
    args = parser.parse_args()
    example = HERE/"Mix.lean"
    if not example.exists():
        example = HERE.parent/"examples/Mix.lean"
    dest = process(args.file or example, args.copy.resolve(), args.results.resolve())
    print("已完成，结果保存在")
    print(dest)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError, RuntimeError) as error:
        print(error, file=sys.stderr)
        raise SystemExit(1)
