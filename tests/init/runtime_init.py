#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Windows SDK test. Use unchanged imports for code outside the supported subset."""
import argparse
import json
import os
from pathlib import Path
import subprocess
from groups_init import combined, groups, digest, require, save
from verify_init import check
from native import archive

ROOTS = ["initialize_"+s for s in ("Init_Prelude","Init_BinderNameHint","Init","Std","Lean","Lake")]
LIBS = ["Lake_shared","leanshared","leanshared_1","leanshared_2","leanshared_3","Init_shared"]


def harness():
    header = """#include <lean/lean.h>
#include <stdio.h>
extern void lean_initialize_runtime_module(void);
"""
    for fn in ROOTS:
        header+=f"extern lean_object * {fn}(uint8_t);\n"
    header+="static lean_object* (*roots[])(uint8_t)={\n"+",\n".join(ROOTS)+"\n};\n"
    return (header+"""
int main(int argc, char** argv) {
    if (argc != 2 || argv[1][0]<'0' || argv[1][0]>'5' || argv[1][1]) return 2;
    int n=argv[1][0]-'0';
    lean_initialize_runtime_module();
    lean_set_exit_on_panic(true);
    for (int round=0; round<2; ++round) {
        lean_object* r=roots[n](round==0);
        if (!r || lean_is_scalar(r) || lean_io_result_is_error(r)) return 3;
        if (!lean_io_result_is_ok(r) || r->m_other!=1 || lean_ctor_get(r,0)!=lean_box(0)) return 4;
        lean_dec_ref(r);
    }
    lean_io_mark_end_initialization();
    puts("PASS first call, repeated call and release");
    return 0;
}
""").encode()


def select(inputs,objects):
    # The same reachable set is required for the object and source paths.
    rows={p[0]:(i,p,c,o,s) for _,block in groups(inputs,objects) for i,p,c,o,s in block}
    reachable=set()
    imports=set()
    counts={}
    for k in ROOTS:
        pending=[k]
        done=set()
        while pending:
            key=pending.pop()
            if key in done:
                continue
            if key in rows:
                done.add(key)
                pending.extend(rows[key][1][3])
            else:
                imports.add(key)
        reachable.update(done)
        counts[k]=len(done)
    result=sorted(rows[k] for k in reachable)
    require(len(result)==7368 and len(imports)==1179,counts)
    return result,counts,imports


def main(inputs,objects,runtime,out,prefix=""):
    inputs=inputs.resolve(strict=True)
    objects=objects.resolve(strict=True)
    runtime=runtime.resolve(strict=True)
    out=out.resolve()
    out.mkdir(parents=True)
    rows,counts,imports=select(inputs,objects)
    for i,plan,c,b,s in rows:
        check(plan,False,b,s)
    env=os.environ.copy()
    env["PATH"]=str(runtime/"bin")+os.pathsep+env["PATH"]
    def run(*argv,live=False):
        p=subprocess.run(argv,cwd=out,env=env if live else None,stdin=subprocess.DEVNULL,
                         capture_output=True,timeout=1500)
        require(p.returncode==0 and not p.stderr and (live or not p.stdout),
                (argv[:7],p.returncode,p.stdout[:430],p.stderr[:900]))
        return p.stdout

    save(out/"Probe.c",harness())
    run(prefix+"gcc","-std=c11","-O2","-DNDEBUG","-fno-ident","-I",runtime/"include",
        "-c","Probe.c","-o","Probe.o")
    save(out/"Direct.a",archive([(p[0],b) for _,p,_,b,_ in rows]))
    gas=[]
    for i in range(0,len(rows),1024):
        key=f"Recovered{i//1024}"
        save(out/(key+".s"),combined(rows[i:i+1024]))
        run(prefix+"as","--64","-o",key+".o",key+".s")
        gas.append(key+".o")
    save(out/"Replaced.txt","".join(row[1][0]+"\n" for row in rows).encode())
    save(out/"Imported.txt","".join(k+"\n" for k in sorted(imports)).encode())
    report=dict(roots=counts,definitions=len(rows),imports=len(imports),programs={},
                runtime={k:digest((runtime/"bin"/("lib"+k+".dll")).read_bytes()) for k in LIBS})
    for name,files in [("Official",[]),("Direct",["Direct.a"]),("Recovered",gas)]:
        exe=out/(name+".exe")
        run(prefix+"gcc","-O2","-Wl,--no-insert-timestamp","-Wl,--stack,33554432",
            "-Wl,-Map,"+name+".map","-o",exe,"Probe.o",*files,"-L",runtime/"lib/lean",
            *["-l"+k for k in LIBS])
        if name=="Direct":
            text=(out/"Direct.map").read_bytes()
            require(text.count(b"Direct.a(")>=len(rows),"archive extraction")
        lines=[]
        for i,k in enumerate(ROOTS):
            data=run(exe,str(i),live=True)
            require(data.replace(b"\r\n",b"\n")==b"PASS first call, repeated call and release\n",(name,k,data[:120]))
            lines.append(k.encode()+b"\t"+data)
            print("PASS",name,k,counts[k],flush=True)
        save(out/(name+".txt"),b"".join(lines))
        report["programs"][name]=digest(exe.read_bytes())
    save(out/"Results.json",(json.dumps(report,sort_keys=True,indent=2)+"\n").encode())


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ["inputs","objects","runtime","out"]:
        cli.add_argument(key,type=Path)
    cli.add_argument("--prefix",default="")
    main(**vars(cli.parse_args()))
