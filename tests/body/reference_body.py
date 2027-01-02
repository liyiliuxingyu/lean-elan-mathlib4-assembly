#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independent lowering of the original Lean-generated expressions to Intel syntax."""
from cases_body import declaration, require


def reference(row, elf):
    i,mod,group,name,member,raw,feed,plan = row
    regs = ("rdi","rsi","rdx","rcx","r8","r9") if elf else ("rcx","rdx","r8","r9")
    a,b = regs[:2]
    win = not elf
    out = ["# ELF" if elf else "# COFF", ".intel_syntax noprefix", ".text", ".p2align 4", ".globl "+name]
    if elf:
        out.append(f".type {name}, @function")
    else:
        out.extend([f".def {name}; .scl 2; .type 32; .endef",f".seh_proc {name}"])
    out += [name+":", "0:"]
    symrefs=[]
    prefix = "__leanasm_cell_"
    values = plan["args"]+plan["locals"]
    def var(v):
        return f"QWORD PTR [rsp+{256+8*values.index(v)}]"
    def emit(*instructions):
        for instruction in instructions:
            out.append(instruction if instruction[:1].isdigit() else "    "+instruction)
    def read(v,reg="rax"):
        emit(f"mov {reg}, {var(v)}")
    def link(n,k=4):
        symrefs.append((n,k))
    def call(n):
        link(n)
        emit(f"call {n}")
    def address(n):
        link(n,2)
        emit(f"lea rax, [rip+{n}]")
    emit("sub rsp, 1800")
    if win:
        emit(".seh_stackalloc 1800",".seh_endprologue")
    for j,r in enumerate(regs):
        emit(f"mov QWORD PTR [rsp+{256+8*j}], {r}")
    for j in range(len(regs),len(plan["args"])):
        src=1808+8*(j if win else j-6)
        emit(f"mov rax, QWORD PTR [rsp+{src}]",f"mov {var(plan['args'][j])}, rax")
    for k,*v in plan["ops"]:
        if k=="n" or k in ("inc","inc_ref"):
            multiple = k=="n"
            read(v[1] if multiple else v[0])
            emit("mov edx, "+(v[2] if multiple else "1"))
            if not (v[0] if multiple else k=="inc_ref"):
                emit("test al, 1","jnz 2f")
            emit("mov ecx, DWORD PTR [rax]","test ecx, ecx","jle 1f","add DWORD PTR [rax], edx",
                 "jmp 2f","1:  cmp ecx, 0x90000000","jbe 2f","lock sub DWORD PTR [rax], edx","2:")
            continue
        if k in ("dec","dec_ref"):
            read(v[0])
            emit("mov "+a+", rax")
            if k=="dec":
                emit("test "+("cl" if win else "dil")+", 1","jnz 2f")
            emit(f"mov eax, DWORD PTR [{a}]","cmp eax, 1","jle 1f",f"sub DWORD PTR [{a}], 1",
                 "jmp 2f","1:  test eax, eax","jz 2f")
            call("lean_dec_ref_cold")
            emit("2:")
            continue
        if k in ("set","field"):
            read(v[0],"r10")
            read(v[2])
            emit(f"mov QWORD PTR [r10+{(24 if k=='set' else 8)+int(v[1])*8}], rax")
            continue
        if k=="get":
            read(v[1])
            emit(f"mov rax, QWORD PTR [rax+{8+8*int(v[2])}]")
        elif k in ("nat","box"):
            emit(f"mov eax, {1+2*int(v[1])}")
        elif k in ("addr","const"):
            x=v[1]
            if k=="const" and declaration(x.encode()) in feed[:len(feed)-len(raw)].splitlines():
                address(prefix+x+"_value")
            else:
                link(x,2)
                emit(f"mov rax, QWORD PTR [rip+{x}]")
        elif k=="once":
            for x,dest in zip(v[1:],regs[:3]):
                address(prefix+x)
                emit(f"mov {dest}, rax")
            link("lean_obj_once_cold")
            emit(f"cmp DWORD PTR [{b}], 1","jne 1f",f"mov rax, QWORD PTR [{a}]","jmp 2f",
                 "1:  call lean_obj_once_cold","2:")
        elif k in ("ctor","clos"):
            objects=int(v[2] if k=="ctor" else v[3])
            size=(8 if k=="ctor" else 24)+objects*8
            tag=245<<24 if k=="clos" else int(v[1])<<24 | objects<<16
            if k=="ctor":
                call("lean_inc_heartbeat")
            emit(f"mov eax, {size+(8 if k=='ctor' else 0)}",f"mov {a}, rax")
            call("lean_alloc_object")
            if k=="ctor":
                emit(f"mov QWORD PTR [rax], {size}","add rax, 8")
            emit("mov DWORD PTR [rax], 1",f"mov DWORD PTR [rax+4], {tag}")
            if k=="clos":
                emit("mov r10, rax")
                if v[1]==name:
                    emit("lea r11, [rip+0b]","mov QWORD PTR [r10+8], r11")
                else:
                    address(v[1])
                    emit("mov QWORD PTR [r10+8], rax")
                emit("mov rax, r10",f"mov DWORD PTR [rax+16], {objects*65536+int(v[2])}")
        elif k in ("apply","call"):
            for j,x in enumerate(v[2]):
                if j<len(regs):
                    read(x,regs[j])
                else:
                    read(x)
                    at=8*(j if win else j-6)
                    emit(f"mov QWORD PTR [rsp+{at}], rax")
            call(("lean_apply_" if k=="apply" else "")+v[1])
        else:
            raise ValueError((i,k))
        emit(f"mov {var(v[0])}, rax")
    read(plan["result"])
    emit("add rsp, 1800","ret")
    if elf:
        out.extend([f".size {name}, .-{name}",'.section .note.GNU-stack,"",@progbits'])
    else:
        emit(".seh_endproc")
    return ("\n".join(out)+"\n").encode(),symrefs
