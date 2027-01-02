# SPDX-License-Identifier: Apache-2.0
"""A small reference interpreter for borrow, ownership, data and call traces."""
from collections import Counter
from groups_body import TRIALS,CELL,deps
from cases_body import require


def simulate(row,trial):
    i,mod,group,fn,member,raw,feed,p=row
    kinds=deps(row)
    init,expected={},{}
    symbols={}
    events=[]
    totals=Counter()
    # Stable storage for input pointers. Packed constructor and closure
    # payloads have distinct slots, including a prefix for the C allocator.
    next_slot=0
    initial=(1,4096,0xfffffffe,0x90000000,0,0x90000001)[trial]
    ready={}
    rc={}
    heap={}
    globals_={}
    tags=trial==5 and not any(a[0] in ("dec_ref","inc_ref","get") or
                             (a[0]=="n" and a[1]) for a in p["ops"])
    def fresh(allow_scalar=True):
        nonlocal next_slot
        next_slot+=1
        require(next_slot<2048,fn)
        if tags and allow_scalar:
            return 2*(1000+next_slot)+1
        return f"arena+{320*next_slot+16}"
    def call(name,values,res):
        events.append([name,len(values),*values,res])
        totals["calls"]+=1
        totals[name if name.startswith("lean_") else "direct"]+=1
        symbols[name]="code"
    def obj_value(x):
        if x not in globals_:
            globals_[x]=fresh()
        return globals_[x]
    def allocate(size,small=False):
        a=fresh(False)
        heap[a]={}
        rc[a]=1
        # Poison each output field to catch missing writes.
        for off in range(0,size,8):
            init[a+"+"+str(off),8]=0x5a5a5a5a5a5a5a5a
        if small:
            base=a+"-8"
            init[base,8]=0x5555555555555555
            expected[base,8]=size
            call("lean_inc_heartbeat",[],0)
            call("lean_alloc_object",[size+8],base)
            totals["small"]+=1
        else:
            call("lean_alloc_object",[size],a)
        return a
    def adjust(obj,n,ref):
        if type(obj) is int:
            require(not ref and obj&1,(fn,obj))
            totals["scalar"]+=1
            return
        if obj not in rc:
            rc[obj]=initial
            init[obj,4]=initial
        before=rc[obj]
        if n>0:
            if 0<before<0x80000000:
                rc[obj]=(before+n)&0xffffffff
            elif before>0x90000000:
                rc[obj]=before-n
                totals["atomic"]+=1
            elif before:
                totals["sticky"]+=1
        elif 1<before<0x80000000:
            rc[obj]=before-1
        elif before:
            # A checked stand-in records cold handoff. It does not free memory.
            call("lean_dec_ref_cold",[obj],0)
    args=[fresh() for a in p["args"]]
    reg=dict(zip(p["args"],args))
    for op,*v in p["ops"]:
        if op in ("box","nat"):
            result=2*int(v[1])+1
        elif op in ("const","addr"):
            x=v[1]
            if kinds[x]=="static":
                result=CELL+x+"_value"
                symbols[result]="static"
            else:
                result=obj_value(x)
                symbols[x]="word"
                init[x,8]=result
        elif op=="once":
            loc,tok,func=[CELL+x for x in v[1:]]
            symbols.update({loc:"word",tok:"word",func:"code"})
            result=obj_value(loc)
            if loc not in ready:
                ready[loc]=trial%2==0
                init[loc,8]=result if ready[loc] else 0
                init[tok,8]=int(ready[loc])
            if not ready[loc]:
                call("lean_obj_once_cold",[loc,tok,func],result)
                ready[loc]=True
            expected[tok,4]=1
            expected[loc,8]=result
        elif op=="get":
            obj=reg[v[1]]
            place=int(v[2])
            require(type(obj) is str,(i,op))
            if obj in heap:
                result=heap[obj][place]
            else:
                key=(obj+"+"+str(8+8*place),8)
                if key not in init:
                    init[key]=fresh(False)
                result=init[key]
        elif op=="ctor":
            n=int(v[2])
            result=allocate(8+n*8,small=True)
            expected[result+"+4",4]=int(v[1])<<24 | n<<16
        elif op=="clos":
            n=int(v[3])
            result=allocate(24+n*8)
            if v[1]!=fn:
                symbols[v[1]]="code"
            expected[result+"+4",4]=245<<24
            expected[result+"+8",8]=v[1]
            expected[result+"+16",4]=(n<<16)+int(v[2])
        elif op in ("set","field"):
            owner=reg[v[0]]
            value=reg[v[2]]
            pos=int(v[1])
            heap[owner][pos]=value
            where=(24 if op=="set" else 8)+8*pos
            expected[owner+"+"+str(where),8]=value
            continue
        elif op in ("inc","inc_ref","dec","dec_ref"):
            adjust(reg[v[0]],1 if op.startswith("inc") else -1,op.endswith("_ref"))
            continue
        elif op=="n":
            adjust(reg[v[1]],int(v[2]),bool(v[0]))
            continue
        elif op in ("apply","call"):
            result=fresh()
            call(("lean_apply_" if op=="apply" else "")+v[1],[reg[x] for x in v[2]],result)
        else:
            raise ValueError(op)
        reg[v[0]]=result
    for obj,count in rc.items():
        expected[obj,4]=count
    tape=[i,trial,fn,len(args),*args,len(init)]
    for (addr,width),value in init.items():
        tape.extend([addr,width,value])
    for event in events:
        tape.extend(event)
    tape.extend([0,reg[p["result"]],len(expected)])
    for (addr,width),value in expected.items():
        tape.extend([addr,width,value])
    totals.update(checks=len(expected),trials=1)
    return tape,symbols,totals


def dispatch(rows):
    symbols={"lean_alloc_object":"code","lean_obj_once_cold":"code","lean_dec_ref_cold":"code"}
    stats=Counter()
    lines=[".data",".balign 16","table:"]
    for row in rows:
        for trial in range(TRIALS):
            values,target,counts=simulate(row,trial)
            for name,t in target.items():
                require(symbols.setdefault(name,t)==t,name)
            for j in range(0,len(values),10):
                lines.append(".quad "+",".join(map(str,values[j:j+10])))
            stats.update(counts)
    msg=f"PASS {len(rows)} bodies, {stats['trials']} trials, {stats['calls']} calls, {stats['checks']} field checks\n"
    lines.extend(["table_end:",'success: .ascii "'+msg.strip()+'\\n"','.equ success_bytes,.-success',
                  ".bss",".balign 16","arena: .skip 320*2048+32"])
    for name,t in sorted(symbols.items()):
        if t=="code":
            continue
        lines.extend([".balign 16",".globl "+name,name+": .skip "+("320" if t=="static" else "8")])
    lines.append(".text")
    for name,t in sorted(symbols.items()):
        if t=="code":
            lines.extend([".globl "+name,name+":","    lea r10, [rip+"+name+"]","    jmp .Lcallback"])
    return ("\n".join(lines)+"\n").encode(),msg.encode(),stats
