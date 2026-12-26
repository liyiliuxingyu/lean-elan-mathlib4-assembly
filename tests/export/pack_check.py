#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Real source-to-library checks, without any assembler or archiver on PATH."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from pack_fixture import canonical, digest, expected, write_example


def check(value, *info):
    if not value:
        raise AssertionError(info)


def run(*argv, fail=False):
    env = dict(PATH="/nonexistent")
    if os.name == "nt":
        root = os.environ["SystemRoot"]
        env.update(SystemRoot=root, WINDIR=root, PATH=str(Path(root) / "System32"))
    r = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True,
                       timeout=60, env=env)
    check(r.returncode == int(fail) and bool(r.stderr) == fail, argv, r)
    return r


def verify(exe, base):
    platform = "windows" if os.name == "nt" else "linux"
    check(b"Usage" in run(exe, "--help").stdout)
    run(exe, fail=True)
    run(exe, "--check", base / "gone", fail=True)
    for n in (1, 2):
        src = base / f"文档 {n}"
        dst = base / f"静态库 {n}"
        lib = write_example(platform, src, n)
        snapshot = {p.relative_to(src): p.read_bytes() for p in src.rglob("*") if p.is_file()}
        check(run(exe, "--check", src).stdout == expected(lib))
        result = run(exe, src, dst)
        check(result.stdout.startswith(expected(lib)))
        check((dst / "libLeanAsm.a").read_bytes() == lib)
        check((dst / "programs").is_dir() and not list((dst / "programs").iterdir()))
        for key in ("NATIVE.json", "MODULES.tsv"):
            check((dst / key).read_bytes() == (src / key).read_bytes())
        run(exe, src, dst, fail=True)
        run(exe, src, src, fail=True)
        check((dst / "libLeanAsm.a").read_bytes() == lib)
        check({p.relative_to(src): p.read_bytes() for p in src.rglob("*") if p.is_file()} == snapshot)
    # Recompute outer digests where necessary so the intended inner check
    # actually runs. Only the disposable sample tree is ever modified.
    dst = base / "must not be created"
    cat = src / "ASSEMBLY.json"
    meta = src / "NATIVE.json"
    table = src / "MODULES.tsv"
    a = src / "src/Demo/Unit0.s"
    code = a.read_bytes()
    original = table.read_bytes()
    old = meta.read_bytes()
    saved = cat.read_bytes()
    outcomes = []

    def reject(message):
        r = run(exe, src, dst, fail=True)
        check(message in r.stderr and not dst.exists(), message, r.stderr)
        outcomes.append(message)

    def reset(text=original, **fields):
        table.write_bytes(text)
        record = json.loads(old)
        record.update(modules_sha256=digest(text))
        record.update(fields)
        meta.write_bytes(canonical(record))
        m = json.loads(saved)
        m["native"] = digest(meta.read_bytes())
        cat.write_bytes(canonical(m))

    cat.write_bytes(saved[:23])
    reject(b"incompatible")
    cat.write_bytes(saved)
    meta.write_bytes(old + b" ")
    reject(b"input SHA-256")
    meta.write_bytes(old)
    table.write_bytes(original + b"\n")
    reject(b"incompatible")
    reset()
    a.unlink()
    reject(b"read")
    a.write_bytes(code + b"\n")
    reject(b"input SHA-256")
    for text, warning in ((b"\t.include \"other.s\"\n", b"Assembly failed"),
                          (code.replace(b"+ 16]", b"+ 24]"), b"Object SHA-256")):
        a.write_bytes(text)
        m = json.loads(saved)
        m["sources"]["src/Demo/Unit0.s"] = digest(text)
        cat.write_bytes(canonical(m))
        reject(warning)
    a.write_bytes(code)
    reset(archive_sha256="0"*64)
    reject(b"Archive SHA-256")
    reset(members=3)
    reject(b"incompatible")
    reset(platform="other")
    reject(b"incompatible")
    reset(target="other")
    reject(b"incompatible")
    reset(schema=2)
    reject(b"incompatible")
    for before, after in [(b"Demo.Unit0", b"../escape"), (b"Demo.Unit0", b"Demo..Unit0"),
                          (b"Demo.Unit0", b"Demo\\Unit0"), (b"m000000.o", b"m000001.o"),
                          (b"m000000.o", b"programs/bad.o"), (b"m000001.o", b"m000000.o")]:
        reset(original.replace(before, after))
        reject(b"module row")
    reset(original.replace(b"\tdemo\t", b"\twrong\t"))
    reject(b"initializer")
    reset(original.replace(b"Demo.Unit1", b"Demo.Unit0"))
    reject(b"Unmatched")
    reset(original.rstrip(b"\n"))
    reject(b"module row")
    reset()
    check(run(exe, "--check", src).stdout == expected(lib))
    print(f"{platform} lean-pack: two exact libraries, Unicode, no overwrite, {len(outcomes)} rejections")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as td:
        verify(Path(sys.argv[1]).resolve(strict=True), Path(td))
