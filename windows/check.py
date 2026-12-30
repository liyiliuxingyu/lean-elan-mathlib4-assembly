#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise the actual Windows EXEs, generated COFF code and error paths."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import ctypes as ct
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tarfile

from fixtures import fixture
from object_fixture import SOURCE, sample

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"
FRONT = TESTS / "frontend"
U64 = TESTS / "uint64"
# Each suite starts many independently timed processes. A single-process
# limit can expire during normal file creation on an external drive.
SUITE_TIMEOUT = 3600


def run(*args, status=0, data=b"", timeout=90, **options):
    r = subprocess.run([str(x) for x in args], input=data, capture_output=True, timeout=timeout, **options)
    if r.returncode != status:
        raise AssertionError((args, status, r.returncode, r.stdout[:256], r.stderr[:512]))
    return r


def check(cond, *details):
    if not cond:
        raise AssertionError(details)


def portable_object(out, work):
    exe = out / "bin/lean-object.exe"
    obj, dst = work / "模块 1.obj", work / "恢复 1.s"
    raw = sample()
    obj.write_bytes(raw)
    check(b"Usage" in run(exe, "--help").stdout)
    run(exe, status=1)
    run(exe, obj, status=1)
    check(run(exe, obj, "-").stdout == SOURCE)
    run(exe, obj, dst)
    check(dst.read_bytes() == SOURCE)
    run(exe, obj, dst, status=1)
    run(exe, obj, obj, status=1)
    check(obj.read_bytes() == raw and dst.read_bytes() == SOURCE)
    # Bounds, branch destinations, unsupported opcodes, auxiliary symbol
    # references, misplaced or overlapping relocations and truncated ULEB.
    cases = [raw[:n] for n in (0, 1, 19, 20, 219, 221, 246, 267, 268, 555, len(raw)-1)]
    for off, patch in [
        (0, b"\x4c\x01"), (2, b"\xff\xff"), (8, b"\xff"*4), (12, b"\xff"*4),
        (20+3*40+20, b"\xff"*4), (20+3*40+32, b"\xff\xff"),
        (220, b"\x0f\x3f"), (224, b"\x01"), (224, b"\x7f"), (246, b"\x48"),
        (247, b"\x01"), (251, b"\x01"), (255, b"\x03"), (257, b"\x08"),
        (267, b"\x80"), (268+18*8, b"\x22"), (268+18*14+17, b"\xff"),
    ]:
        cases.append(raw[:off] + patch + raw[off+len(patch):])
    invalid = work / "invalid.s"
    for i, data in enumerate(cases):
        obj.write_bytes(data)
        r = run(exe, obj, invalid, status=1)
        check(not invalid.exists() and r.stderr and not r.stdout and obj.read_bytes() == data, i)
    print(f"Portable COFF: round trip fixture, no overwrite, {len(cases)} invalid objects rejected",
          flush=True)


