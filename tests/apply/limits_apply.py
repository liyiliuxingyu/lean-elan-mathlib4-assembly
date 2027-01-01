#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Boundary and rejection tests. Scratch is new and all failed outputs must remain absent."""
import argparse
from pathlib import Path
import subprocess
from verify_apply import check, recipe
from cases_apply import parse, save, require, frame, unpack


def define(name, args, body):
    params = ", ".join("lean_object* "+p for p in args)
    return ("LEAN_EXPORT lean_object* "+name+"("+params+"){\n_start:\n{\n"+body+"\n}\n}").encode()


def example(n=2, arity=1, name="l_local"):
    args = [f"v_{i}" for i in range(n)]
    values = ", ".join(args[::-1][:arity+1])
    return define(name, args, f"lean_object* v_r; v_r = lean_apply_{arity}({values}); return v_r;")


def boxed(count):
    items = [f"v_x{i}" for i in range(count)]
    body = "".join(f"lean_object* {k};" for k in items)+"lean_object* v_r;"
    body += "".join(f"{k} = lean_box(255);" for k in items)
    body += "v_r = lean_apply_1(v_f, v_x0); return v_r;"
    return define("l_B",["v_f"],body)


def chain(last):
    items = [f"v_x{i}" for i in range(5)]
    body = "lean_object* v_b; "+"".join(f"lean_object* {k};" for k in items)
    body += "v_b = lean_box(5);"
    prev = "v_f"
    for i,k in enumerate(items):
        n = last if i == 4 else 15
        body += f"{k} = lean_apply_{n}({prev}" + ",v_b"*n + ");"
        prev = k
    return define("l_C",["v_f"],body+f"return {prev};")


