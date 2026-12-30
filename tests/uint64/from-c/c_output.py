#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check an unboxed UInt64 body against Lean, local assembly and an integer model."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
PIN = b"d633083e56e123dccdbeb6ca4e392fa47ad54e5a"
C_HASH = "6b92366e419777869af87d93ebadf04f8fb7664459b1288b6c87669a6072636a"
ARITIES = {"mix": 2, "same": 1, "both": 2, "six": 6, "bitPath": 2, "shifts": 2,
           "quotient": 2, "negative": 1, "literal": 1, "unsigned": 1,
           "triad": 3, "fourArgs": 4, "fiveArgs": 5}
MASK = 2**64 - 1


def require(ok, *details):
    if not ok:
        raise ValueError(details)


def cases():
    special = [0, 1, 2, 3, 7, 15, 31, 32, 63, 64, 65, 127, 128, 255, 256,
               65535, 2**32-1, 2**32, 2**63-1, 2**63, MASK-1, MASK]
    rows = [(7, 2, 3, 4, 5, 6), (2, 3, 5, 7, 11, 13), (0,)*6, (MASK,)*6]
    for i, v in enumerate(special):
        rows.append((v, 0, i, v, MASK, 1))
        rows.append((special[-1-i], v, 0, MASK, i, MASK-v))
    x = 12887
    while len(rows) < 64:
        group = []
        for _ in range(6):
            x = (x*6364136223846793005 + 1442695040888963407) & MASK
            group.append(x)
        rows.append(tuple(group))
    return rows


def model(a, b, c, d, e, f):
    outputs = [(a-b)*3+a, a, (a+b)**2+a, (a+b)*(c-d)+e*f,
               ((~a & b) | (a ^ b)) + MASK, (a << (b % 64)) + (a >> (b % 64)),
               a//b + a%b if b else a, -a, a+MASK, a*10+5, (a+b) ^ c,
               (a-b)*c+d, (a | b)+(c & d)-e]
    return [n & MASK for n in outputs]


def vectors():
    return "".join(" ".join(map(str, model(*row))) + "\n" for row in cases()).encode()


def oracle_source():
    calls = ["toString (" + n + " " + " ".join("abcdef"[:k]) + ")" for n, k in ARITIES.items()]
    prefix = ('import Arith\n\ndef row (a b c d e f : UInt64) : IO Unit :=\n'
              '  IO.println (String.intercalate " " [' + ", ".join(calls) + '])\n'
              '\ndef main : IO Unit := do\n')
    return prefix + "".join("  row " + " ".join(map(str, r)) + "\n" for r in cases())


def cmd(work, env, *args, code=0, data=b""):
    p = subprocess.run(args, input=data, cwd=work, env=env, capture_output=True, timeout=300)
    require(p.returncode == code, args[:6], p.returncode, p.stdout[:180], p.stderr[:480])
    if code == 0:
        require(not p.stderr, args[:6], p.stderr[:200])
    return p


def reference(work, env, source, toolchain, sample):
    official = ["Arith.lean", "Arith.c", "Oracle.lean", "Expected.txt"]
    raw = source.read_bytes().replace(b"\r\n", b"\n")
    (work/"Arith.lean").write_bytes(raw)
    (work/"Oracle.lean").write_bytes(oracle_source().encode())
    if toolchain:
        root = toolchain.resolve(strict=True)
        lean = root / ("bin/lean.exe" if os.name == "nt" else "bin/lean")
        env = dict(env, LEAN_PATH=os.pathsep.join([str(work), str(root/"lib/lean")]),
                   LEAN_SYSROOT=str(root), LEAN_NUM_THREADS="1")
        require(cmd(work, env, lean, "--githash").stdout.strip() == PIN, "wrong Lean version")
        cmd(work, env, lean, "-j1", "-o", "Arith.olean", "-c", "Arith.c", "Arith.lean")
        truth = cmd(work, env, lean, "-j1", "--run", "Oracle.lean").stdout.replace(b"\r\n", b"\n")
        (work/"Expected.txt").write_bytes(truth)
    else:
        for name in ["Arith.lean", "Oracle.lean"]:
            require((sample/name).read_bytes() == (work/name).read_bytes(), name)
        for name in ["Arith.c", "Expected.txt"]:
            shutil.copyfile(sample/name, work/name)
    require(sha256((work/"Arith.c").read_bytes()).hexdigest() == C_HASH, "different generated C")
    require((work/"Expected.txt").read_bytes() == vectors(), "Lean and the integer model disagree")
    return official


