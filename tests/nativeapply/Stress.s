# SPDX-License-Identifier: Apache-2.0
# Freestanding regression checks for the native closure runtime.
.include "boxed-abi.inc"
.include "Console.inc"
.equ DEPTH,100000
.equ MANY,65535
.equ SLOTS,8192
.bss
.balign 16
.Lvec: .zero 8*DEPTH
.Lslots: .zero 8*SLOTS
.Lseen: .zero 8
.data
.Lf: .asciz "FAIL runtime assertion "
.Lnl: .asciz "\n"
.Lmsg: .asciz "PASS depth 100000, over 100000, arity 65535, slots 8192, allocations "
.Lend: .asciz ", live 0, pages 0\n"
.balign 8
.Lpersistent:
    .long 0,0xf5000000
    .quad asm_box_identity
    .short 1,0
    .long 0

.macro check condition, code
    j\condition 9f
    arg1 \code
    call asm_stress_fail
9:
.endm
.macro empty
    mov rax,[rip+asm_box_status]
    or rax,[rip+asm_box_status+8]
    check z,1
    mov rax,[rip+asm_box_status+16]
    cmp rax,[rip+asm_box_status+24]
    check e,2
.endm
.macro ctor tag, n, extra
    arg1 \tag
    arg2 \n
    arg3 \extra
    call lean_alloc_ctor
.endm
.macro clos fn, n, fixed
    lea r10,[rip+\fn]
    arg1 r10
    arg2 \n
    arg3 \fixed
    call lean_alloc_closure
.endm
.macro decobj obj
    arg1 \obj
    call lean_dec
.endm
.macro incobj obj
    arg1 \obj
    call lean_inc
.endm

console_entry asm_stress
box_enter asm_stress_fail,32,rbx
    first rbx
    say .Lf
    number rbx
    say .Lnl
    finish 1
box_end asm_stress_fail

box_enter asm_box_identity
    first rax
box_leave asm_box_identity

box_enter asm_check_vector,40
    first r10
    xor ecx,ecx
.Lcompare:
    lea rax,[rcx*2+1]
    cmp [r10+rcx*8],rax
    check e,31
    inc ecx
    cmp ecx,MANY
    jb .Lcompare
    inc qword ptr [rip+.Lseen]
    mov eax,999
box_leave asm_check_vector,40

# The callback returns the next argument as a function for the next
# iteration. The persistent closure is never allocated or deallocated.
box_enter asm_pick_function
    first rax
    inc qword ptr [rip+.Lseen]
box_leave asm_pick_function

box_enter asm_stress,40,rbx,rbp,r12,r13,r14,r15
    # Persistent closure in real (prefix-free) static data.
    lea rbx,[rip+.Lpersistent]
    incobj rbx
    decobj rbx
    arg1 rbx
    call lean_mark_mt
    arg1 rbx
    arg2 17
    call lean_apply_1
    cmp rax,17
    check e,3
    cmp dword ptr [rbx],0
    check e,4
    empty

    # One shared leaf, two incoming edges, a 100k-deep chain, and an
    # independent reference kept until after the root has been dropped.
    ctor 0,0,0
    mov r12,rax
    incobj r12
    incobj r12
    ctor 1,2,0
    mov [rax+8],r12
    mov [rax+16],r12
    mov r13,rax
    mov ebp,DEPTH
.Lchain:
    ctor 2,1,0
    mov [rax+8],r13
    mov r13,rax
    dec ebp
    jnz .Lchain
    cmp qword ptr [rip+asm_box_status],DEPTH+2
    check e,5
    arg1 r13
    call lean_mark_mt
    arg1 r13
    call lean_mark_mt
    cmp dword ptr [r12],-3
    check e,6
    decobj r13
    cmp dword ptr [r12],-1
    check e,7
    decobj r12
    empty

    # Fill pages, free alternate slots, reuse the freed slots and verify
    # every marker. Vary the class to exercise all eight page lists.
    lea r12,[rip+.Lslots]
    xor ebp,ebp
.Lfill:
    call asm_make_slot
    inc ebp
    cmp ebp,SLOTS
    jb .Lfill
    mov r13,[rip+asm_box_status+8]
    cmp r13,8
    check a,8
    xor ebp,ebp
.Lholes:
    decobj [r12+rbp*8]
    add ebp,2
    cmp ebp,SLOTS
    jb .Lholes
    xor ebp,ebp