def portable_assembler(out, work):
    exe, reader = out / "bin/lean-assemble.exe", out / "bin/lean-object.exe"
    src, obj, ref = work / "汇编 模块.s", work / "重建 模块.o", work / "参考 例子.obj"
    raw = sample()
    src.write_bytes(SOURCE)
    ref.write_bytes(raw[:4] + b"\xff\x00\x33\x11" + raw[8:])
    check(b"Usage" in run(exe, "--help").stdout)
    for args in [(), (src,), ("--bad", src, ref), ("--check", src, work / "gone.o")]:
        run(exe, *args, status=1)
    run(exe, src, obj)
    check(obj.read_bytes() == raw and run(reader, obj, "-").stdout == SOURCE)
    check(run(exe, "--check", src, ref).stdout.startswith(b"MATCH:"))
    check(ref.read_bytes()[4:8] == b"\xff\x00\x33\x11")
    for path in (src, obj):
        run(exe, src, path, status=1)
    check(obj.read_bytes() == raw and src.read_bytes() == SOURCE)
    for text in [SOURCE.replace(b"\n", b"\r\n"), b"\xef\xbb\xbf" + SOURCE, SOURCE.rstrip(b"\n")]:
        src.write_bytes(text)
        run(exe, "--check", src, ref)
    src.write_bytes(SOURCE)
    for i in [0, 3, 8, 221, 247, 268, len(raw)-1]:
        ref.write_bytes(raw[:i] + bytes([raw[i] ^ 1]) + raw[i+1:])
        check(run(exe, "--check", src, ref, status=1).stderr.startswith(b"MISMATCH:"))
    # The new object must reflect real edits, including recalculating the
    # branch distance after inserting another instruction before the label.
    changed = SOURCE.replace(b"\tje\t", b"\tjne\t").replace(b"+ 16]", b"+ 24]")
    changed = changed.replace(b"\tjmp\t", b"\tpxor\txmm0, xmm0\n\tjmp\t")
    src.write_bytes(changed)
    edit = work / "edited.o"
    run(exe, src, edit)
    data = edit.read_bytes()
    check(data[223:225] == b"\x75\x15" and data[236] == 24)
    check(run(reader, edit, "-").stdout == changed.replace(b"branch4_22", b"branch4_26"))
    run(exe, "--check", src, edit)
    run(exe, "--check", src, obj, status=1)
    # Source aliases are symbolic. Their numeric suffix must not be used to
    # compute jump distances.
    src.write_bytes(SOURCE.replace(b"branch4_22", b"branch4_99"))
    run(exe, "--check", src, obj)
    cases = [b"", b"\x00", b"\xff\xfe" + SOURCE, raw, SOURCE[:100], SOURCE[:-26],
             SOURCE + b"\t.include \"other.s\"\n", SOURCE + b"\tret\n"]
    for old, new in [
        (b"\t.def demo", b"\t.def wrong"), (b"\t.globl demo\n", b""),
        (b"\t.globl demo", b"\t.globl demo\n\t.globl demo"), (b".scl 2", b".scl 3"),
        (b".p2align 4", b".p2align 9"), (b".p2align 4", b".p2align " + b"9"*64),
        (b".Lsec4:", b".Lsec3:"), (b".Lsec4:", b".Lsec32768:"), (b".Lsec4:", b""),
        (b"demo:\n", b"demo:\ndemo:\n"), (b"demo:\n", b""),
        (b"one_only", b"bogus"), (b"\"input.c\"", b"\"\""),
        (b"\"input.c\"", b'"' + b"a"*19 + b'"'),
        (b"test\trcx", b"syscall\trcx"), (b"rcx, rcx", b"rcx, ecx"),
        (b"\tmov\t", b"\t.byte 0x90\n\tmov\t"),
        (b"\tje\t", b"\tjz_bad\t"), (b"\tje\t", b"\t.nops 16\n\tje\t"),
        (b".Lbranch4_22:", b""), (b".Lbranch4_22:", b"\tpxor\txmm0, xmm0\n"*38 + b".Lbranch4_22:"),
        (b"+ 16]", b"+ 2147483648]"), (b"4*rax", b"3*rax"), (b"4*rax", b"4*rsp"),
        (b"rip + item", b"rip + .Lsec9"), (b"\tret\n", b"\tret\r"),
        (b"\tret\n", b"\tret\x00\n"), (b".addrsig\n", b".addrsig\n\t.addrsig\n"),
        (b"worker\n", b"worker,\n"), (b"\tret\n", b"\t.incbin \"other.o\"\n")
    ]:
        check(old in SOURCE, old)
        cases.append(SOURCE.replace(old, new))
    dst = work / "rejected.o"
    for i, code in enumerate(cases):
        src.write_bytes(code)
        r = run(exe, src, dst, status=1)
        check(not dst.exists() and src.read_bytes() == code and r.stderr and not r.stdout, i)
    print(f"Portable assembler: edits, timestamps, local labels, {len(cases)} invalid inputs rejected",
          flush=True)


