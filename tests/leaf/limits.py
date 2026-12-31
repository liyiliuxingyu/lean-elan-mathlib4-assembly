#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Boundary and rejection tests. Scratch is new and all failed outputs must remain absent."""
import argparse
from pathlib import Path
import subprocess
from cases import parse, unpack, frame, save
from verify import require, inspect_object


def define(name, args, body):
    params = ", ".join("lean_object* "+p for p in args)
    return ("LEAN_EXPORT lean_object* "+name+"("+params+"){\n_start:\n{\n"+body+"\n}\n}").encode()


def chain(depth, slot=254, arg=63, n=64):
    names = ["v_"+str(i) for i in range(n)]
    lines = [f"lean_object* v_t{i};" for i in range(depth)]
    current = names[arg]
    for i in range(depth):
        lines.append(f"v_t{i} = lean_ctor_get({current}, {slot});")
        current = f"v_t{i}"
    lines.extend([f"lean_inc_ref({current});", f"return {current};"])
    return define("lp_"+"a"*2044, names, "\n".join(lines))


def run(tool, inputs, out):
    tool = tool.resolve(strict=True)
    out = out.resolve()
    out.mkdir(parents=True)
    count = [0, 0]
    def one(opt, data, status=0, pick=None):
        index = sum(count)
        p = out / f"Source{index}"
        dest = out / f"Output{index}"
        save(p, data)
        if status == 3:
            save(dest, b"keep previous output")
        argv = [tool, "--"+opt] + ([] if pick is None else [str(pick)]) + [p, dest]
        q = subprocess.run(argv, cwd=out, stdin=subprocess.DEVNULL, capture_output=True, timeout=45)
        require(q.returncode == status and not q.stdout and bool(q.stderr) == bool(status),
                (index, opt, q.returncode, q.stdout[:63], q.stderr[:138]))
        require(p.read_bytes() == data, "changed source")
        count[bool(status)] += 1
        if status == 0:
            return dest.read_bytes()
        require(dest.read_bytes() == b"keep previous output" if status == 3 else not dest.exists(), index)
    catalog = b"".join(p.read_bytes() for p in sorted(inputs.glob("C*.batch")))
    bodies = list(unpack(catalog))
    require(len(bodies) == 17556, len(bodies))
    for i in (0, 1, 511, 512, 8431, len(bodies)-1):
        require(one("pick", catalog, pick=i) == bodies[i], i)
    for i in (len(bodies), 65535):
        one("pick", catalog, 4, i)
    for s in ("", "-1", "1x", "65536", "123456"):
        one("pick", b"", 2, s)
    one("pick", frame(bodies[0])+b"\3", 4, 0)
    one("pick", frame(b"\0"), 4, 0)
    one("pick", frame(bodies[0]), 3, 0)
    plain = define("l_f", ["v_a"], "return v_a;")
    f = define("l_arg123", ["v_p", "v_q"], "lean_inc(v_q); return v_q;")
    v = "v_"+"w"*766
    long = define("l_arg1234", [v], "return "+v+";")
    const = define("l_box", [], "lean_object* v_f; v_f = lean_box(2147483647); return v_f;")
    projected = chain(2, 0, 0, 2)
    goods = [plain, f, long, const, projected, chain(32), chain(1, 14, 15, 16), chain(1, 15, 6, 7),
             chain(1, 23, 5, 6), plain.replace(b"\n", b"\r\n"), b" "*(65536-len(plain))+plain]
    batch = b"".join(map(frame, goods))
    for target in ["coff", "elf"]:
        objects = one("batch-"+target, batch)
        sources = one("batch-recover", objects)
        require(sources == one("batch-asm-"+target, batch), target)
        require(objects == one("batch-assemble", sources), target)
        for body, obj in zip(goods, unpack(objects), strict=True):
            inspect_object(obj, parse(body), target == "elf")
        o = list(unpack(objects))[4]
        s = list(unpack(sources))[4]
        for item in (o[:-1], o+b"\0", o[:28], b"\0"*len(o), o[:3]+bytes([o[3]^1])+o[4:]):
            one("recover", item, 4)
        seq = [8, 20, 36, 40, 56, 60, 61] if target == "coff" else [16, 20, 60, 160, 288, 488, 560]
        for k in seq:
            one("recover", o[:k]+bytes([o[k]^0x80])+o[k+1:], 4)
        for bad in [s[:-1], s+b"ret\n", s.replace(b"ret\n", b"nop\n", 1),
                    s.replace(b"lock sub", b"sub", 1), s.replace(b"+8]", b"+7]", 1),
                    s.replace(b"lp_a", b"lp_z", 1), s.replace(b".text", b".data", 1)]:
            require(bad != s, "mutation not applied")
            one("assemble", bad, 4)
        one(target, plain, 3)
    wrong = [b"", b"not C", plain+b"\0", plain*2, plain+b";", b"/*text*/"+plain,
             plain.replace(b"return ", b"return"), plain.replace(b"return ", b"goto done; return "),
             plain.replace(b"v_a;", b"v_b;"), plain.replace(b"l_f", b"l_"),
             plain.replace(b"LEAN_EXPORT", b"LEAN_EXPORTX"), plain.replace(b"lean_object*", b"uint64_t", 1),
             f.replace(b"v_p,", b"v_q,"), f.replace(b"return v_q", b"return v_p"),
             f.replace(b"lean_inc(", b"lean_dec("), f.replace(b"lean_inc(", b"lean_inc((void*)"),
             long.replace(v.encode(), (v+"x").encode()), const.replace(b"2147483647", b"2147483648"),
             const.replace(b"2147483647", b"4294967296"), const.replace(b"2147483647", b"01"),
             const.replace(b"2147483647", b"-1"), const.replace(b"2147483647", b"0x2"),
             chain(33), chain(32, 255), chain(1, n=65), chain(1).replace(b"lp_a", b"lp_ba"),
             projected.replace(b"v_t0 =", b"v_t1 ="),
             projected.replace(b"lean_ctor_get(v_0,", b"lean_ctor_get(v_t0,"),
             projected.replace(b"lean_ctor_get(v_t0,", b"lean_ctor_get(v_0,"),
             projected.replace(b"lean_inc_ref(v_t1);", b""),
             projected.replace(b"return v_t1", b"return v_1"), projected.replace(b"v_t1;", b"v_0;", 1)]
    for bad in wrong:
        require(parse(bad) is None, bad[:128])
        one("coff", bad, 4)
    for bad in (frame(f)+frame(b"?"), frame(f)[:-1], frame(f)+b"\0", frame(b""),
                b"\xff"*4+frame(f), frame(f)+frame(plain)[:-1]):
        one("batch-elf", bad, 4)
    one("batch-coff", frame(f)*513, 5)
    one("elf", plain.ljust(65537, b" "), 5)
    one("batch-elf", plain.ljust(4194305, b" "), 5)
    print("PASS", count[0], "valid invocations and", count[1], "negative cases")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    for item in ["tool", "inputs", "out"]:
        a.add_argument(item, type=Path)
    run(**vars(a.parse_args()))
