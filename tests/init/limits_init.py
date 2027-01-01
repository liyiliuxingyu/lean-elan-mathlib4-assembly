#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Boundary and rejection tests. Scratch is new and all failed outputs must remain absent."""
import argparse
from pathlib import Path
import subprocess
from verify_init import check, recipe
from cases_init import parse, save, require, frame, FLAGS, PREFIX, START
from cases_call import unpack


def sample(kind, boot, calls, name="A"):
    sym=PREFIX[kind]+name
    flag=FLAGS[kind]
    ok="return lean_io_result_mk_ok(lean_box(0));"
    data=[f"LEAN_EXPORT lean_object* {sym}(uint8_t builtin) {{",
          f"lean_object * res;if({flag}) {ok}", f"{flag}=true;"]
    if boot:
        data.append(START[boot]+"();")
    for dep in calls:
        data.append(f"res={dep}(builtin);if(lean_io_result_is_error(res))return res;lean_dec_ref(res);")
    data.append(ok if kind or boot else f"return {sym}(builtin);")
    return ("\n".join(data)+"\n}").encode()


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
        q = subprocess.run(argv, cwd=out, stdin=subprocess.DEVNULL, capture_output=True, timeout=240)
        require(q.returncode == status and not q.stdout and bool(q.stderr) == bool(status),
                (index, opt, q.returncode, q.stdout[:63], q.stderr[:138]))
        require(p.read_bytes() == data, "changed source")
        count[bool(status)] += 1
        if status == 0:
            return dest.read_bytes()
        require(dest.read_bytes() == b"keep previous output" if status == 3 else not dest.exists(), index)
    catalog=(inputs/"C000.batch").read_bytes()
    bodies=list(unpack(catalog))
    require(len(bodies)==512,len(bodies))
    for i in (0,1,511):
        require(one("pick",catalog,pick=i)==bodies[i],i)
    for i in (512,65535):
        one("pick",catalog,4,i)
    for s in ("", "-1","1x","65536","123456"):
        one("pick",frame(bodies[0]),2,s)
    one("pick",frame(bodies[0])+b"\3",4,0)
    one("pick",frame(bodies[0]),3,0)
    one("coff",bodies[0],3)
    last=frame(b"?")*65535+frame(bodies[1])
    require(one("pick",last,pick=65535)==bodies[1],"last")
    one("pick",last+frame(b"?"),5,65535)
    plain=sample(0,0,["initialize_B","meta_initialize_K","initialize_B"])
    primary=sample(1,2,["initialize_B"])
    blank=sample(2,0,[])
    full=sample(1,1,["initialize_B"]*9216)
    title="a"*(192-len(PREFIX[0]))
    many=sample(0,0,[PREFIX[1]+str(i).rjust(192-len(PREFIX[1]),"0") for i in range(9216)],title)
    wrapped=primary.replace(b" ",b"\r\n\t").replace(b"builtin",b"  builtin ")
    goods=[plain,blank,primary,sample(0,1,[]),sample(1,1,[]),sample(1,2,[]),wrapped,
           sample(0,0,["initialize_AB","initialize_ABC","initialize_AB"],title),full,many]
    packaged=b"".join(map(frame,goods))
    for fmt in ("coff","elf"):
        result=one("batch-"+fmt,packaged)
        text=one("batch-recover",result)
        require(one("batch-assemble",text)==result,fmt)
        require(one("batch-asm-"+fmt,packaged)==text,fmt)
        for src,o,s in zip(goods,unpack(result),unpack(text),strict=True):
            check(parse(src.decode()),fmt=="elf",o,s)
        o=next(unpack(result))
        asm=next(unpack(text))
        one("recover",o,3)
        one("assemble",asm,3)
        for k in [0,1,4,8,12,16,23,38,52,60,71,102,166,187,197,212,231,239]:
            altered=bytearray(o)
            altered[k]^=1
            one("recover",bytes(altered),4)
        at=240 if fmt=="coff" else 672
        for off in [0,3,4,8,11,16,18,20,24,27,33,43,50,65,81,90,124,145]:
            altered=bytearray(o)
            altered[at+off]^=128
            one("recover",bytes(altered),4)
        for k in ([8,12,36,44,52] if fmt=="coff" else [160,280,288,344,352,408,416]):
            one("recover",o[:k]+b"\xff"*4+o[k+4:],4)
        for b in [o[:-1],o+b"\x00",o[:at],bytes(len(o)),b"",b"?"]:
            one("recover",b,4)
        for x,y in [(b".Lseen",b".Lguard"),(b"jne",b"je"),(b"je .Lreturn",b"je .Lok"),
                    (b"rax+7",b"rax+6"),(b"0\n",b"2\n"),(b"call lean_alloc_object",b"call malloc"),
                    (b"lean_dec_ref_cold",b"lean_dec_ref"),(b"jmp .Lguard",b"jmp .Lok"),
                    (b"mov BYTE PTR",b"add BYTE PTR"),(b"65536",b"65535"),
                    (b"    sub",b"    add"),(b".byte 0",b".byte 1")]:
            mutated=asm.replace(x,y,1)
            require(mutated!=asm,x)
            one("assemble",mutated,4)
        for wrong in [asm+b"\n",asm+b".byte 0\n",asm[:-1],asm[:12],b""]:
            one("assemble",wrong,4)
        one("batch-recover",frame(o)+frame(o[:-1]),4)
        one("batch-assemble",frame(asm)+frame(b"#"),4)
    for n in [1,2,3,9,10,11,17,19,29,44,67,92,120,138,167,221,237,len(plain)-1]:
        one("coff",plain[:n],4)
    for src in [plain,primary,blank]:
        for x,y in [(b"uint8_t",b"int"),(b"builtin",b"builtinX"),(b"lean_object * res;",b""),
                    (b"LEAN_EXPORT",b"LEAN_EXPORTX"),(b"_G_",b"_g_"),(b"=true",b"=false"),
                    (b"lean_box(0)",b"lean_box(1)"),(b"mk_ok",b"mk_error"),(b"return ",b"return")]:
            bad=src.replace(x,y,1)
            require(bad!=src and parse(bad.decode()) is None,x)
            one("elf",bad,4)
    wrong=[sample(0,2,[]),sample(1,0,[]),sample(2,1,[]),sample(2,2,[]),
           sample(0,0,[],""),sample(0,0,[],title+"z"),sample(0,0,["initialize_A"]),
           sample(1,1,["initialize_"]),sample(1,1,["initialize_"+title+"b"]),
           sample(1,1,["initialize_B"]*9217),plain+b"//",plain+b"\0",b"\xff"+plain,
           plain.replace(b"return res;",b"return NULL;",1),
           plain.replace(b"return initialize_A",b"return initialize_B"),
           plain.replace(b"lean_dec_ref(res);",b"",1),
           plain.replace(b"lean_dec_ref(res);",b"lean_dec(res);",1),
           plain.replace(b"lean_io_result_is_error",b"lean_io_result_is_ok",1),
           plain.replace(b"initialize_B(builtin)",b"initialize_B(1)",1),
           primary.replace(b"lean_initialize_runtime_module();",b"lean_initialize();lean_initialize();"),
           blank.replace(b"=true;",b"=true;lean_initialize();"),blank+blank]
    for bad in wrong:
        require(parse(bad.decode("ascii","replace")) is None,bad[:64])
        one("coff",bad,4)
    for bad in [frame(b""),frame(plain)[:-1],frame(plain)+b"x",frame(plain)+frame(b"?"),
                b"\xff"*4+frame(plain)]:
        one("batch-elf",bad,4)
    one("batch-elf",frame(blank)*513,5)
    one("batch-asm-coff",frame(full)*9,5)
    one("coff",plain.ljust(8388609,b" "),5)
    require(one("elf",plain.ljust(8388608,b"\t"))==one("elf",plain),"8 MiB input")
    require(len(list(unpack(one("batch-coff",frame(blank)*512))))==512,"512 records")
    print("PASS",count[0],"valid invocations and",count[1],"negative cases")


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    for item in ["tool","inputs","out"]:
        a.add_argument(item,type=Path)
    run(**vars(a.parse_args()))