def runtime(out):
    exe = out / "test"
    print(run(sys.executable, "-B", TESTS / "core-check/levels.py", exe / "core-level.exe",
              timeout=SUITE_TIMEOUT).stdout.decode().strip(), flush=True)
    names = ("core-check", "env", "standalone-memory", "array-core", "nat-arith",
             "level-construct", "hash", "utf8", "utf8-extra", "kernel-data",
             "olean", "descriptor", "settings")
    for name in names:
        result = run(exe / (name + ".exe"))
        if name == "level-construct":
            check(result.stderr == b"PANIC at Lean.Level.mkData Lean.Level:46:35: universe level depth is too big\n")
        else:
            check(not result.stderr, name, result.stderr)
    for arg, msg in (("oom", "out of memory"), ("scalar", "out of memory"),
                     ("bytes", "out of memory"), ("fixed", "invalid object layout"),
                     ("ctor", "invalid constructor layout"), ("tag", "unsupported object tag in standalone release")):
        r = run(exe / "standalone-memory.exe", arg, status=1)
        check(r.stderr == ("INTERNAL PANIC: " + msg + "\n").encode(), arg, r.stderr)
    for op in ("shiftl", "pow"):
        for args in ([], ["heap"]):
            result = run(exe / "nat-arith.exe", op, *args, status=1)
            check(("Nat." + op + " exponent is too big").encode() in result.stderr)
    check(b"looseBVarRange exceeds 20 bits" in run(exe / "core-check.exe", "invalid-index", status=1).stderr)
    probe = out / "bin/lean-runtime-check.exe"
    p = run(probe)
    check(not p.stdout and not p.stderr, p)
    for arg in ("zero", "m-short", "object", "null", "thunk"):
        p = run(probe, arg, status=1)
        want = "invalid thunk" if arg == "thunk" else "invalid closure application"
        check(not p.stdout and p.stderr == f"INTERNAL PANIC: {want}\n".encode(), arg, p)
    p = run(probe, "strings")
    check(not p.stdout and not p.stderr, p)
    for arg, msg in (("position", "invalid String.Pos at String.get!"), ("bytes", "out of memory")):
        p = run(probe, arg, status=1)
        check(not p.stdout and p.stderr == f"INTERNAL PANIC: {msg}\n".encode(), arg, p)
    print(f"Runtime: {len(names)+2} assembly suites and 18 negative controls", flush=True)
    p = run(out / "bin/lean-math-check.exe")
    check(p.stdout == b"PASS: 12 functions, 133136 results (Lean SDK + Mathlib)\n" and not p.stderr, p)
    print(p.stdout.decode().strip(), flush=True)


def frontend(out, work):
    lean = out / "bin/lean.exe"
    check(b"Windows x86-64" in run(lean, "--version").stdout)
    check(b"--compile-u64" in run(lean, "--help").stdout)
    for args in (["--unknown"], ["--compile-u64x"], [work / "absent.lean"]):
        r = run(lean, *args, status=2)
        check(not r.stdout and r.stderr, args)
    cases = [(p, code) for label, code in (("accept", 0), ("reject", 1))
             for p in sorted((FRONT / label).glob("*.lean"))]

    def fixture(item):
        path, code = item
        source = path.read_bytes()
        for binary in (lean, out / "bin/lean-check.exe"):
            file = run(binary, path, status=code)
            pipe = run(binary, "-", status=code, data=source)
            check(file.stderr == pipe.stderr and not file.stdout and not pipe.stdout, path)
            check(bool(file.stderr) == bool(code), path)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fixture, cases))
    core = [(FRONT / "core/accept.lean").read_bytes()]
    core.extend((line + "\n").encode() for line in (FRONT / "core/reject.txt").read_text(encoding="utf-8").splitlines())
    path = work / "中文 文件.lean"
    for i, source in enumerate(core):
        path.write_bytes(source)
        for binary in (lean, out / "bin/lean-core-check.exe"):
            file = run(binary, path, status=int(i != 0))
            pipe = run(binary, "-", status=int(i != 0), data=source)
            check(file.stderr == pipe.stderr and not file.stdout and not pipe.stdout, i)
            check(bool(file.stderr) == bool(i), i)
    bom = b"\xef\xbb\xbf"
    good = b"theorem ident (P : Prop) (h : P) : P := h\r\n"
    bad = b"theorem bad (P Q : Prop) (h : P) : Q := h\r\n"
    for binary in (lean, out / "bin/lean-check.exe"):
        path.write_bytes(bom + good)
        run(binary, path)
        run(binary, "-", data=bom + bom + good, status=1)
        check(run(binary, "-", data=bom + bad, status=1).stderr ==
              run(binary, "-", data=bad, status=1).stderr, "BOM changed column")
    run(lean, "-", data=bom + core[0])
    run(lean, "--compile-u64", "-", data=bom + b"def one : UInt64 := 1\r\n")
    print(f"Frontend: {len(cases)} proposition and {len(core)} core fixtures, file and stdin, both entry points, BOM and CRLF", flush=True)


