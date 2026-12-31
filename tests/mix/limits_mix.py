#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Boundary and rejection tests. Scratch is new and all failed outputs must remain absent."""
import argparse
from pathlib import Path
import subprocess
from verify_mix import check, recipe
from cases_mix import parse, save, require, frame
from cases_call import unpack


def define(name, args, body):
    params = ", ".join("lean_object* "+p for p in args)
    return ("LEAN_EXPORT lean_object* "+name+"("+params+"){\n_start:\n{\n"+body+"\n}\n}").encode()



def parse_call(data):
    return parse(data.decode("ascii"))


def example(n=4, name="l_local", target="lp_dest", repeat=0, heap=0):
    # Each register or stack input produces one distinct local slot.
    args = ["v_"+str(i) for i in range(n)]
    locals_ = ["v_new"+str(i) for i in range(n)]
    domains = [("uint8_t","lean_unbox"),("uint16_t","lean_unbox"),
               ("uint32_t","lean_unbox_uint32"),("uint64_t","lean_unbox_uint64"),
               ("size_t","lean_unbox_usize")]
    types = [domains[3 if heap else j%5] for j in range(n)]
    lines = [f"{t[0]} {v};" for v,t in zip(locals_,types)]
    lines += ["uint8_t v_res;", "lean_object* v_result;"]
    after = []
    for v,a,t in zip(locals_,args,types):
        lines.append(f"{v} = {t[1]}({a});")
        if t[1]!="lean_unbox":
            lines.append(("lean_dec_ref" if heap else "lean_dec")+f"({a});")
        else:
            after.append("lean_dec("+a+");")
    slots = [locals_[-1]]*repeat if repeat else reversed(locals_)
    lines.append("v_res = "+target+"("+", ".join(slots)+");")
    lines += after + ["v_result = lean_box(v_res);","return v_result;"]
    return define(name,args,"\n".join(lines))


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
    catalog = (inputs/"C000.batch").read_bytes()+(inputs/"C111.batch").read_bytes()
    bodies = list(unpack(catalog))
    require(len(bodies)==512+57250%512,len(bodies))
    for i in (0, 1, 511, 512, len(bodies)-1):
        require(one("pick", catalog, pick=i) == bodies[i], i)
    for i in (len(bodies), 65535):
        one("pick", catalog, 4, i)
    for s in ("", "-1", "1x", "65536", "123456"):
        one("pick", b"", 2, s)
    one("pick", frame(bodies[0])+b"\3", 4, 0)
    one("pick", frame(b"\0"), 4, 0)
    one("pick", frame(bodies[0]), 3, 0)
    plain=example()
    long_name="lp_"+"a"*2044
    long_dest="l_"+"z"*2045
    v="v_"+"w"*766
    long=plain.replace(b"v_0",v.encode())
    wide=example(32,long_name,long_dest)
    high=example(32,repeat=32,heap=1)
    project=example(8,"lp_abc123","l_function")
    typed=define("l_P",["v_in"],"uint64_t v_out; v_out = l_Q(v_in); return v_out;").replace(
        b"lean_object* l_P(lean_object*", b"uint64_t l_P(uint64_t")
    goods=[plain,long,wide,high,project,example(0),example(1),example(32),example(2,repeat=32),
           typed,plain.replace(b"\n",b"\r\n"), plain.ljust(65536,b" "),
           plain.replace(b"uint8_t v_res", b"uint16_t v_res"),
           plain.replace(b"uint8_t v_res", b"uint32_t v_res").replace(b"lean_box(",b"lean_box_uint32(")]
    for length in [7,8,9,17,2047]:
        goods.append(example(1,"l_"+"a"*(length-2),"l_"+"b"*(length-2)))
    batch=b"".join(map(frame,goods))
    for target in ["coff","elf"]:
        elf=target=="elf"
        objects=one("batch-"+target,batch)
        sources=one("batch-recover",objects)
        require(sources==one("batch-asm-"+target,batch),target)
        require(objects==one("batch-assemble",sources),target)
        for body,obj,asm in zip(goods,unpack(objects),unpack(sources),strict=True):
            check(parse_call(body),elf,obj,asm)
        o=list(unpack(objects))[4]
        s=list(unpack(sources))[4]
        code,refs=recipe(parse_call(project),elf)
        base=704 if elf else 140
        end=base+len(code)
        seq=[0,3,4,8,16,20,36,56,60,base,base+1,base+3,base+4,base+25,
             base+refs[0][0]-1,base+refs[0][0],base+refs[1][0],end-1,len(o)-1]
        if elf:
            rela=(end+7)&-8
            seq.extend([144,152,160,208,224,228,232,248,280,312,328,368,448,490,512,536,
                        540,542,552,560,566,584,608,672,rela,rela+8,rela+12,rela+16,rela+32])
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
                    s.replace(b"shr rax, 1",b"shr rax, 2",1),
                    s.replace(b"movzx eax, ax",b"movzx eax, al",1).replace(b"rax+rax+1",b"rax+rax+3",1),
                    s.replace(b"rax+8]",b"rax+16]",1),s.replace(b"    call l_function",b"    call lean_dec_ref_cold"),s+b"ret\n",s.replace(b"ret\n",b"nop\n",1),
                    s.replace(b"lean_dec_ref_cold",b"l_wrong",1),s.replace(b"+512]",b"+513]",1),
                    s.replace(b"lp_abc123",b"lp_zbc123",1),s.replace(b".text",b".data",1),
                    s.replace(b"568",b"544",1),s.replace(b"jle 1f",b"jl 1f",1),
                    s.replace(b"jnz 2f",b"jz 2f",1),s.replace(b"l_function",b"lp_abc123"),
                    s.replace(b".size" if elf else b".seh_endproc",b".bogus")]:
            require(bad!=s,"mutation not applied")
            one("assemble",bad,4)
        one("batch-assemble",frame(s)+frame(s[:-1]),4)
        one("batch-recover",frame(o)+frame(o+b"\0"),4)
        one(target,plain,3)
    wrong=[b"",b"not C",plain+b"\0",plain*2,plain+b";",b"/*text*/"+plain,
           plain.replace(b"return ",b"return"),plain.replace(b"return ",b"goto done; return "),
           plain.replace(b"return v_result",b"return v_1"),plain.replace(b"l_local",b"l_"),
           plain.replace(b"LEAN_EXPORT",b"LEAN_EXPORTX"),plain.replace(b"lean_object*",b"uint64_t",1),
           plain.replace(b"v_0,",b"v_1,",1),plain.replace(b"v_result;",b"v_0;",1),
           plain.replace(b"v_result =",b"v_1 ="),plain.replace(b"lp_dest",b"l_local"),
           plain.replace(b"lp_dest",b"lp_"),plain.replace(b"lp_dest",b"lean_inc"),
           plain.replace(b"lp_dest(",b"lp_dest((void*)"),plain.replace(b"v_0);",b"v_5);",1),
           plain.replace(b"v_0);",b"v_result);",1),plain.replace(b"lean_dec(",b"lean_inc("),
           plain.replace(b"lean_dec(v_1)",b"lean_dec_ref(v_0)"),plain.replace(b"lean_dec(v_1)",b"lean_dec(v_result)"),
           plain.replace(b"lean_dec(v_1)",b"lean_dec(0)"),plain.replace(b"v_0);",b"v_0,);",1),
           long.replace(v.encode(),(v+"z").encode()),example(33),example(1,repeat=33),
           example(name=long_name+"a"),example(target=long_dest+"a"),example(name="l_X",target="l_X"),
           example(0).replace(b"lp_dest()",b"lp_dest(v_result)"),typed.replace(b"uint64_t",b"double"),
           typed.replace(b"uint64_t",b"lean_object*"),
           plain.replace(b"lean_unbox(",b"lean_unbox_uint64(",1),
           plain.replace(b"lean_unbox_uint64(",b"lean_unbox_usize(",1),
           plain.replace(b"lean_box(",b"lean_box_uint32("),
           plain.replace(b"lean_unbox_uint32(",b"lean_unbox("),
           plain.replace(b"v_new0 =",b"v_new3 =",1),
           plain.replace(b"v_new1 =",b"v_missing =",1),
           plain.replace(b"lean_unbox(v_1)",b"lean_unbox(v_0)"),
           plain.replace(b"lean_unbox(v_1)",b"lean_unbox(v_new0)"),
           plain.replace(b"v_new0 =",b"lean_dec(v_0); v_new0 =",1),
           plain.replace(b"v_res =",b"lean_dec(v_3); v_res =",1),
           plain.replace(b"lp_dest(v_new3",b"lp_dest(v_3"),
           plain.replace(b"lp_dest(v_new3",b"lp_dest(v_result"),
           plain.replace(b"lean_dec(v_1)",b"lean_dec(v_new1)"),
           plain.replace(b"v_res;",b"v_res; uint8_t v_unused;"),
           plain.replace(b"lean_box(v_res)",b"lean_box(v_new0)"),
           plain.replace(b"v_result = lean_box(v_res);",b""),
           plain.replace(b"v_result = lean_box(v_res);",b"v_res = lean_box(v_res);")]
    for bad in wrong:
        require(parse_call(bad) is None,bad[:128])
        one("coff",bad,4)
    for bad in (frame(plain)+frame(b"?"),frame(plain)[:-1],frame(plain)+b"\0",
                frame(b""),b"\xff"*4+frame(plain),frame(plain)+frame(wide)[:-1]):
        one("batch-elf",bad,4)
    one("batch-coff",frame(plain)*513,5)
    one("batch-asm-coff",frame(wide)*512,5)
    one("elf",plain.ljust(65537,b" "),5)
    one("batch-elf",plain.ljust(4194305,b" "),5)
    print("PASS",count[0],"valid invocations and",count[1],"negative cases")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    for item in ["tool", "inputs", "out"]:
        a.add_argument(item, type=Path)
    run(**vars(a.parse_args()))
