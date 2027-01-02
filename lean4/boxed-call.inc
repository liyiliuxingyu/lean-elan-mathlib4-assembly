# SPDX-License-Identifier: Apache-2.0
# Native Win64/SysV entry points. The function and each argument are
# consumed. The vector supplied to apply_n/m is borrowed and read-only.
# asm_box_invoke(fn, argc, argv) accepts 0..32 integer/pointer arguments.
# Direct Lean callbacks have at most 16. The larger limit is for the
# compiled top-level wrappers, which can take more inputs than a closure.
box_enter asm_box_invoke,264
    first r11
    second eax
    third r10
    cmp eax,32
    ja .Lbad_invoke
    test r11,r11
    jz .Lbad_invoke
    test eax,eax
    jz .Lready
    test r10,r10
    jz .Lbad_invoke
    mov ecx,eax
.Loutgoing:
    cmp ecx,REG_ARGS
    jbe .Lregisters
    dec ecx
    mov rdx,[r10+rcx*8]
    mov [rsp+HOME+rcx*8-REG_ARGS*8],rdx
    jmp .Loutgoing
.Lregisters:
.ifdef WIN64
    mov rcx,[r10]
    cmp eax,2
    jb .Lready
    mov rdx,[r10+8]
    cmp eax,3
    jb .Lready
    mov r8,[r10+16]
    cmp eax,4
    jb .Lready
    mov r9,[r10+24]
.else
    mov rdi,[r10]
    cmp eax,2
    jb .Lready
    mov rsi,[r10+8]
    cmp eax,3
    jb .Lready
    mov rdx,[r10+16]
    cmp eax,4
    jb .Lready
    mov rcx,[r10+24]
    cmp eax,5
    jb .Lready
    mov r8,[r10+32]
    cmp eax,6
    jb .Lready
    mov r9,[r10+40]
.endif
.Lready:
    call r11
    jmp .Linvoked
.Lbad_invoke:
    arg1 86
    call asm_box_fault
.Linvoked:
box_leave asm_box_invoke,264

.macro apply_direct n
box_enter lean_apply_\n,168
    .set pos,1
    .rept \n
        pull r10,pos,168
        mov [rsp+32+8*(pos-1)],r10
        .set pos,pos+1
    .endr
    arg2 \n
    vector3 [rsp+32]
    call lean_apply_n
box_leave lean_apply_\n,168
.endm
.irp count,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16
    apply_direct \count
.endr

box_enter lean_apply_m,40
    second eax
    cmp eax,16
    jbe .Lbad_many
    call lean_apply_n
    jmp .Lmany
.Lbad_many:
    arg1 87
    call asm_box_fault
.Lmany:
box_leave lean_apply_m,40

# r12 owns the current function, r13d counts unconsumed inputs in r14.
# r15 holds the full vector or the new partial's own capture slots.
.equ TMP_VECTOR,32
.equ PARTIAL,160
.equ TAKE,168
.equ MOVE,172
box_enter lean_apply_n,184,rbx,rbp,r12,r13,r14,r15
    first r12
    second r13d
    third r14
    test r13d,r13d
    jz .Lbad_apply
    test r14,r14
    jz .Lbad_apply
.Lnext:
    test r12,r12
    jz .Lbad_apply
    test r12b,1
    jnz .Lerased
    cmp byte ptr [r12+7],245
    jne .Lbad_apply
    cmp qword ptr [r12+8],0
    je .Lbad_apply
    movzx ebx,word ptr [r12+16]
    movzx ebp,word ptr [r12+18]
    mov eax,ebx
    sub eax,ebp
    jbe .Lbad_apply
    mov [rsp+TAKE],eax
    mov dword ptr [rsp+MOVE],0
    mov qword ptr [rsp+PARTIAL],0
    cmp r13d,eax
    jb .Lpartial
    cmp ebx,16
    ja .Lvector
    lea r15,[rsp+TMP_VECTOR]
    jmp .Lunique
.Lvector:
    lea r10,[rbx*8]
    arg1 r10
    call asm_box_alloc
    mov r15,rax
    jmp .Lunique
.Lpartial:
    lea r10,[rbp+r13]
    arg1 [r12+8]
    arg2 ebx
    arg3 r10
    call lean_alloc_closure
    mov [rsp+PARTIAL],rax
    mov [rsp+TAKE],r13d
    lea r15,[rax+24]
.Lunique:
    cmp dword ptr [r12],1
    sete byte ptr [rsp+MOVE]
.Lcopy:
    xor ebp,ebp
.Lcaptures:
    cmp bp,[r12+18]
    jae .Lsupply
    mov r10,[r12+rbp*8+24]
    mov [r15+rbp*8],r10
    cmp byte ptr [rsp+MOVE],0
    jne .Lmoved
    arg1 r10
    call lean_inc
.Lmoved:
    inc ebp
    jmp .Lcaptures
.Lsupply:
    mov ecx,[rsp+TAKE]
    sub r13d,ecx
.Lappend:
    mov r10,[r14]
    mov [r15+rbp*8],r10
    add r14,8
    inc ebp
    dec ecx
    jnz .Lappend
    # 4.39 callbacks must see the final capture counts. Drop the old
    # function before entering the callback, even for array dispatch
    # and the last reference to a thread-shared function. Save the code
    # pointer before the release, which may unmap the old closure.
    mov rax,[r12+8]
    mov [rsp+176],rax
    arg1 r12
    cmp byte ptr [rsp+MOVE],0
    je .Ldrop
    call asm_box_free
    jmp .Lreleased
.Ldrop:
    call lean_dec
.Lreleased:
    mov rbp,[rsp+PARTIAL]
    test rbp,rbp
    jnz .Lresult
    cmp ebx,16
    ja .Lindirect
    arg1 [rsp+176]
    arg2 ebx
    arg3 r15
    call asm_box_invoke
    mov rbp,rax
    jmp .Lresult
.Lindirect:
    arg1 r15
    call qword ptr [rsp+176]
    mov rbp,rax
    arg1 r15
    call asm_box_free
.Lresult:
    test rbp,rbp
    jz .Lbad_apply
    mov r12,rbp
    test r13d,r13d
    jnz .Lnext
    jmp .Lreturn
.Lerased:
    arg1 [r14]
    call lean_dec
    add r14,8
    dec r13d
    jnz .Lerased
    jmp .Lreturn
.Lbad_apply:
    arg1 88
    call asm_box_fault
.Lreturn:
    mov rax,r12
box_leave lean_apply_n,184,r15,r14,r13,r12,rbp,rbx
