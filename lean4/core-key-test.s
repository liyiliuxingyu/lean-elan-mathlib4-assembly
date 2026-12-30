# SPDX-License-Identifier: Apache-2.0
# Exercise the internal lookup paths without exporting test entry points.
# Force all keys into a single set. Work only with native constructors.
.equ KC_SLOTS,1
.equ KO_SLOTS,0
.equ KW_SLOTS,1
.include "lean4/core-check.s"
.intel_syntax noprefix
.text

.macro numbered
    xor edx,edx
    xor ecx,ecx
    xor r8d,r8d
    xor r9d,r9d
    lea r10,[rip+.Lempty_index]
    enter_check
.endm
.macro keep offset
    mov rdi,[r13+\offset]
    call lean_inc
.endm
.macro app dest,fn,arg
    keep \fn
    keep \arg
    mov rdi,[r13+\fn]
    mov rsi,[r13+\arg]
    call lean_expr_mk_app
    mov [r13+\dest],rax
.endm
.macro drop offset
    mov rdi,[r13+\offset]
    call lean_dec
.endm
.macro weigh which,offset
    mov rdi,[r13+\offset]
    xor esi,esi
    mov ebx,r15d
    call \which
    sub ebx,r15d
.endm
.macro whnf offset,want
    weigh .Lwhnf,\offset
    cmp rax,[r13+\want]
    jne .Lkey_failure
    mov rdi,rax
    call lean_dec
.endm

.globl _start
_start:
    sub rsp,192
    mov r13,rsp
    # a = Prop, b = Type, f = fun x : Type => x, g = fun _ : Prop => Type
    mov edi,1
    call lean_expr_mk_sort
    mov [r13],rax
    mov edi,1
    call lean_level_mk_succ
    mov rdi,rax
    call lean_expr_mk_sort
    mov [r13+8],rax
    keep 8
    mov edi,1
    call lean_expr_mk_bvar
    mov rdx,rax
    mov rsi,[r13+8]
    mov edi,1
    xor ecx,ecx
    call lean_expr_mk_lambda
    mov [r13+16],rax
    keep 0
    keep 8
    mov rdx,[r13+8]
    mov rsi,[r13]
    mov edi,1
    xor ecx,ecx
    call lean_expr_mk_lambda
    mov [r13+24],rax

    app 32,16,0
    app 40,16,0
    app 48,16,8
    app 56,24,0
    mov edi,1
    call lean_expr_mk_bvar
    mov [r13+64],rax
    app 72,16,64
    call .Lkeys
    # A second check has no access to the first one's entries.
    call .Lkeys
    call .Lfull_bank
    call .Lsyntax_checks
    .irp offset,72,64,56,48,40,32,24,16,8,0
        drop \offset
    .endr
    mov r12d,19
    call asm_live_objects
    test rax,rax
    jnz .Lkey_failure
    xor r12d,r12d
.Lkey_failure:
    mov edi,r12d
    mov eax,60
    syscall

.Lkeys:
    numbered
    mov r12d,2
    mov rax,[r13+32]
    cmp rax,[r13+40]
    je .Lkey_failure
    # Exhaust a visit before beta reduction. A failed reduction may
    # neither populate a slot nor prevent an ordinary retry.
    mov r15d,1
    weigh .Lwhnf,32
    test rax,rax
    jnz .Lkey_failure
    cmp qword ptr [rbp+KW_MASK],0
    jne .Lkey_failure
    mov r15d,CACHE_CHECK_VISITS
    mov r12d,3
    whnf 32,0
    cmp ebx,1
    jbe .Lkey_failure
    # Two different constructors with the same ordered child pointers.
    mov r12d,4
    whnf 40,0
    cmp ebx,1
    jne .Lkey_failure
    # A changed argument or head must miss, even on a forced collision.
    mov r12d,5
    whnf 48,8
    cmp ebx,1
    jbe .Lkey_failure
    mov r12d,6
    whnf 56,8
    cmp ebx,1
    jbe .Lkey_failure
    # A loose variable excludes the application on every occurrence.
    mov r12d,7
    .rept 2
        whnf 72,64
        cmp ebx,1
        jbe .Lkey_failure
    .endr
    # WHNF is not an inferred type. The independent inference cache
    # must validate the argument and its domain on a miss.
    mov r12d,8
    weigh .Linfer,32
    test rax,rax
    jz .Lkey_failure
    cmp ebx,1
    jbe .Lkey_failure
    mov [r13+80],rax
    mov r12d,9
    weigh .Linfer,40
    cmp ebx,1
    jne .Lkey_failure
    cmp rax,[r13+80]
    jne .Lkey_failure
    mov rdi,rax
    call lean_dec
    drop 80
    mov r12d,10
    .irp offset,48,56
        weigh .Linfer,\offset
        test rax,rax
        jnz .Lkey_failure
        cmp ebx,1
        jbe .Lkey_failure
    .endr
    leave_check

