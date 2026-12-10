# SPDX-License-Identifier: Apache-2.0
# Offline Linux x86-64 tests. Persistent nodes except the two boxed alias cases.
.intel_syntax noprefix
.data
.p2align 3
.macro leaf name, kind, payload, data
\name: .long 0; .word 0; .byte 1, \kind; .quad \payload, \data
.endm
.macro fork name,left,right
\name: .long 0; .word 0; .byte 2, 2; .quad \left, \right, 0x20000000111
.endm
leaf .Lone,1,1,0x10000000001
leaf .Lparam,4,1,0x200000001
leaf .Lmeta,5,1,0x100000002
leaf .Lparam_copy,4,1,0x200000001
leaf .Lone_copy,1,1,0x10000000001
leaf .Ltwo,1,.Lone,0x20000000001
leaf .Lsucc_param,1,.Lparam,0x10200000001
leaf .Lsucc_meta,1,.Lmeta,0x10100000002
fork .Lmax,.Lone,.Lparam
fork .Lmax_copy,.Lone_copy,.Lparam_copy
fork .Lleft_diff,.Lmeta,.Lparam
fork .Lright_diff,.Lone,.Lmeta
.Limax: .long 0; .word 0; .byte 2, 3; .quad .Lone,.Lparam,0x20000000111
.Lslots: .quad 1,.Lone,.Lmax,.Limax,.Lparam,.Lmeta
.Lpredicates:
.irp name,isZero,isSucc,isMax,isIMax,isMaxIMax,isParam,isMVar
    .quad l_Lean_Level_\name
.endr
.Lmasks: .byte 1,2,20,24,32,64
.Lranks: .byte 1,7,9,11,3,5
.bss
.Lticks: .skip 8
.text
.globl _start
_start:
    xor r12d, r12d
.Lrank:
    lea rax, [rip + .Lslots]
    mov rbx, [rax + r12*8]
    mov rdi, rbx
    call l_Lean_Level_ctorToNat___boxed
    lea rcx, [rip + .Lranks]
    cmp al, [rcx + r12]
    jne .Lfail
    xor r13d, r13d
    xor ebp, ebp
.Lpredicate:
    mov rdi, rbx
    lea rcx, [rip + .Lpredicates]
    call [rcx + r13*8]
    test al, al
    jz .Lnext
    bts ebp, r13d
.Lnext:
    inc r13d
    cmp r13d, 7
    jb .Lpredicate
    lea rcx, [rip + .Lmasks]
    cmp bpl, [rcx + r12]
    jne .Lfail
    inc r12d
    cmp r12d, 6
    jb .Lrank

.macro compare left,right,expected,ticks
    lea rdi, [rip + \left]
    lea rsi, [rip + \right]
    mov qword ptr [rip + .Lticks], 0
    call lean_level_eq
    cmp al, \expected
    jne .Lfail
    cmp qword ptr [rip + .Lticks], \ticks
    jne .Lfail
.endm
compare .Lmax,.Lmax,1,2
compare .Lmax,.Lmax_copy,1,10
compare .Lmax,.Limax,0,0
compare .Lmax,.Lright_diff,0,6
compare .Lmax,.Lleft_diff,0,4
compare .Lparam,.Lparam_copy,1,2
compare .Lone,.Lsucc_param,0,4
compare .Lone,.Ltwo,0,4

.macro explicit node,expected,ticks
    lea rdi, [rip + \node]
    mov qword ptr [rip + .Lticks], 0
    call l_Lean_Level_isExplicit
    cmp al, \expected
    jne .Lfail
    cmp qword ptr [rip + .Lticks], \ticks
    jne .Lfail
.endm
explicit .Lone,1,0
explicit .Lsucc_param,0,2
explicit .Lsucc_meta,0,1
explicit .Lmax,0,0

    # Both arguments alias a shared object with one extra reference in our fixture.
    mov dword ptr [rip + .Lone], 3
    lea rdi, [rip + .Lone]
    mov rsi, rdi
    call l_Lean_Level_beq___boxed
    cmp eax, 3
    jne .Lfail
    cmp dword ptr [rip + .Lone], 1
    jne .Lfail
    xor edi, edi
    jmp .Lexit
.Lfail:
    mov edi, 1
.Lexit:
    mov eax, 60
    syscall

.globl lean_inc_heartbeat
lean_inc_heartbeat:
    inc qword ptr [rip + .Lticks]
    ret
.globl lean_inc_ref_cold, lean_dec_ref_cold
lean_inc_ref_cold:
lean_dec_ref_cold:
    jmp .Lfail
.section .note.GNU-stack,"",@progbits
