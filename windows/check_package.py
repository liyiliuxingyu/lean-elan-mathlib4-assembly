#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test an extracted release with no developer tools on the search path."""
from argparse import ArgumentParser
from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from audit import audit, inspect
from check import check, run, ROOT
import sys
sys.path.insert(0, str(ROOT / "tools"))
from object_fixture import SOURCE, sample
from elan_fixture import fixture as elan_fixture
from pack_fixture import fixture as library_fixture, image_fixture
from image_fixture import reference as image_source


def verify(archive, scratch):
    with TemporaryDirectory(prefix="解压 验收 ", dir=scratch) as temp:
        base = Path(temp).resolve()
        with ZipFile(archive) as z:
            check(z.testzip() is None)
            for info in z.infolist():
                check((base / info.filename).resolve().is_relative_to(base), info.filename)
            z.extractall(base)
        roots = [p for p in base.iterdir() if p.is_dir()]
        check(len(roots) == 1, roots)
        root, = roots
        recorded = (root/"Win7-PE.txt").read_text(encoding="utf-8")
        check(audit(root) == recorded, "PE/import report is out of date")
        system = os.environ["SystemRoot"]
        env = dict(os.environ, ELAN_HOME=str(base/"outside"), LEAN_PATH=str(base/"absent"),
                   ELAN_TOOLCHAIN="test/unavailable:v0.0.0", PATH=system+r"\System32;"+system,
                   TEMP=str(base), TMP=str(base), HOME=str(base))
        # One WinCheck batch runs more than a hundred processes. The default
        # limit in check.run is for one process on its own.
        suite_timeout = 3600
        result = run(root/"WinCheck.exe", "--batch", env=env, cwd=base, timeout=suite_timeout)
        check(b"PASS   All tests passed" in result.stdout, result)
        print(result.stdout.decode("ascii").strip().replace("\r\n", "\n"))
        run(root / "LeanAsm.exe", "--smoke", cwd=base, env=env)
        # Execute the exact Win7 batch wrapper. No argument is passed to a shell
        # from an archive field. The file is addressed relative to the test dir.
        result = run(Path(system)/"System32/cmd.exe", "/d", "/c", "Win7-Test.cmd", "--batch",
                     cwd=root, env=env, timeout=suite_timeout)
        check(b"WinCheck exit code 0" in result.stdout, result.stdout[-400:])
        check(len(list(root.glob("WinCheck-OS-*.txt"))) == 1)
        check(b"PASS - standalone UInt64 compiler and linker" in result.stdout)
        check(b"PASS - desktop assembly edit and link" in result.stdout)
        check(b"PASS - image archive and symbol index" in result.stdout)
        if (root/"examples/v5").is_dir():
            check(b"PASS - v5 import closure and two library roots" in result.stdout)
            print("Import graph: exact closure and library reports via Win7 wrapper.")
        log, = root.glob("WinCheck-OS-*.txt")
        check(b"PASS - desktop assembly edit and link" in log.read_bytes())
        shell = Path(system) / "System32/cmd.exe"
        programs = [
                ("Mix", ".lean", [7, 2], b"22\n"), ("Six", ".o", [2, 3, 5, 7, 11, 13], b"184\n"),
                ("Six", ".s", [2, 3, 5, 7, 11, 13], b"184\n")]
        if (root/"examples/JoinBytes.lean").is_file():
            programs.extend(("JoinBytes", ext, [18, 52], b"4660\n") for ext in (".lean", ".s", ".o"))
        for name, ext, args, answer in programs:
            original = (root/"examples"/(name + ext)).read_bytes()
            src = base / ("有 空格 ! & 示例" + ext)
            src.write_bytes(original)
            existing = set(root.glob("UInt64-*"))
            run(shell, "/d", "/c", "Build-UInt64.cmd", src, "--batch", cwd=root, env=env)
            program, = set(root.glob("UInt64-*")) - existing
            check(src.read_bytes() == original)
            check((program/"Program.s").read_bytes() == (root/"examples"/(name+".s")).read_bytes())
            if ext != ".o":
                check((program/"Program.o").read_bytes() == (root/"examples"/(name+".o")).read_bytes())
            check((program/"Program.exe").read_bytes() == (root/"examples"/(name+".exe")).read_bytes())
            check(run(program/"Program.exe", *args, cwd=base, env=env).stdout == answer)
        bad = base/"invalid.o"
        bad.write_bytes(b"invalid")
        before = set(root.glob("UInt64-*"))
        run(shell, "/d", "/c", "Build-UInt64.cmd", bad, "--batch", cwd=root, env=env, status=1)
        check(before == set(root.glob("UInt64-*")))
        run(shell, "/d", "/c", "Build-UInt64.cmd", root/"examples/Demo.s", "--batch",
            cwd=root, env=env, status=1)
        check(before == set(root.glob("UInt64-*")))
        check(not list(base.glob("Lean-U64-*")))
        print("Standalone programs: verified Win7 wrapper, .lean, .o and .s builds, 3 executables and invalid inputs")
        check(not (base/"outside").exists())
        package = root/"bin/lean.exe"
        demo = root/"examples/Mix.lean"
        dest = base/"新 目标文件.o"
        run(package, "--compile-u64-o", demo, dest, cwd=base, env=env)
        check(dest.read_bytes() == (root/"examples/Mix.o").read_bytes())
        decoded = run(package, "--disassemble-u64-o", dest, cwd=base, env=env)
        check(decoded.stdout == (root/"examples/Mix.s").read_bytes())
        print(f"Relocation: Unicode and spaces, GUI, isolated PATH and Win7 wrapper passed. Mix.o {sha256(dest.read_bytes()).hexdigest()}")
        portable = root / "bin/lean-object.exe"
        obj = base / "输入 文件 ! & 例子.obj"
        output = base / "恢复 结果.s"
        check((root/"examples/Demo.o").read_bytes() == sample())
        check((root/"examples/Demo.s").read_bytes() == SOURCE)
        obj.write_bytes(sample())
        run(portable, obj, output, cwd=base, env=env)
        check(output.read_bytes() == SOURCE and obj.read_bytes() == sample())
        run(portable, obj, output, cwd=base, env=env, status=1)
        run(portable, obj, obj, cwd=base, env=env, status=1)
        check(output.read_bytes() == SOURCE and obj.read_bytes() == sample())
        assembler = root / "bin/lean-assemble.exe"
        rebuilt = base / "写回 文件 ! & 例子.o"
        run(assembler, output, rebuilt, cwd=base, env=env)
        check(rebuilt.read_bytes() == sample())
        run(assembler, output, rebuilt, status=1, cwd=base, env=env)
        run(assembler, "--check", output, obj, cwd=base, env=env)
        check(rebuilt.read_bytes() == obj.read_bytes() == sample())
        shell = Path(system) / "System32/cmd.exe"
        r = run(shell, "/d", "/c", "Object-To-Asm.cmd", obj, "--batch", cwd=root, env=env)
        check(b"MATCH:" in r.stdout)
        result, = root.glob("Recovered-*.s")
        check(result.read_bytes() == SOURCE)
        run(shell, "/d", "/c", "Asm-To-Object.cmd", result, "--batch", cwd=root, env=env)
        generated, = root.glob("Rebuilt-*.o")
        check(generated.read_bytes() == sample())
        run(shell, "/d", "/c", "Asm-To-Object.cmd", r"examples\Mix.s", "--batch",
            cwd=root, env=env, status=1)
        check(list(root.glob("Rebuilt-*.o")) == [generated])
        print("Portable COFF: exact text and object, Unicode, no overwrite and both batch wrappers passed.")
        r = run(shell, "/d", "/c", "Object-Image.cmd", obj, "--batch", cwd=root, env=env)
        check(b"MATCH: identical object image." in r.stdout)
        image, = root.glob("Image-*.s")
        check(image.read_bytes() == image_source(sample(), True) == (root/"examples/Image.s").read_bytes())
        run(shell, "/d", "/c", "Asm-To-Object.cmd", image, "--batch", cwd=root, env=env)
        new, = set(root.glob("Rebuilt-*.o")) - {generated}
        check(new.read_bytes() == sample() == obj.read_bytes())
        print("Object image: exact text, new object and offline batch wrappers passed.")
        fixtures, library = library_fixture("windows")
        example = root / "examples/Library"
        check(all((example / k).read_bytes() == v for k, v in fixtures.items()))
        run(shell, "/d", "/c", "Build-Library.cmd", example, "--batch", cwd=root, env=env)
        built, = root.glob("Library-*-*")
        check((built / "libLeanAsm.a").read_bytes() == library)
        run(root / "bin/lean-pack.exe", example, built, cwd=base, env=env, status=1)
        check((built / "libLeanAsm.a").read_bytes() == library)
        print("Portable library: exact indexed output and batch wrapper in isolated PATH passed.")
        images, indexed = image_fixture("windows")
        folder = root / "examples/Images"
        check(all((folder / k).read_bytes() == v for k, v in images.items()))
        check((root / "examples/ImageExpected.a").read_bytes() == indexed)
        run(shell, "/d", "/c", "Build-Library.cmd", folder, "--batch", cwd=root, env=env)
        second, = set(root.glob("Library-*-*")) - {built}
        check((second / "libImages.a").read_bytes() == indexed)
        print("Image archive: Win7 wrapper, fixed-layout members and symbol index passed.")
        samples, elibs = elan_fixture()
        src = root / "examples/Elan"
        check(all((src / k).read_bytes() == data for k, data in samples.items()))
        run(shell, "/d", "/c", "Build-Library.cmd", src, "--batch", cwd=root, env=env)
        elib, = set(root.glob("Library-*-*")) - {built, second}
        check({p.relative_to(elib).as_posix(): p.read_bytes() for p in elib.rglob("*")
               if p.is_file()} == elibs)
        print("Elan libraries: Win7 wrapper, COFF, import and GNU indexes verified.")
        # These edits are confined to our new disposable copy. A false positive
        # would be worse than a hard failure on an older system.
        proof = root / "examples/Proof.lean"
        proof.write_bytes((root/"examples/Reject.lean").read_bytes())
        err = run(root / "WinCheck.exe", "--batch", cwd=base, env=env, status=1, timeout=suite_timeout)
        check(b"FAIL   Proof / accept" in err.stdout and b"All tests passed" not in err.stdout)
        image = bytearray(package.read_bytes())
        start = int.from_bytes(image[0x3c:0x40], "little") + 24
        for loc, data in [(start+40, b"\x0a"), (start+48, b"\x0a"),
                          (start+112+13*8, b"\x01"), (image.index(b"CloseHandle\0"), b"MissingCall")]:
            changed = image.copy()
            changed[loc:loc+len(data)] = data
            try:
                inspect(changed)
            except ValueError:
                continue
            raise AssertionError(f"unexpected PE audit success at {loc}")
        print("Negative controls: failed sample and four invalid PE variants were detected")
        print(next(line for line in recorded.splitlines() if line.startswith("PASS:")))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--scratch", type=Path)
    options = parser.parse_args()
    verify(options.archive, options.scratch)
