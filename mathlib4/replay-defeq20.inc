# SPDX-License-Identifier: Apache-2.0
# Compare two already well-typed endpoints at the same type, using structural
# congruence and weak-head beta and zeta reduction. This relation is one-sided
# evidence of convertibility. It must never be used to type an unchecked term.
#
# A closure carries a serialized expression and its lexical environment.
# Pending arguments are closures too. Their links form the application spine,
# then become environment links when beta reduction consumes the arguments.
# Binder comparison extends both environments with one shared neutral key.
.equ D20_EXPR, 0
.equ D20_ENV, 8
.equ D20_NEXT, 16
# A pending cell stores 0 (ordinary expression), 1 (fresh variable with
# identity EXPR), or a private pointer to an extra argument for composition.
# On return only a neutral head uses KEY, for its final variable identity.
.equ D20_KEY, 24
.equ D20_CELL, 32
.equ D20_POOL, D20_CELL*256

# rdi and rsi are serialized pointers in the same lexical context.
# Scratch allocations are scoped to this check. Each recursive comparison
# restores the cursor r15 on return so independent siblings reuse storage.
.Ldefeq20:
    push rbx
    push r15
    sub rsp, D20_POOL+8
    mov r15, rsp
    lea rbx, [rsp+D20_POOL]
    mov rdx, rsi
    xor esi, esi
    xor ecx, ecx
    mov r8d, BINDERS
    call .Lcompare20
    add rsp, D20_POOL+8
    pop r15
    pop rbx
    ret

# Evaluate the head of a local copy of a closure, keeping unevaluated
# arguments. On success EXPR is a mapped head or NULL for a neutral variable.
.Lhead20:
    push rbp
    mov rbp, rdi
    mov qword ptr [rbp+D20_NEXT], 0
    jmp .Lactivate21
.Lresume21:
    push rbp
    mov rbp, rdi
.Lhead_loop20:
    sub dword ptr [r13+FUEL], 1
    js .Lhead_fail20
    mov rsi, [rbp+D20_EXPR]
    call .Lexpr
    test rax, rax
    jz .Lhead_fail20
    movzx ecx, byte ptr [rax+7]
    test ecx, ecx
    jz .Lvariable20
    cmp ecx, 4
    je .Lconstant_head21
    cmp ecx, 5
    je .Lapply20
    cmp ecx, 6
    je .Llambda20
    cmp ecx, 8
    je .Llet20
    cmp ecx, 10
    je .Lmetadata20
.Lhead_ready20:
    mov [rbp+D20_EXPR], rax
    mov eax, 1
    pop rbp
    ret
.Lhead_fail20:
    xor eax, eax
    pop rbp
    ret
.Lmetadata20:
    mov rcx, [rax+16]
    mov [rbp+D20_EXPR], rcx
    jmp .Lhead_loop20
.Lapply20:
    cmp r15, rbx
    jae .Lhead_fail20
    mov qword ptr [r15+D20_KEY], 0
    mov rcx, [rax+16]                 # unevaluated argument
    mov [r15+D20_EXPR], rcx
    mov rcx, [rbp+D20_ENV]
    mov [r15+D20_ENV], rcx
    mov rcx, [rbp+D20_NEXT]
    mov [r15+D20_NEXT], rcx
    mov [rbp+D20_NEXT], r15
    add r15, D20_CELL
    mov rcx, [rax+8]
    mov [rbp+D20_EXPR], rcx
    jmp .Lhead_loop20
.Llambda20:
    mov rcx, [rbp+D20_NEXT]
    test rcx, rcx
    jz .Lhead_ready20
    # Pop an argument, preserving its own environment, and bind it to #0.
    mov rdx, [rcx+D20_NEXT]
    mov [rbp+D20_NEXT], rdx
    mov rdx, [rbp+D20_ENV]
    mov [rcx+D20_NEXT], rdx
    mov [rbp+D20_ENV], rcx
    mov rcx, [rax+24]
    mov [rbp+D20_EXPR], rcx
    jmp .Lhead_loop20
.Llet20:
    cmp r15, rbx
    jae .Lhead_fail20
    mov qword ptr [r15+D20_KEY], 0
    mov rcx, [rax+24]                 # let value, captured outside its binder
    mov [r15+D20_EXPR], rcx
    mov rcx, [rbp+D20_ENV]
    mov [r15+D20_ENV], rcx
    mov [r15+D20_NEXT], rcx
    mov [rbp+D20_ENV], r15
    add r15, D20_CELL
    mov rcx, [rax+32]
    mov [rbp+D20_EXPR], rcx
    jmp .Lhead_loop20
.Lvariable20:
    mov rdx, [rax+8]
    test dl, 1
    jz .Lhead_fail20
    mov rcx, [rbp+D20_ENV]
.Lbinding20:
    test rcx, rcx
    jz .Louter20
    cmp rdx, 1
    je .Lbound20
    sub rdx, 2                         # boxed de Bruijn index
    mov rcx, [rcx+D20_NEXT]
    jmp .Lbinding20
.Lbound20:
    mov rax, [rcx+D20_EXPR]
    mov [rbp+D20_EXPR], rax
    mov rax, [rcx+D20_ENV]
    mov [rbp+D20_ENV], rax
    mov rax, [rcx+D20_KEY]
    mov [rbp+D20_KEY], rax
    jmp .Lactivate21