def vectors():
    top = (1 << 64) - 1
    yield (2, 3, 5, 7, 11, 13)
    yield (0,) * 6
    yield (top, 1, top - 1, 3, top - 2, 5)
    yield (1 << 63, top, 0, top, 2, top >> 1)
    x = 2359
    for _ in range(60):
        row = []
        for _ in range(6):
            x = (x * 25173 + 13849) % 65536
            row.append(x)
        yield row


def programs():
    for line in (U64 / "programs.txt").read_text(encoding="utf-8").splitlines():
        name, arity, source, first, digest = line.split("|")
        code = ((U64 / "modules" / source[1:]).read_bytes() if source.startswith("@")
                else (source + "\n").encode())
        yield name, int(arity), code, int(first), digest


def exercise(obj, name, n, first, digest):
    dll = obj.with_suffix(".dll")
    check(not run("nm", "-u", obj).stdout, name)
    run("ld", "-m", "i386pep", "--shared", "--entry", "0", "--export-all-symbols",
        "--no-insert-timestamp", "-o", dll, obj)
    # Call via the Microsoft x64 ABI. Supply exactly n arguments, including
    # the stack slots for parameters 5 and 6 when present.
    handle = ct.WinDLL(str(dll))
    try:
        fn = handle.lean_u64_eval
        fn.argtypes = [ct.c_uint64] * n
        fn.restype = ct.c_uint64
        values = [fn(*row[:n]) for row in vectors()]
        check(values[0] == first, obj, values[0], first)
        actual = "".join(f"{v}\n" for v in values).encode()
        check(hashlib.sha256(actual).hexdigest() == digest, obj, values[:4])
        return values
    finally:
        import _ctypes
        _ctypes.FreeLibrary(handle._handle)