def deep(holds):
    return define("l_D",["v_f","v_a"],"lean_object* v_r; "+"lean_inc(v_a);"*holds+
                  "v_r=lean_apply_1(v_f,v_a); return v_r;")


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
    catalog = (inputs/"C000.batch").read_bytes()+(inputs/"C018.batch").read_bytes()
    bodies = list(unpack(catalog))
    require(len(bodies)==512+9663%512,len(bodies))
    for i in (0, 1, 511, 512, len(bodies)-1):
        require(one("pick", catalog, pick=i) == bodies[i], i)
    for i in (len(bodies), 65535):
        one("pick", catalog, 4, i)
    for s in ("", "-1", "1x", "65536", "123456"):
        one("pick", b"", 2, s)
    one("pick", frame(bodies[0])+b"\3", 4, 0)
    one("pick", frame(b"\0"), 4, 0)
    one("pick", frame(bodies[0]), 3, 0)
    plain = example()
    long = plain.replace(b"v_0",b"v_"+b"w"*766)
    wide = example(32,16,"lp_"+"a"*2044)
    project = define("lp_abc123",["v_o","v_f","v_g"],
        """lean_object* v_a; lean_object* v_b; lean_object* v_c;
        v_a = lean_ctor_get(v_o,254); lean_inc(v_a); lean_dec_ref(v_o);
        v_b = lean_apply_1(v_f,v_a); v_c = lean_apply_2(v_g,v_b,lean_box(255)); return v_c;""")
    nested = define("l_N",["v_o","v_f"],
        """lean_object* v_a; lean_object* v_b; lean_object* v_c;
        v_a = lean_ctor_get(v_o,1); v_b = lean_ctor_get(v_a,0);
        lean_inc_ref(v_b); lean_dec(v_o); v_c = lean_apply_1(v_f,v_b); return v_c;""")
    goods = [plain,long,wide,chain(15),project,boxed(31),deep(46),nested,
             plain.replace(b"\n",b"\r\n"),plain.ljust(65536,b" "),
             plain.replace(b"v_r =",b"lean_inc(v_0); lean_dec(v_0); v_r ="),
             project.replace(b"lean_box(255)",b"lean_box(0)")]
    goods.extend(example(32,n) for n in range(1,17))
    goods.extend(example(name="l_"+"a"*(n-2)) for n in (3,7,8,9,17,2047))
    require(all(parse(c) for c in goods),"positive test syntax")
    batch=b"".join(map(frame,goods))
    for target in ["coff","elf"]:
        elf=target=="elf"
        objects=one("batch-"+target,batch)
        sources=one("batch-recover",objects)
        require(sources==one("batch-asm-"+target,batch),target)
        require(objects==one("batch-assemble",sources),target)
        for body,obj,asm in zip(goods,unpack(objects),unpack(sources),strict=True):
            check(parse(body),elf,obj,asm)
        o=list(unpack(objects))[4]
        s=list(unpack(sources))[4]
        code,refs=recipe(parse(project),elf)
        base=1088 if elf else 140
        end=base+len(code)
        seq=[0,3,4,8,16,20,36,56,60,base,base+1,base+3,base+4,base+25,
             base+refs[0][0]-1,base+refs[0][0],base+refs[1][0],end-1,len(o)-1]
        if elf:
            rela=(end+7)&-8
            seq.extend([144,152,160,208,224,228,232,248,280,312,328,368,448,490,512,536,
                        540,542,552,560,566,584,608,672,992,rela,rela+8,rela+12,rela+16,rela+32])
        else:
            seq.extend([24,40,44,52,54,61,76,80,96,104,116,124,136,end,end+4,end+6,
                        end+8,end+12,end+16,end+20,end+24,end+28,end+34,end+38])
            pdata=end+20+len(refs)*10
            sym=pdata+30
            seq.extend([pdata,pdata+4,pdata+8,pdata+12,pdata+24,sym+4,sym+12,sym+16,
                        sym+22,sym+34,sym+36,sym+48,sym+52,sym+70,sym+72])
        for off in sorted(set(seq)):
            one("recover",o[:off]+bytes([o[off]^0x80])+o[off+1:],4)
        for item in (o[:-1],o+b"\0",o[:28],b"\0"*len(o),o[base:end],o[:end]):
            one("recover",item,4)
        for bad in [s[:-1],s.replace(b"+256]",b"+264]",1),
                    s.replace(b"0x90000000",b"0x80000000",1),
                    s.replace(b"rax+2040]",b"rax+2048]",1),
                    s.replace(b"lean_apply_2",b"lean_apply_3",1),
                    s.replace(b"lean_apply_1",b"lean_dec_ref_cold",1),
                    s.replace(b"lean_dec_ref_cold",b"l_wrong",1),
                    s.replace(b"+512]",b"+513]",1),s.replace(b"lp_abc123",b"lp_zbc123",1),
                    s.replace(b".text",b".data",1),s.replace(b"568",b"544",1),
                    s.replace(b"jle 1f",b"jl 1f",1),s.replace(b"jnz 2f",b"jz 2f",1),
                    s.replace(b"lock sub",b"sub",1),s+b"ret\n",s.replace(b"ret\n",b"nop\n",1),
                    s.replace(b".size" if elf else b".seh_endproc",b".bogus")]:
            require(bad!=s,"mutation not applied")
            one("assemble",bad,4)
        if elf:
            one("recover",o[:152]+int(704).to_bytes(8,"little")+o[160:],4)
        one("batch-assemble",frame(s)+frame(s[:-1]),4)
        one("batch-recover",frame(o)+frame(o+b"\0"),4)
        one(target,plain,3)
    wrong = [b"",b"bad",plain[:-1],plain+b"?",plain+b"\0",
             plain.replace(b"LEAN_EXPORT",b"static"),plain.replace(b"_start:",b"start:"),
             plain.replace(b"lean_object",b"uint64_t",1),plain.replace(b"l_local",b"lean_apply_1"),
             plain.replace(b"v_0",b"v_1"),plain.replace(b"v_0",b"v_r"),
             plain.replace(b"lean_apply_1",b"lean_apply_0"),
             plain.replace(b"lean_apply_1",b"lean_apply_01"),
             plain.replace(b"lean_apply_1",b"lean_apply_2"),
             plain.replace(b"v_1, v_0",b"v_1, v_1"),
             plain.replace(b"v_1, v_0",b"v_1, v_2"),
             plain.replace(b"v_1, v_0",b"v_r, v_0"),
             plain.replace(b"v_1, v_0",b"v_1, v_0, v_0"),
             plain.replace(b"v_1, v_0",b"lean_box(1), v_0"),
             plain.replace(b"v_r =",b"lean_dec(v_1); v_r ="),
             plain.replace(b"v_r =",b"lean_dec_ref(v_0); v_r ="),
             plain.replace(b"return v_r",b"return v_0"),
             plain.replace(b"return v_r",b"lean_dec(v_r); return v_r"),
             plain.replace(b"return v_r",b"v_r = lean_box(0); return v_r"),
             plain.replace(b"v_r =",b"lean_object* v_unused; v_r ="),
             plain.replace(b"v_r =",b"v_0 ="),plain.replace(b"v_r =",b"v_missing ="),
             define("l_x",["v_0"],"return v_0;"),
             project.replace(b"lean_inc(v_a);",b""),
             project.replace(b"lean_inc(v_a); lean_dec_ref(v_o);",b"lean_dec_ref(v_o); lean_inc(v_a);"),
             project.replace(b",254",b",255"),project.replace(b",254",b",4294967296"),
             project.replace(b"lean_box(255)",b"lean_box(256)"),
             project.replace(b"lean_box(255)",b"lean_box(00)"),
             project.replace(b"lean_box(255)",b"lean_box(-1)"),
             nested.replace(b"lean_inc_ref(v_b);",b"lean_inc_ref(v_a);"),
             nested.replace(b"lean_inc_ref(v_b); lean_dec(v_o);",b"lean_dec(v_o); lean_inc_ref(v_b);"),
             boxed(1).replace(b"v_r =",b"lean_inc_ref(v_x0); v_r ="),
             boxed(1).replace(b"v_r =",b"lean_dec_ref(v_x0); v_r ="),
             boxed(1).replace(b"v_f, v_x0",b"v_x0, v_f"),
             chain(16),deep(47),boxed(32),example(33),example(32,17),
             long.replace(b"v_w",b"v_ww"),wide.replace(b"lp_",b"lp_a")]
    for bad in wrong:
        require(parse(bad) is None,bad[:128])
        one("coff",bad,4)
    for bad in (frame(plain)+frame(b"?"),frame(plain)[:-1],frame(plain)+b"\0",
                frame(b""),b"\xff"*4+frame(plain),frame(plain)+frame(wide)[:-1]):
        one("batch-elf",bad,4)
    one("batch-coff",frame(plain)*513,5)
    one("batch-asm-coff",frame(deep(46).replace(b"l_D",b"l_"+b"x"*2045))*512,5)
    one("elf",plain.ljust(65537,b" "),5)
    one("batch-elf",plain.ljust(4194305,b" "),5)
    print("PASS",count[0],"valid invocations and",count[1],"negative cases")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    for item in ["tool", "inputs", "out"]:
        a.add_argument(item, type=Path)
    run(**vars(a.parse_args()))