.Louter20:
    mov rax, rdx
    shr rax, 1
    cmp rax, r14
    jae .Lhead_fail20
.Lsave_key20:
    mov [rbp+D20_KEY], rdx
    xor eax, eax
    jmp .Lhead_ready20

# Compare (rdi, rsi) and (rdx, rcx) expression/environment pairs at depth r8d.
.equ D20_A, 0
.equ D20_B, D20_CELL
.equ D20_DEPTH, 2*D20_CELL
.Lcompare20:
    xor r9d, r9d
    xor r10d, r10d
.Lcompare_cells21:
    test r8d, r8d
    jz .Ldepth20
    push r15
    sub rsp, 2*D20_CELL+16
    dec r8d
    mov [rsp+D20_DEPTH], r8d
    mov [rsp+D20_A+D20_KEY], r9
    mov [rsp+D20_B+D20_KEY], r10
    mov [rsp+D20_A+D20_EXPR], rdi
    mov [rsp+D20_A+D20_ENV], rsi
    mov [rsp+D20_B+D20_EXPR], rdx
    mov [rsp+D20_B+D20_ENV], rcx
    mov rdi, rsp
    call .Lhead20
    test eax, eax
    jz .Lcompare_no20
    lea rdi, [rsp+D20_B]
    call .Lhead20
    test eax, eax
    jz .Lcompare_no20
.Lheads_ready21:
    mov rdi, [rsp+D20_A+D20_EXPR]
    mov rdx, [rsp+D20_B+D20_EXPR]
    test rdi, rdi
    jnz .Lnode20
    test rdx, rdx
    jnz .Leta_right21
    mov rax, [rsp+D20_A+D20_KEY]
    cmp rax, [rsp+D20_B+D20_KEY]
    jne .Lcompare_no20
    jmp .Larguments20
.Lnode20:
    test rdx, rdx
    jz .Leta_left21
    movzx eax, byte ptr [rdi+7]
    cmp al, [rdx+7]
    jne .Leta_mismatch21
    cmp eax, 7
    je .Lbinder20
    cmp eax, 6
    je .Lbinder20
    cmp eax, 4
    je .Lconstant20
    cmp eax, 3                         # Sort with the same level
    je .Lfirst20
    cmp eax, 9                         # Literal with the same value object
    jne .Lcompare_no20
    jmp .Lfirst20
.Lconstant20:
    mov rcx, [rdi+16]                  # same complete universe list
    cmp rcx, [rdx+16]
    jne .Lcompare_no20
.Lfirst20:
    mov rcx, [rdi+8]
    cmp rcx, [rdx+8]
    jne .Lcompare_no20
    jmp .Larguments20
.Lbinder20:
    mov rsi, [rsp+D20_A+D20_ENV]
    mov rcx, [rsp+D20_B+D20_ENV]
    mov rdi, [rdi+16]
    mov rdx, [rdx+16]
    mov r8d, [rsp+D20_DEPTH]
    call .Lcompare20
    test eax, eax
    jz .Lcompare_no20
    lea rax, [r15+2*D20_CELL]
    cmp rax, rbx
    ja .Lcompare_no20
    mov rsi, r15
    lea rcx, [r15+D20_CELL]
    mov r15, rax
    mov [rsi+D20_EXPR], rsi            # one fresh variable for both binders
    mov [rcx+D20_EXPR], rsi
    mov qword ptr [rsi+D20_ENV], 0
    mov qword ptr [rcx+D20_ENV], 0
    mov qword ptr [rsi+D20_KEY], 1
    mov qword ptr [rcx+D20_KEY], 1
    mov rdi, [rsp+D20_A+D20_ENV]
    mov rdx, [rsp+D20_B+D20_ENV]
    mov [rsi+D20_NEXT], rdi
    mov [rcx+D20_NEXT], rdx
    mov rdi, [rsp+D20_A+D20_EXPR]
    mov rdx, [rsp+D20_B+D20_EXPR]
    mov rdi, [rdi+24]
    mov rdx, [rdx+24]
    mov r8d, [rsp+D20_DEPTH]
    call .Lcompare20
    test eax, eax
    jz .Lcompare_no20
.Larguments20:
    mov rax, [rsp+D20_A+D20_NEXT]
    mov r9, [rsp+D20_B+D20_NEXT]
    test rax, rax
    jz .Larguments_end20
    test r9, r9
    jz .Lcompare_no20
    mov rdi, [rax+D20_EXPR]
    mov rsi, [rax+D20_ENV]
    mov rdx, [r9+D20_EXPR]
    mov rcx, [r9+D20_ENV]
    mov r10, [r9+D20_KEY]
    mov r11, [rax+D20_KEY]
    mov rax, [rax+D20_NEXT]
    mov r9, [r9+D20_NEXT]
    mov [rsp+D20_A+D20_NEXT], rax
    mov [rsp+D20_B+D20_NEXT], r9
    mov r8d, [rsp+D20_DEPTH]
    mov r9, r11
    call .Lcompare_cells21
    test eax, eax
    jnz .Larguments20
    jmp .Lcompare_done20
.Larguments_end20:
    test r9, r9
    sete al
    movzx eax, al
    jmp .Lcompare_done20
.Lcompare_no20:
    xor eax, eax
.Lcompare_done20:
    add rsp, 2*D20_CELL+16
    pop r15
    ret
.Ldepth20:
    xor eax, eax
    ret

.include "replay-defeq21.inc"
