#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Boundary and rejection tests. Scratch is new and all failed outputs must remain absent."""
import argparse
from pathlib import Path
import subprocess
from cases_make import parse_make, unpack, frame, save, require
from verify_make import check, recipe


def define(name, args, body):
    params = ", ".join("lean_object* "+p for p in args)
    return ("LEAN_EXPORT lean_object* "+name+"("+params+"){\n_start:\n{\n"+body+"\n}\n}").encode()


def example(n=4,fields=(1,2,0),keep=(1,66),name="l_local",target="lp_dest",tag=4,boxes=()):
    args=["v_"+str(i) for i in range(n)]
    temps=["v_c"+str(i) for i in range(len(boxes))]
    lines=["lean_object* "+x+";" for x in temps+["v_result"]]
    for x,j in zip(temps,boxes):
        lines.append(f"{x} = lean_box({j});")
    for j in keep:
        lines.append(("lean_inc_ref" if j&64 else "lean_inc")+"("+args[j&63]+");")
    if target:
        alloc=f"lean_alloc_closure((void*)({target}), {tag}, {len(fields)})"
        kind="closure"
    else:
        alloc=f"lean_alloc_ctor({tag}, {len(fields)}, 0)"
        kind="ctor"
    lines.append("v_result = "+alloc+";")
    for j,i in enumerate(fields):
        arg=args[i] if i>=0 else temps[-1-i]
        lines.append(f"lean_{kind}_set(v_result, {j}, {arg});")
    lines.append("return v_result;")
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
    catalog = (inputs/"C000.batch").read_bytes()+(inputs/"C021.batch").read_bytes()
    bodies = list(unpack(catalog))
    require(len(bodies)==512+10758%512,len(bodies))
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
    wide=example(64,range(63,-1,-1),range(127,111,-1),long_name,"",243,range(31))
    high=example(64,[63]*15,range(16),long_dest,long_name,16)
    project=example(7,[1,6,4,5,2,0,3,2,6],[65,4,69,6],"lp_abc123","l_function",11)
    constant=example(0,[-1,-2,-3],[],"l_build","",0,[0,1,0x7fffffff])
    goods=[plain,long,wide,high,project,example(0,[],[],tag=1),example(1,[0],[],target="",tag=1),
           example(5,[],[68]),example(6,[0]*64,[],target=""),example(4,[0,0],[],"l_f","l_g"),
           plain.replace(b"\n",b"\r\n"),plain.rjust(65536,b" "),constant,
           example(0,[-31],[],target="",tag=243,boxes=range(31)),
           example(1,[-1,0],[64]*16,boxes=[2147483647])]
    for length in [7,8,9,17,2047]:
        goods.append(example(1,[0],[],"l_"+"a"*(length-2),"l_"+"b"*(length-2)))
    batch=b"".join(map(frame,goods))
    for target in ["coff","elf"]:
        elf=target=="elf"
        objects=one("batch-"+target,batch)
        sources=one("batch-recover",objects)
        require(sources==one("batch-asm-"+target,batch),target)
        require(objects==one("batch-assemble",sources),target)
        for body,obj,asm in zip(goods,unpack(objects),unpack(sources),strict=True):
            check(parse_make(body),elf,obj,asm)
        o=list(unpack(objects))[4]
        s=list(unpack(sources))[4]
        code,refs=recipe(parse_make(project),elf)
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
        for bad in [s[:-1],s+b"ret\n",s.replace(b"ret\n",b"nop\n",1),
                    s.replace(b"lean_alloc_object",b"l_wrong",1),s.replace(b"+512]",b"+513]",1),
                    s.replace(b"lp_abc123",b"lp_zbc123",1),s.replace(b".text",b".data",1),
                    s.replace(b"568",b"544",1),s.replace(b"jle 1f",b"jl 1f",1),
                    s.replace(b"jnz 2f",b"jz 2f",1),s.replace(b"l_function",b"lp_abc123"),
                    s.replace(b".size" if elf else b".seh_endproc",b".bogus")]:
            require(bad!=s,"mutation not applied")
            one("assemble",bad,4)
        # The destructor for an ordinary object expects its payload
        # size immediately before the runtime pointer. Both formats
        # must keep the heartbeat and the prefix intact.
        ctor=list(unpack(objects))[12]
        text=list(unpack(sources))[12]
        b,r=recipe(parse_make(constant),elf)
        pos=b.index(bytes.fromhex("48 c7 00 20 00 00 00 48 83 c0 08"))
        for off in [r[0][0]-1,r[1][0]-1,pos,pos+3,pos+10]:
            i=base+off
            one("recover",ctor[:i]+bytes([ctor[i]^1])+ctor[i+1:],4)
        for part in [b"    call lean_inc_heartbeat\n",b"    add rax, 8\n",b"    mov QWORD PTR [rax], 32\n"]:
            require(part in text,"missing "+str(part))
            one("assemble",text.replace(part,b""),4)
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
           plain.replace(b"lp_dest",b"lp_dest()"),plain.replace(b"v_0);",b"v_5);",1),
           plain.replace(b"v_0);",b"v_result);",1),plain.replace(b"lean_inc(",b"lean_dec("),
           plain.replace(b"lean_inc(v_1)",b"lean_inc(v_bad)"),plain.replace(b"lean_inc(v_1)",b"lean_inc(v_result)"),
           plain.replace(b"lean_inc(v_1)",b"lean_inc(0)"),plain.replace(b"v_0);",b"v_0,);",1),
           long.replace(v.encode(),(v+"z").encode()),example(65,[],[]),example(1,[0]*65,[],target=""),
           example(2,[0]*3,[],tag=3),example(4,[],[],tag=0),example(4,[2],[],tag=17),
           example(2,[1],[0]*17),example(1,[],[],target=""),example(1,[0],[],target="",tag=244),
           example(1,[0],[],target="",tag=2**32),example(0,[-1],[],boxes=[2**31]),
           example(0,[-1],[],boxes=range(32)),example(1,[-1],[],boxes=range(65)),
           example(name=long_name+"a"),example(target=long_dest+"a"),example(name="l_X",target="l_X"),
           plain.replace(b"v_result, 1,",b"v_result, 0,"),plain.replace(b"closure_set",b"ctor_set"),
           plain.replace(b"lp_dest), 4, 3",b"lp_dest), 04, 3"),
           plain.replace(b"(void*)",b"(void**)"),plain.replace(b"lp_dest), 4, 3",b"lp_dest), 4, 2"),
           constant.replace(b"0, 3, 0",b"0, 3, 1"),constant.replace(b"lean_box(0)",b"lean_box(-1)")]
    for bad in wrong:
        require(parse_make(bad) is None,bad[:128])
        one("coff",bad,4)
    for bad in (frame(plain)+frame(b"?"),frame(plain)[:-1],frame(plain)+b"\0",
                frame(b""),b"\xff"*4+frame(plain),frame(plain)+frame(wide)[:-1]):
        one("batch-elf",bad,4)
    one("batch-coff",frame(plain)*513,5)
    one("batch-asm-elf",frame(high)*512,5)
    one("elf",plain.ljust(65537,b" "),5)
    one("batch-elf",plain.ljust(4194305,b" "),5)
    print("PASS",count[0],"valid invocations and",count[1],"negative cases")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    for item in ["tool", "inputs", "out"]:
        a.add_argument(item, type=Path)
    run(**vars(a.parse_args()))