def native(out, work):
    compiler = out / "bin/lean-u64-compile.exe"
    lean = out / "bin/lean.exe"
    count = 0
    for name, n, source, first, digest in programs():
        file = work / "函数.lean"
        file.write_bytes(source)
        asm = run(compiler, file).stdout
        check(asm == run(lean, "--compile-u64", "-", data=source).stdout, name)
        check(b".seh_proc lean_u64_eval" in asm and b".note.GNU-stack" not in asm)
        obj = work / (name + ".o")
        run("as", "--64", "-o", obj, "-", data=asm)
        direct = work / (name + ".native.o")
        raw = run(lean, "--compile-u64-o", "-", "-", data=source).stdout
        check(raw[:2] == b"\x64\x86" and b"lean_u64_eval\0" in raw)
        check(not run(lean, "--compile-u64-o", file, direct).stdout)
        check(direct.read_bytes() == raw, name)
        recovered = run(lean, "--disassemble-u64-o", direct).stdout
        check(recovered == asm == run(lean, "--disassemble-u64-o", "-", data=raw).stdout, name)
        check(run(lean, "--assemble-u64", "-", "-", data=recovered).stdout == raw, name)
        rebuilt = work / (name + ".recovered.o")
        run("as", "--64", "-o", rebuilt, "-", data=recovered)
        check(exercise(obj, name, n, first, digest) == exercise(direct, name, n, first, digest)
              == exercise(rebuilt, name, n, first, digest))
        count += 1
    kept = work / "禁止 覆盖.o"
    kept.write_bytes(b"keep")
    run(lean, "--compile-u64-o", file, kept, status=2)
    check(kept.read_bytes() == b"keep")
    run(lean, "--compile-u64-o", file, status=2)
    run(lean, "--compile-u64-o", file, "-", "-", status=2)
    # Exercise the displacement path past the last signed byte slot.
    big = ("def slots (x : UInt64) : UInt64 := " +
           "".join(f"let y{i} := x + {i}; " for i in range(20)) + "y19\n").encode()
    big_obj = work / "slots.o"
    run(lean, "--compile-u64-o", "-", big_obj, data=big)
    check(run(lean, "--disassemble-u64-o", big_obj).stdout ==
          run(lean, "--compile-u64", "-", data=big).stdout)
    numbers = "".join(str((row[0]+19) % 2**64) + "\n" for row in vectors())
    exercise(big_obj, "slots", 1, 21, hashlib.sha256(numbers.encode()).hexdigest())
    bad = []
    for category in ("bitwise", "control"):
        bad.extend((U64 / (category + "-reject.txt")).read_text(encoding="utf-8").splitlines())
    bad.append((U64 / "unsupported/bit-oversized-sub.lean").read_text(encoding="utf-8"))
    bad.extend(["def winBad : UInt64 := 1 def winLater : UInt64 := missingBody",
                "def winDeep : UInt64 := " + "(" * 5000 + "0" + ")" * 5000])
    for line in bad:
        r = run(lean, "--compile-u64", "-", data=line.encode(), status=1)
        check(not r.stdout and r.stderr, line[:100])
        blocked = work / "bad.o"
        r2 = run(lean, "--compile-u64-o", "-", blocked, data=line.encode(), status=1)
        check(not r2.stdout and r2.stderr == r.stderr and not blocked.exists(), line[:100])
    print(f"Win64 ABI: {count} functions x 64 inputs, GAS, direct COFF and recovered assembly "
          f"matched Lean 4.19.0, {len(bad)} source rejections per backend", flush=True)
    print(run(sys.executable, "-B", U64 / "recover.py", lean, timeout=SUITE_TIMEOUT)
          .stdout.decode().strip(), flush=True)
    print(run(sys.executable, "-B", U64 / "assemble.py", lean, timeout=SUITE_TIMEOUT)
          .stdout.decode().strip(), flush=True)
    p = run(sys.executable, "-B", U64 / "program.py", lean, "--scratch", work, timeout=SUITE_TIMEOUT)
    print(p.stdout.decode().strip(), flush=True)
    p = run(sys.executable, "-B", U64 / "numerals.py", lean, compiler, "--scratch", work, timeout=SUITE_TIMEOUT)
    print(p.stdout.decode().strip(), flush=True)
    p = run(sys.executable, "-B", U64 / "conditions.py", lean, compiler, "--scratch", work, timeout=SUITE_TIMEOUT)
    print(p.stdout.decode().strip(), flush=True)


