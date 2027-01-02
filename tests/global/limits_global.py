#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independent edge cases, rejection tests and non-overwrite checks."""
import argparse
from pathlib import Path
import subprocess
from verify_global import check
from cases_global import save, require, frame, unpack, decl


def example(k, f="l_f", x="l_y", n=1):
    args = ", ".join(f"lean_object* v_{i}" for i in range(n))
    start = decl(x.encode())+b"\n" if k == "value" else b""
    expr = {"once": f"lean_obj_once(&{x}, &{x}_once, _init_{x})", "load": x,
            "cast": f"((lean_object*)({x}))", "value": f"((lean_object*)({x}))"}[k]
    body = (f"LEAN_EXPORT lean_object* {f}({args})" + "{\n_start:\n{\nlean_object* v_a;\n"
            + f"v_a = {expr};\nreturn v_a;\n" + "}\n}").encode()
    return start+body, (f, "load" if k == "cast" else k, x)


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
    catalog = (inputs/"C000.bin").read_bytes()+(inputs/"C029.bin").read_bytes()
    bodies = list(unpack(catalog))
    require(len(bodies)==512+15011%512,len(bodies))
    for i in (0, 1, 511, 512, len(bodies)-1):
        require(one("pick", catalog, pick=i) == bodies[i], i)
    for i in (len(bodies), 65535):
        one("pick", catalog, 4, i)
    for s in ("", "-1", "1x", "65536", "123456"):
        one("pick", b"", 2, s)
    one("pick", frame(bodies[0])+b"\3", 4, 0)
    one("pick", frame(b"\0"), 4, 0)
    one("pick", frame(bodies[0]), 3, 0)
    valid = [example(k, "lp_"+"b"*(size-3), "l_"+"x"*(length-2), argc)
             for k in ("load","cast","value","once")
             for size, length, argc in ((4,3,0), (8,8,1), (9,9,5), (27,10,7), (2047,1023,64))]
    plain, plan = example("load")
    once = example("once")[0]
    val = example("value")[0]
    valid.extend([(plain, plan), (plain.replace(b"\n", b"\r\n"), plan),
                  (plain.replace(b"v_0", b"v_"+b"q"*766), plan), (plain.ljust(65536,b" "), plan),
                  example("once", "lp_b", "lp_c"), example("value", "l_x", "l_y_value")])
    batch = b"".join(frame(c) for c, plan in valid)
    for t in ("coff","elf"):
        out1 = one("batch-"+t, batch)
        out2 = one("batch-recover", out1)
        require(out1 == one("batch-assemble", out2) and out2 == one("batch-asm-"+t, batch), t)
        for (_,plan), obj, asm in zip(valid, unpack(out1), unpack(out2), strict=True):
            check(plan, t == "elf", obj, asm)
        for k in ("load","once","value"):
            c, plan = example(k)
            obj = one(t,c)
            asm = one("recover", obj)
            check(plan, t=="elf", obj, asm)
            require(one("assemble",asm) == obj, t)
            one(t, c, 3)
            for b, opt in ((obj,"recover"), (asm,"assemble")):
                one(opt, b+b"\0", 4)
                one(opt, b[:-1], 4)
                one(opt, b[:12], 4)
                one("batch-"+opt, frame(b)+frame(b[:-2]), 4)
            for pos in ([0,2,8,12,36,44,52,61,69,78,len(obj)-4] if t=="coff"
                        else [0,2,8,40,160,216,288,344,352,536,560,721,728,len(obj)-3]):
                one("recover", obj[:pos]+b"\xff"*4+obj[pos+4:], 4)
            for pos in (0,2,8,33,len(asm)//2,len(asm)-1):
                one("assemble", asm[:pos]+b"\0"+asm[pos+1:], 4)
        one("assemble", one("asm-"+t,once).replace(b"_once]", b"_xxxx]"), 4)
        one("assemble", one("asm-"+t,val).replace(b"l_y_value", b"l__value"), 4)
    bad = [plain+b"\n?", plain[:-1], plain+b"\0", plain+plain, b"?",
           example("load","l_")[0], example("load","lp_")[0], example("load","l_y")[0],
           example("value","l_y_value")[0], example("once","l_y_once")[0],
           example("value","l_y")[0], example("once","l_y")[0],
           example("once","lp_"+"b"*2045)[0], example("value",x="l_"+"a"*1022)[0],
           example("load",n=65)[0], example("load",n=2)[0].replace(b"v_1",b"v_0"),
           plain.replace(b"v_0",b"v_a"), plain.replace(b"v_0",b"v_"+b"z"*767),
           plain.replace(b"v_a =",b"v_0 ="), plain.replace(b"return v_a",b"return v_0"),
           plain.replace(b"v_a =",b"lean_inc(v_0); v_a ="), plain.replace(b"l_y",b"l_g()"),
           plain.replace(b"l_y",b"lp_"), plain.replace(b"l_y",b"*l_p"), plain.replace(b"l_y",b"xyz"),
           val.replace(b"l_y_value",b"l_y_values"), val.replace(b"l_y_value",b"l_z_value"),
           val.replace(b"(l_y)",b"(l_z)"), val.replace(b"(l_y)",b"(l_y_value)"),
           val.replace(b"const ",b"",1), val.replace(b"&l_y_value",b"l_y_value"),
           val.split(b"\n",1)[0]+b"\n"+plain, val.split(b"\n",1)[0]+b"\n"+once,
           once.replace(b"&l_y,",b"l_y,"), once.replace(b"&l_y_once",b"&l_x_once"),
           once.replace(b"l_y_once",b"l_y_onca"), once.replace(b"_init_",b"_quit_"),
           once.replace(b"_init_l_y",b"_init_l_x"), once.replace(b"_init_l_y",b"_init_l_yy"),
           once.replace(b"lean_obj_once",b"lean_obj_once_cold"), once.replace(b"lean_obj_once",b"lean_uint8_once")]
    for b in bad:
        one("coff", b, 4)
    for b in (frame(plain)+frame(b"?"),frame(plain)[:-1],frame(plain)+b"\0", frame(b""),
              b"\xff"*4+frame(plain),frame(once)+frame(val)[:-1]):
        one("batch-elf", b, 4)
    one("batch-coff", frame(plain)*513, 5)
    one("elf", plain.ljust(65537,b" "), 5)
    one("batch-elf", plain.ljust(4194305,b" "), 5)
    print("PASS", count[0], "valid invocations and", count[1], "negative cases")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    for item in ["tool", "inputs", "out"]:
        a.add_argument(item, type=Path)
    run(**vars(a.parse_args()))
