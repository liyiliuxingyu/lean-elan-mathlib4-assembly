#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check typed locals, target names, field and argument bounds, and create-only outputs."""
import argparse
from pathlib import Path
import subprocess
from cases_body import declaration, frame, parse, require, save, unpack
from inspect_body import inspect


def example(code, n=1, name="l_f", result="v_a", extra=""):
    args=", ".join(f"lean_object* v_{j}" for j in range(n))
    return (f"LEAN_EXPORT lean_object* {name}({args})"+"{\n_start:\n{\nlean_object* v_a;\n"+
            extra+code+"\nreturn "+result+";\n}\n}").encode()


def call(n):
    params=", ".join("v_"+str(i) for i in range(n))
    return example("v_a = l_g("+params+");",n)


def make(n):
    prep="".join(f"lean_ctor_set(v_a, {i}, v_{i});\n" for i in range(n))
    return example(f"v_a = lean_alloc_ctor(243, {n}, 0);\n"+prep,n)


def closure(n):
    prep="".join(f"lean_closure_set(v_a, {i}, v_{i});\n" for i in reversed(range(n)))
    return example(f"v_a = lean_alloc_closure((void*)(lp_example), {n+1}, {n});\n"+prep,n)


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
        q = subprocess.run(argv, cwd=out, stdin=subprocess.DEVNULL, capture_output=True, timeout=200)
        require(q.returncode == status and not q.stdout and bool(q.stderr) == bool(status),
                (index, opt, q.returncode, q.stdout[:63], q.stderr[:138]))
        require(p.read_bytes() == data, "changed source")
        count[bool(status)] += 1
        if status == 0:
            return dest.read_bytes()
        require(dest.read_bytes() == b"keep previous output" if status == 3 else not dest.exists(), index)
    catalog = (inputs/"C000.bin").read_bytes()+(inputs/"C069.bin").read_bytes()
    bodies = list(unpack(catalog))
    require(len(bodies)==512+35356%512,len(bodies))
    for i in (0, 1, 511, 512, len(bodies)-1):
        require(one("pick", catalog, pick=i) == bodies[i], i)
    for i in (len(bodies), 65535):
        one("pick", catalog, 4, i)
    for s in ("", "-1", "1x", "65536", "123456"):
        one("pick", b"", 2, s)
    one("pick", frame(bodies[0])+b"\3", 4, 0)
    one("pick", frame(b"\0"), 4, 0)
    one("pick", frame(bodies[0]), 3, 0)
    plain = call(1)
    once = example("v_a = lean_obj_once(&l_y, &l_y_once, _init_l_y);")
    dec = example("lean_inc(v_0); lean_dec(v_0); v_a = lean_box(0);")
    valid = [call(n) for n in (0,1,3,4,5,6,7,16,17,32)] + [make(i) for i in (0,1,31,32)]
    valid += [closure(n) for n in (0,1,15,16,31)] + [
        example("v_a = lean_box(2147483647);"), example("v_a = lean_unsigned_to_nat(2147483647u);"),
        example("lean_inc_ref_n(v_0, 65536); v_a = lean_ctor_get(v_0, 31);"),
        example("v_a = lean_alloc_closure((void*)(l_f), 1, 0);"),
        example("v_a = lean_apply_16("+", ".join("v_"+str(i) for i in range(17))+");",17),
        example("v_a = lp_point;", name="lp_"+"n"*2044),
        example("v_a = l_"+"d"*2045+";"),
        plain.replace(b"v_0",b"v_"+b"x"*766), plain.replace(b"\n",b"\r\n"),
        plain.ljust(262144,b" "), example("v_a = l_g();",0,extra="".join(f"lean_object* v_arg{i};\n" for i in range(191))),
        declaration(b"l_y")+b"\n"+example("v_a = ((lean_object*)(l_y));"), once, dec]
    batch = b"".join(frame(c) for c in valid)
    for t in ("coff","elf"):
        out1 = one("batch-"+t, batch)
        out2 = one("batch-recover", out1)
        require(out1 == one("batch-assemble", out2) and out2 == one("batch-asm-"+t, batch), t)
        for i,(c,obj,asm) in enumerate(zip(valid, unpack(out1), unpack(out2), strict=True)):
            raw=c[c.index(b"LEAN_EXPORT"):]
            name=raw.split(b"(")[0].split()[-1]
            row=(i,"Test","Test",name.decode(),"-",raw,c,parse(raw,name))
            inspect(row,t=="elf",obj,asm)
        obj=one(t,plain)
        asm=one("recover",obj)
        require(one("assemble",asm)==obj,t)
        one(t,plain,3)
        for b,opt in ((obj,"recover"), (asm,"assemble")):
            one(opt,b+b"\0",4)
            one(opt,b[:-1],4)
            one(opt,b[:12],4)
            one("batch-"+opt,frame(b)+frame(b[:-2]),4)
        for pos in ([0,2,8,12,36,44,52,61,69,78,140,len(obj)-4] if t=="coff"
                    else [0,2,8,40,152,160,216,224,288,344,352,536,560,len(obj)-3]):
            one("recover",obj[:pos]+b"\xff"*4+obj[pos+4:],4)
        for x in (b"rax",b"rsp",b"l_f",b"l_",b"lp_",b"lean_apply_0",b"lean_apply_17",b"lean_apply_01",b"not_a_callback"):
            one("assemble",asm.replace(b"call l_g",b"call "+x),4)
        require(b"call l_g" in asm and b"[rsp+264]" in asm,asm)
        for x in (b"0",b"255",b"257",b"1800",b"2057",b"4096",b"4294967296"):
            one("assemble",asm.replace(b"[rsp+264]",b"[rsp+"+x+b"]"),4)
        raw=one(t,dec)
        require(b"lean_dec_ref_cold" in raw,t)
        one("recover",raw.replace(b"lean_dec_ref_cold",b"lean_dec_ref_faux"),4)
    bad = [b"?",plain+b"\0",plain+plain,plain[:-1],plain+b"\n!",call(33),make(33),closure(32),
           plain.replace(b"l_f",b"l_"),plain.replace(b"l_f",b"lp_"),
           plain.replace(b"l_f",b"l_"+b"q"*2046),plain.replace(b"v_0",b"v_"+b"q"*767),
           plain.replace(b"v_0",b"v_a"),plain.replace(b"l_g",b"l_f"),
           plain.replace(b"v_a =",b"v_0 ="),plain.replace(b"l_g(v_0)",b"l_g(v_unknown)"),
           once.replace(b"&l_y_once",b"&l_n_once"),once.replace(b"_init_l_y",b"_init_l_z"),
           make(2).replace(b"v_a, 1,",b"v_a, 0,"),make(1).replace(b"v_a, 0, v_0",b"v_a, 0, v_a"),
           closure(1).replace(b"closure_set",b"ctor_set"),closure(1).replace(b"), 2, 1",b"), 1, 1"),
           declaration(b"l_x")+b"\n"+plain,declaration(b"l_g")+b"\n"+plain,
           example("v_a = l_g();",0,extra="".join(f"lean_object* v_arg{i};\n" for i in range(192)))]
    bad += [example(x,extra="lean_object* v_b;\n") for x in (
        "v_a = lean_ctor_get(v_0, 32);","v_a = lean_box(2147483648);","v_a = lean_box(4294967296);",
        "v_a = lean_alloc_ctor(244, 0, 0);","v_a = lean_alloc_ctor(1, 2, 0);","v_a = lean_alloc_ctor(1, 0, 4);",
        "v_a = lean_alloc_closure((void*)(l_f), 2, 0);","v_a = lean_alloc_closure((void*)(l_h), 0, 0);",
        "v_a = lean_apply_1(v_0);","v_a = lean_apply_0(v_0);","v_a = lean_apply_17(v_0, v_0);",
        "v_a = l_x(v_b);","v_a = l_x(v_0); v_a = l_x(v_0);","v_a = l_g(v_0); v_b = l_g();",
        "v_a = l_g; v_b = l_g(v_0);","v_a = l_g(); v_b = ((lean_object*)(l_g));",
        "lean_dec(v_0); v_a = l_g(v_0);","lean_inc_n(v_0, 0); v_a = l_g(v_0);",
        "lean_inc_ref_n(v_0, 65537); v_a = l_g(v_0);","v_a = lean_box(0); lean_inc_ref(v_a);",
        "v_b = lean_box(0); lean_dec_ref(v_b); v_a = l_g();",
        "v_b = lean_box(0); v_a = lean_ctor_get(v_b, 0);",
        "v_b = lean_box(0); v_a = lean_apply_1(v_b, v_0);",
        "v_b = lean_alloc_ctor(0, 0, 0); v_a = lean_ctor_get(v_b, 0);",
        "v_b = lean_alloc_closure((void*)(l_g), 2, 0); v_a = lean_ctor_get(v_b, 0);")]
    for i,blob in enumerate(bad):
        one(("coff","elf")[i%2],blob,4)
    for b in (frame(plain)+frame(b"?"),frame(plain)[:-1],frame(plain)+b"\0",frame(b""),
              b"\xff"*4+frame(plain),frame(once)+frame(plain)[:-1]):
        one("batch-elf",b,4)
    one("batch-coff",frame(plain)*513,5)
    one("elf",plain.ljust(262145,b" "),5)
    one("batch-elf",plain.ljust(8388609,b" "),5)
    print("PASS", count[0], "valid invocations and", count[1], "negative cases")


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    for k in ("tool","inputs","out"):
        a.add_argument(k,type=Path)
    run(**vars(a.parse_args()))