def rejections(tool, work, env, raw):
    original = raw.index(b"LEAN_EXPORT uint64_t l_mix(uint64_t v_")
    end = raw.index(b"\n}\n}\n", original) + 5
    front, body, tail = raw[:original], raw[original:end], raw[end:]
    signature = b"LEAN_EXPORT uint64_t l_mix(uint64_t, uint64_t);"
    require(front.count(signature) == 1, "expected one signature")
    out = work/"invalid.exe"
    failures = 0

    def reject(data, name="l_mix"):
        nonlocal failures
        p = cmd(work, env, tool, "--program", name, "-", out, code=1, data=data)
        require(not p.stdout and p.stderr and not out.exists(), name, p.stderr)
        failures += 1

    for name in ("l_missing", "l_mixx", "l_mi", "l_mix___boxed", "l_nested", "l_guarded", "l_const64"):
        reject(raw, name)
    for data in (b"", b"\0", raw[:original], raw[:-2], raw[:end], raw + b"x", b"x"*1048577,
                 raw.replace(b"// Lean compiler output", b"// changed"), raw.replace(b"#include", b"#define"),
                 raw.replace(b"__clang__", b"__OTHER__"), raw.replace(signature, b""),
                 raw.replace(signature, signature+b"\n"+signature),
                 raw.replace(signature, b"LEAN_EXPORT uint64_t l_mix(uint64_t);"),
                 raw.replace(signature, b"LEAN_EXPORT uint64_t l_mix(" + b"uint64_t, "*6 + b"uint64_t);"),
                 raw.replace(signature, b"LEAN_EXPORT uint64_t l_mix(uint64_t, uint8_t);"),
                 front+body+body+tail, front+b"/*\n"+body+b"*/\n"+tail,
                 front+b" #if 0\n"+body+b"#endif\n"+tail, front+b"\\\n"+body+tail):
        reject(data)
    for old, new in [
            (b"uint64_t v_y_2_", b"uint32_t v_y_2_"), (b"uint64_t v_y_2_", b"uint64_t v_x_1_"),
            (b", uint64_t v_y_2_", b""), (b"v_y_2_){", b"v_y_2_, uint64_t v_z_3_){"),
            (b"_start:", b"bad:"), (b"v_x_1_", b"v_" + b"x"*125 + b"_"),
            (b"uint64_t v___x_3_;", b""), (b"uint64_t v___x_3_;", b"uint64_t v_x_1_;"),
            (b"v___x_3_ =", b"v_x_1_ ="), (b"v___x_4_ =", b"v___x_3_ ="),
            (b"v___x_4_ = 3ULL;", b""), (b"v___x_4_ = 3ULL;", b"v___x_4_ = v_x_1_;"),
            (b"v___x_4_ = 3ULL;", b"v___x_4_ = 3ULL; v___x_4_ = 4ULL;"),
            (b"v_x_1_, v_y_2_", b"v_x_1_, v___x_3_"), (b"v_x_1_, v_y_2_", b"v_x_1_, v___x_4_"),
            (b"lean_uint64_sub", b"lean_uint64_sub_extra"), (b"lean_uint64_add", b"lean_uint64_neg"),
            (b"lean_uint64_mul", b"other"), (b"v_x_1_, v_y_2_", b"v_x_1_"),
            (b"3ULL", b"03ULL"), (b"3ULL", b"-3ULL"), (b"3ULL", b"3UL"), (b"3ULL", b"3ull"),
            (b"3ULL", b"18446744073709551616ULL"), (b"3ULL", b"184467440737095516150ULL"),
            (b"3ULL", b"0xffULL"), (b"3ULL", b"3\0ULL"), (b"3ULL", b"3ULL+1ULL"),
            (b"3ULL", b"3\\\nULL"), (b"3ULL", b"30\rULL"),
            (b"return v___x_6_;", b"return v_unknown_;"), (b"return v___x_6_;", b"return 0ULL;"),
            (b"return v___x_6_;", b"return v___x_6_; v_x_1_ = 3ULL;"),
            (b"return v___x_6_;", b""), (b"\n}\n}\n", b"\n}\n}}\n"),
            (b"uint64_t v___x_6_;", b"uint64_t v___x_6_; uint64_t v_unused_;")]:
        require(old in body, old)
        reject(front + body.replace(old, new, 1) + tail)
    for args in [(), ("--bad", "l_mix", "-"), ("--asm", "x", "-"), ("--asm", "l_", "-"),
                 ("--asm", "l_?", "-"), ("--asm", "l_"+"a"*126, "-"), ("--object", "l_mix", "-"),
                 ("--asm", "l_mix", "-", out), ("--program", "l_mix", "-", out, "extra"),
                 ("--object", "l_mix", "missing.c", out)]:
        bad = cmd(work, env, tool, *args, code=2, data=raw)
        require(bad.stderr and not bad.stdout and not out.exists(), args)
        failures += 1
    out.write_bytes(b"keep")
    for mode in ("--object", "--program"):
        bad = cmd(work, env, tool, mode, "l_mix", "-", out, code=2, data=raw)
        require(out.read_bytes() == b"keep" and not bad.stdout and bad.stderr, "overwrite")
        failures += 1

    def chain(n):
        names = [b"v_%d_" % (i+1) for i in range(n)]
        temp = b"".join(b"uint64_t "+k+b"; " for k in names)
        for i, k in enumerate(names):
            arg = names[i-1] if i else b"v_x_1_"
            temp += k+b" = lean_uint64_add("+arg+b", v_y_2_);\n"
        return front+body.split(b"_start:")[0]+b"_start:\n{\n"+temp+b"return "+names[-1]+b";\n}\n}\n"+tail

    chain_exe = work/"many.exe"
    cmd(work, env, tool, "--program", "l_mix", "-", chain_exe, data=chain(512))
    require(cmd(work, env, chain_exe, "1", "3").stdout.strip() == b"1537", "large stack displacement")
    out = work/"too_many.exe"
    reject(chain(513))
    return failures


