# SPDX-License-Identifier: Apache-2.0
"""Group independent definitions. Preserve the exact original C bodies."""
from pathlib import Path
from cases_body import records,unpack,require,declaration
from collections import Counter

TRIALS=6
BLOCKS=144
CELL="__leanasm_cell_"


def deps(row):
    result={}
    i,mod,group,name,member,raw,feed,plan=row
    declared=set(feed[:len(feed)-len(raw)].splitlines())
    for k,*v in plan["ops"]:
        if k not in ("const","once","addr","call","clos"):
            continue
        x=v[1]
        if k=="clos" and x==name:
            # Recursive capture uses the address of the current definition.
            require(int(v[2])==len(plan["args"]),name)
            continue
        if k=="once":
            t="once"
        elif k=="const":
            t="static" if declaration(x.encode()) in declared else "readonly"
        elif k=="addr":
            t="load"
        elif k=="clos":
            t=int(v[2]) if int(v[2])<=16 else "array"
        else:
            t=len(v[2])
        require(result.setdefault(x,t)==t,(name,x,t))
    return result


def groups(inputs):
    result=[[] for _ in range(BLOCKS)]
    state=[{} for _ in result]
    for row in records((inputs/"Source.bin").read_bytes()):
        i,_,_,name,*_=row
        uses=deps(row)
        for step in range(BLOCKS):
            j=(i+step)%BLOCKS
            env=state[j]
            # Avoid a direct call accidentally reaching another subject in
            # this executable. All external calls must go through a checker.
            if name not in env and all(env.get(x,t)==t for x,t in uses.items()):
                env[name]="definition"
                env.update(uses)
                result[j].append(row)
                break
        else:
            raise ValueError((i,name))
    require(max(map(len,result))<=512,"block size")
    return result


def control(rows):
    declarations={}
    values={}
    bodies=[]
    for row in rows:
        for x,t in deps(row).items():
            if t=="static":
                y=CELL+x+"_value"
                declarations[x]=f"#define {x}_value {y}\nextern const lean_object {y};"
                values[x]=declaration(x.encode())
            elif t=="once":
                key=CELL+x
                init=CELL+"_init_"+x
                declarations[x]=(f"#define {x} {key}\nextern lean_object* {key};\n"
                                 f"#define {x}_once {key}_once\nextern lean_once_cell_t {key}_once;\n"
                                 f"#define _init_{x} {init}\nextern lean_object* {init}(void);")
            elif t in ("load","readonly"):
                qual="const " if t=="readonly" else ""
                declarations[x]=f"extern {qual}lean_object* {x};"
            else:
                params="lean_object**" if t=="array" else ", ".join(["lean_object*"]*t) or "void"
                declarations[x]=f"extern lean_object* {x}({params});"
        bodies.append(row[5])
    return (b"#include <lean/lean.h>\n"+("\n".join(declarations.values())+"\n").encode()
            +b"".join(b+b"\n" for b in [*values.values(),*bodies]))


def objects(path,fmt,limit=70):
    pairs=[]
    for i in range(limit):
        p=path/f"{fmt}{i:03d}"
        pairs.extend(zip(unpack(p.with_suffix(".obj").read_bytes()),unpack(p.with_suffix(".asm").read_bytes()),strict=True))
    return pairs