def mathlib(out, work):
    bin = out / "bin"
    pair, reader, ltar, cat = (bin / ("mathlib-" + name + ".exe")
                               for name in ("pairing", "olean", "ltar", "catalog"))
    check(run(pair, "pair", "3", "4").stdout == b"19\n")
    check(run(pair, "fib", "100").stdout == b"354224848179261915075\n")
    run(bin / "selftest.exe")
    for name, data in fixture(work, "lgz_fixture", ("lgz_v0", "lgz_v1", "lgz_normal")).items():
        dest = work / name
        dest.write_bytes(data)
        s = run(bin / "mathlib-lgz.exe", dest).stdout
        check(hashlib.sha256(s).hexdigest() == {
            "lgz_v0": "359908392999096d8e803d682cc8dade597fec2a9cebd016b0f0ac3a83b4763f",
            "lgz_v1": "e0e3c85c13aeafb1922cf1bef9c928b36306d74909b104f14115f571c6ac260e",
            "lgz_normal": "46e456ccf07d4ad89494f4b777e409c6f9e5e23cb5febdc383255d1d58319d06"
        }[name], name)
    folder = work / "依赖 树"
    target = folder / "CacheTest"
    target.mkdir(parents=True)
    kinds = ["Root", "Left", "Right", "Leaf", "Term", "Term_Cycle"]
    pieces = fixture(work, "olean_graph_fixture", ["graph_" + k.lower() for k in kinds])
    for kind in kinds:
        (target / (kind + ".olean")).write_bytes(pieces["graph_" + kind.lower()])
    names = ["cacheTest" + k for k in kinds[:4]]
    env = dict(os.environ, LEAN_PATH=f"{work / 'empty'};{folder}")
    root = target / "Root.olean"
    check(run(reader, "--recursive", root, *names, env=env).stdout ==
          "".join(f"axiom\t{k}\n" for k in names).encode())
    run(reader, "--recursive", root, "cacheTestMissing", env=env, status=1)
    check(b"True.intro" in run(reader, "--term", target / "Term.olean", "cacheTestTerm").stdout)
    run(reader, "--term", target / "Term_Cycle.olean", "cacheTestTermCycle", status=2)
    data = fixture(work, "ltar_payload_fixture", ["ltar_payload", "ltar_duplicate"])
    archive, bad = work / "样本.ltar", work / "bad.ltar"
    archive.write_bytes(data["ltar_payload"])
    bad.write_bytes(data["ltar_duplicate"])
    dest = work / "恢复 出来"
    run(ltar, "--restore", dest, bad, status=2)
    check(not dest.exists(), "left a partial restore")
    run(ltar, "--restore", dest, archive)
    run(ltar, "--restore", dest, archive, status=2)
    check((dest / "tiny.bin").read_bytes() == run(ltar, "--cat", archive, "tiny.bin").stdout == b"\0\n\xff\\\0")
    tiny = dest / "lib/Tiny.olean"
    check(hashlib.sha256(tiny.read_bytes()).hexdigest() ==
          "c0c49f7bc79f357261bf26c501cd2bc13e7df353749ad4d48300c427f3c9fcd3")
    name = "cacheStageSix"
    term = run(ltar, "--term", archive, name).stdout
    check(b"True.intro" in term and run(reader, "--term", tiny, name).stdout == term)
    idx = work / "本地索引.bin"
    run(cat, "build", idx, archive)
    check(run(cat, "term", idx, name).stdout == term)
    check(run(cat, "lookup", idx, name).stdout ==
          run(ltar, "--lookup", archive, name).stdout.rstrip() + b"\t" + archive.as_posix().encode() + b"\n")
    run(bin / "lean-cache-check.exe", tiny, name, status=1)
    print("Mathlib: pairing, LGZ x3, recursive imports, cyclic term, binary restore, catalog and error paths", flush=True)