.Lreuse:
    call asm_make_slot
    add ebp,2
    cmp ebp,SLOTS
    jb .Lreuse
    cmp r13,[rip+asm_box_status+8]
    check e,9
    mov ebp,SLOTS
.Lverify:
    dec ebp
    mov r14,[r12+rbp*8]
    lea rax,[rbp*2+1]
    cmp [r14+8],rax
    check e,10
    decobj r14
    test ebp,ebp
    jnz .Lverify
    empty

    # Maximum constructor payload. Ensure scalar bytes are never treated
    # as outgoing edges. A non-scalar final field is destroyed as usual.
    ctor 243,255,1023
    mov r12,rax
    cmp word ptr [rax+6],0xf3ff
    check e,11
    mov qword ptr [rax+2048],0
    mov byte ptr [rax+3070],0xaa
    ctor 1,0,0
    mov [r12+2040],rax
    decobj r12
    empty

    # Sticky reference counts. Restore a synthetic count only in this
    # single-owner harness, after checking the exact threshold behaviour.
    ctor 0,0,0
    mov r12,rax
    mov dword ptr [r12],0x7fffffff
    incobj r12
    cmp dword ptr [r12],0x80000000
    check e,12
    incobj r12
    decobj r12
    cmp dword ptr [r12],0x80000000
    check e,13
    mov dword ptr [r12],0x90000000
    incobj r12
    decobj r12
    cmp dword ptr [r12],0x90000000
    check e,14
    mov dword ptr [r12],0xa0000000
    decobj r12
    cmp dword ptr [r12],0xa0000000
    check e,15
    incobj r12
    cmp dword ptr [r12],0x9fffffff
    check e,16
    mov dword ptr [r12],0xa0000001
    decobj r12
    cmp dword ptr [r12],0xa0000002
    check e,17
    mov dword ptr [r12],1
    decobj r12
    empty

    # Maximal 16-bit arity. Both a 65534-capture partial application
    # and its callback scratch vector are larger than one page.
    lea r12,[rip+.Lvec]
    xor ebp,ebp
.Linit:
    lea rax,[rbp*2+1]
    mov [r12+rbp*8],rax
    inc ebp
    cmp ebp,MANY
    jb .Linit
    clos asm_check_vector,MANY,0
    arg1 rax
    arg2 MANY-1
    arg3 r12
    call lean_apply_m
    cmp dword ptr [rax+16],0xfffeffff
    check e,18
    mov r13,rax
    arg1 r13
    call lean_mark_mt
    arg1 r13
    arg2 MANY*2-1
    call lean_apply_1
    cmp rax,999
    check e,19
    empty
    clos asm_check_vector,MANY,0
    arg1 rax
    arg2 MANY
    arg3 r12
    call lean_apply_m
    cmp rax,999
    check e,20
    cmp qword ptr [rip+.Lseen],2
    check e,21
    empty
    xor ebp,ebp
.Limmutable:
    lea rax,[rbp*2+1]
    cmp [r12+rbp*8],rax
    check e,22
    inc ebp
    cmp ebp,MANY
    jb .Limmutable

    # Over-application without recursive stack growth. Every argument
    # except the last is itself the next unary persistent closure.
    lea r13,[rip+.Lpersistent]
    lea r10,[rip+asm_pick_function]
    mov [r13+8],r10
    xor ebp,ebp
.Lpush:
    mov [r12+rbp*8],r13
    inc ebp
    cmp ebp,DEPTH-1
    jb .Lpush
    mov qword ptr [r12+rbp*8],12345
    arg1 r13
    arg2 DEPTH
    arg3 r12
    call lean_apply_m
    cmp rax,12345
    check e,23
    cmp qword ptr [rip+.Lseen],DEPTH+2
    check e,24
    empty
    say .Lmsg
    number [rip+asm_box_status+16]
    say .Lend
    finish 0
box_end asm_stress

# Called only by asm_stress. Index in rbp, table in r12.
box_enter asm_make_slot,40
    mov eax,ebp
    shr eax,1
    and eax,7
    lea r10,[rip+.Lwidths]
    movzx r11d,byte ptr [r10+rax]
    ctor 0,r11d,0
    lea r10,[rbp*2+1]
    mov [rax+8],r10
    mov [r12+rbp*8],rax
box_leave asm_make_slot,40
.data
.Lwidths: .byte 1,2,6,14,30,62,126,254
box_stack_note