def exercise(tool, existing, work, env, count):
    c = work/"Arith.c"
    raw = c.read_bytes()
    require(b"--program" in cmd(work, env, tool, "--help").stdout, "missing help")
    rejected = rejections(tool, work, env, raw)
    print(f"PASS - {rejected} negative checks and a 512-assignment body", flush=True)
    lines = (work/"Arith.lean").read_text("utf-8").splitlines()
    answers = [row.split() for row in (work/"Expected.txt").read_bytes().splitlines()]
    for column, (name, arity) in enumerate(ARITIES.items()):
        loc = work / ("compiled " + name)
        loc.mkdir()
        sym = "l_" + name
        asm = cmd(loc, env, tool, "--asm", sym, c).stdout
        require(asm.startswith(b".intel_syntax noprefix\n"), sym)
        (loc/"Code.s").write_bytes(asm)
        obj = loc/"Direct.o"
        binary = loc/"Run.exe"
        cmd(loc, env, tool, "--object", sym, c, obj)
        cmd(loc, env, tool, "--program", sym, c, binary)
        require(cmd(loc, env, existing, "--disassemble-u64-o", obj).stdout == asm, sym, "disassembly")
        cmd(loc, env, existing, "--assemble-u64", "Code.s", "Rebuilt.o")
        require(obj.read_bytes() == (loc/"Rebuilt.o").read_bytes(), sym, "reassembly")
        cmd(loc, env, existing, "--link-u64-o", "Rebuilt.o", "Linked.exe")
        require(binary.read_bytes() == (loc/"Linked.exe").read_bytes(), sym, "link")
        original, = [s for s in lines if s.startswith("def "+name+" ")]
        direct = loc/"Original.exe"
        cmd(loc, env, existing, "--compile-u64-exe", "-", direct, data=(original+"\n").encode())
        if not column:
            for form in [raw, raw.replace(b"\n", b"\r\n"), b"\xef\xbb\xbf"+raw]:
                require(cmd(loc, env, tool, "--asm", sym, "-", data=form).stdout == asm, "text pipe")
                for mode, want in [("--object", obj), ("--program", binary)]:
                    require(cmd(loc, env, tool, mode, sym, "-", "-", data=form).stdout == want.read_bytes(),
                            "binary pipe", mode)
            edited = raw.replace(b"v___x_4_ = 3ULL;", b"v___x_4_ = 5ULL;", 1)
            cmd(loc, env, tool, "--program", sym, "-", "Edited.exe", data=edited)
            require(cmd(loc, env, loc/"Edited.exe", "7", "2").stdout.strip() == b"32", "edit")
        for i, inputs in enumerate(cases()[:count]):
            params = list(map(str, inputs[:arity]))
            for program in (direct, binary):
                v = cmd(loc, env, program, *params).stdout.strip()
                require(v == answers[i][column], name, program.name, params, v, answers[i][column])
        print(sym, arity, count, "results matched", sha256(obj.read_bytes()).hexdigest(), flush=True)
    print("PASS -", len(ARITIES)*count, "inputs on both paths, each object and executable rebuilt")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", type=Path, help="native lean-c-u64")
    parser.add_argument("lean", type=Path, help="existing assembly lean driver")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--toolchain", type=Path, help="official Lean 4.39 copy")
    group.add_argument("--sample", type=Path, help="reference exported by an earlier run")
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--export", type=Path, help="new offline sample folder")
    parser.add_argument("--quick", action="store_true", help="run four argument sets per export")
    a = parser.parse_args()
    scratch = a.scratch.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="body tests ", dir=scratch) as tmp:
        work = Path(tmp)
        env = dict(os.environ, HOME=tmp, USERPROFILE=tmp, ELAN_HOME=str(work/"unused"),
                   TMP=tmp, TEMP=tmp, TMPDIR=tmp, LEAN_PATH="", LEAN_SRC_PATH="", LEAN_SYSROOT="")
        files = reference(work, env, HERE/"Arith.lean", a.toolchain, a.sample)
        env["PATH"] = ""
        exercise(a.tool.resolve(strict=True), a.lean.resolve(strict=True), work, env, 4 if a.quick else 64)
        if a.export:
            a.export.mkdir()
            for f in files:
                shutil.copyfile(work/f, a.export/f)