def elan(out, work):
    commands = out / "elan"
    manager, proxy = commands / "elan.exe", commands / "lean.exe"
    home = work / "离线 工具链"
    name = "leanprover/lean4:v4.19.0"
    encoded = "leanprover--lean4---v4.19.0"
    env = dict(os.environ, ELAN_HOME=str(home), ELAN_DIST_ARCHIVE_DIR=str(work),
               PATH=str(out / "bin") + ";" + os.environ["SystemRoot"] + r"\System32")
    env.pop("ELAN_TOOLCHAIN", None)
    env.pop("LEAN_SYSROOT", None)

    def call(*args, exe=manager, **kw):
        return run(exe, *args, env=env, cwd=work, **kw)

    check(call("parse", name, exe=commands / "elan-asm-descriptor.exe").stdout ==
          b"remote leanprover/lean4 v4.19.0\n")
    expected = run(out / "bin/lean.exe", "--version").stdout
    check(call(out, "lean", "--version", exe=commands / "elan-asm-run.exe").stdout == expected)
    data = (out / "bin/lean.exe").read_bytes()
    tool = home / "toolchains" / encoded / "bin/lean.exe"
    for suffix, mode in ((".tar", "w"), (".tar.gz", "w:gz")):
        archive = work / (encoded + suffix)
        with tarfile.open(archive, mode, format=tarfile.USTAR_FORMAT) as tar:
            entry = tarfile.TarInfo("lean-4.19.0-windows/bin/lean.exe")
            entry.mode, entry.size = 0o755, len(data)
            tar.addfile(entry, io.BytesIO(data))
        check(expected.strip() in call("toolchain", "install", "4.19.0").stdout)
        check(tool.read_bytes() == data)
        call("default", name)
        check(Path(call("which", "lean").stdout.decode().strip()) == tool)
        check(name.encode() in call("toolchain", "list").stdout)
        check(expected in call("show").stdout)
        check(call("--version", exe=proxy).stdout == expected)
        check(call("run", name, "lean", "--version").stdout == expected)
        for command in ("mathlib-pairing", "mathlib-pairing.exe"):
            check(call("run", name, command, "fib", "10").stdout == b"55\n")
        call("override", "set", name)
        check(name.encode() in call("override", "list").stdout)
        call("override", "unset")
        proof = work / "参数 测试.lean"
        proof.write_bytes(b"theorem arg (p : Prop) (h : p) : p := h\n")
        call("run", name, "lean", proof)
        proof.write_bytes(b"theorem wrong (p q : Prop) (h : p) : q := h\n")
        check(b"type mismatch" in call("run", name, "lean", proof, status=1).stderr)
        call("dump-state", "--no-net")
        call("toolchain", "uninstall", name)
        check(not tool.exists())
        archive.unlink()
    call("-y", "--no-modify-path", "--default-toolchain", "none", exe=commands / "elan-init.exe")
    for item in ("elan", "lean", "leanc", "lake", "leanmake", "leanpkg", "leanchecker"):
        check((home / "bin" / (item + ".exe")).read_bytes() == manager.read_bytes(), item)
    print("Elan: descriptor, offline .tar and .tar.gz, select, proxy, launch, uninstall and isolated init", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "build/windows")
    out = parser.parse_args().out.resolve()
    with tempfile.TemporaryDirectory(prefix="check ", dir=out) as tmp:
        work = Path(tmp)
        print(run(sys.executable, "-B", TESTS / "v5/check.py", out / "bin/mathlib-v5.exe",
                  "--scratch", work, timeout=SUITE_TIMEOUT).stdout.decode().strip(), flush=True)
        print(run(sys.executable, "-B", TESTS / "v5/proofs.py", out / "bin/lean-v5-check.exe",
                  out / "bin/mathlib-v5.exe", "--scratch", work, timeout=SUITE_TIMEOUT).stdout.decode().strip(), flush=True)
        for script in ("library_check.py", "explain.py", "literal.py", "packed.py"):
            result = run(sys.executable, "-B", TESTS / "v5" / script, out / "bin/lean-v5-check.exe",
                         "--scratch", work, timeout=SUITE_TIMEOUT)
            print(result.stdout.decode().strip(), flush=True)
        mathlib(out, work)
        elan(out, work)
        runtime(out)
        portable_object(out, work)
        portable_assembler(out, work)
        print(run(sys.executable, "-B", TESTS / "export/image_check.py", out / "bin/lean-object.exe",
                  out / "bin/lean-assemble.exe", timeout=SUITE_TIMEOUT).stdout.decode().strip(), flush=True)
        print(run(sys.executable, "-B", TESTS / "export/self_image_check.py", out / "bin/lean-object.exe",
                  out / "bin/lean-assemble.exe", "--expect", "--scratch", work,
                  timeout=SUITE_TIMEOUT).stdout.decode().strip(), flush=True)
        print(run(sys.executable, "-B", TESTS / "export/pack_check.py", out / "bin/lean-pack.exe",
                  timeout=SUITE_TIMEOUT).stdout.decode().strip(), flush=True)
        if (out / "LINKS.tsv").is_file():
            print(run(sys.executable, "-B", TESTS / "export/self_link_check.py", out / "bin/lean-link.exe",
                      "--reference", out, "--scratch", work,
                      timeout=SUITE_TIMEOUT).stdout.decode().strip(), flush=True)
        native(out, work)
        frontend(out, work)


if __name__ == "__main__":
    main()