.Lfull_bank:
    numbered
    mov r12d,11
    # Eight fresh Prop objects are structurally equal but pointer distinct.
    # Drop each external argument, then release keys before table cleanup.
    .irp offset,96,104,112,120,128,136,144,152
        mov edi,1
        call lean_expr_mk_sort
        mov [r13+88],rax
        app \offset,16,88
        whnf \offset,88
        cmp ebx,1
        jbe .Lkey_failure
        drop 88
    .endr
    mov r12d,12
    .irp offset,96,104,112,120,128,136,144,152
        weigh .Lwhnf,\offset
        cmp ebx,1
        jne .Lkey_failure
        mov rdx,[r13+\offset]
        cmp rax,[rdx+16]
        jne .Lkey_failure
        mov rdi,rax
        call lean_dec
    .endr
    mov r12d,13
    .rept 2
        whnf 32,0
        cmp ebx,1
        jbe .Lkey_failure
    .endr
    mov r12d,14
    .irp offset,96,104,112,120,128,136,144,152
        weigh .Lwhnf,\offset
        cmp ebx,1
        jne .Lkey_failure
        mov rdi,rax
        call lean_dec
        drop \offset
    .endr
    leave_check

# Borrow the original Prop, Type, identity, applications and loose variable.
# No inference or reduction result is inserted by a syntax comparison.
.macro same left,right,want=1,which=.Lsyntactic
    mov rdi,[r13+\left]
    mov rsi,[r13+\right]
    xor edx,edx
    call \which
    cmp eax,\want
    jne .Lkey_failure
.endm
.Lsyntax_checks:
    numbered
    mov r12d,20
    same 32,40
    same 32,48,0
    same 32,56,0

    # Construct a second lambda with a fresh #0, and compare under
    # binders. Neither the lambda nor the child variable is shared.
    mov edi,1
    call lean_expr_mk_bvar
    mov [r13+80],rax
    mov edi,3
    call lean_expr_mk_bvar
    mov [r13+88],rax
    same 64,80
    same 64,88,0
    .irp slot,80,88
        keep 8
        keep \slot
        mov rdx,[r13+\slot]
        mov rsi,[r13+8]
        mov edi,1
        xor ecx,ecx
        call lean_expr_mk_lambda
        mov [r13+16+\slot],rax
    .endr
    mov r12d,21
    same 16,96
    same 16,104,0
    app 112,96,0
    same 32,112
    same 32,112,1,.Lequal
    cmp qword ptr [rbp+KW_MASK],0
    jne .Lkey_failure
    cmp qword ptr [rbp+KC_MASK],0
    jne .Lkey_failure

    # Same spelling and levels still do not give two independently
    # allocated constants the identity of a checked environment key.
    mov r12d,22
    .irp slot,120,128
        mov edi,1
        mov esi,1
        call lean_expr_mk_const
        mov [r13+\slot],rax
    .endr
    same 120,120
    same 120,128,0
    app 136,120,0
    app 144,128,0
    same 136,144,0

    # Simulate a low-word hash collision of distinct sorts in a
    # separate, unshared object. Full conversion must still reject.
    mov r12d,23
    mov edi,1
    call lean_expr_mk_sort
    mov [r13+152],rax
    mov rdx,[r13+8]
    mov ecx,[rdx+16]
    mov [rax+16],ecx
    same 152,8,0
    same 152,8,0,.Lequal
    # A different hash may miss the shortcut. Normal conversion can
    # still prove the two Prop instances equal.
    same 152,0,1,.Lequal

    # Consume the last visit before descending. Check a stack refusal
    # and a saturated intermediate depth through the same internal ABI.
    mov r12d,24
    mov r15d,1
    same 32,112,0
    test r15d,r15d
    jnz .Lkey_failure
    mov r15d,64
    mov [r13+160],r14
    mov r14,rsp
    same 32,112,0
    mov r14,[r13+160]
    test r15d,r15d
    jnz .Lkey_failure
    mov r12d,25
    mov r15d,64
    mov rdi,[r13+112]
    movzx ecx,byte ptr [rdi+6]
    lea rax,[rdi+rcx*8+12]
    mov [r13+168],rax
    mov bl,[rax]
    mov byte ptr [rax],255
    call .Lwhnf
    test rax,rax
    jnz .Lkey_failure
    mov rax,[r13+168]
    mov [rax],bl
    test r15d,r15d
    jnz .Lkey_failure
    .irp slot,152,144,136,128,120,112,104,96,88,80
        drop \slot
    .endr
    leave_check

.section .rodata
.balign 8
.Lempty_index:
    .quad 0
.section .note.GNU-stack,"",@progbits
