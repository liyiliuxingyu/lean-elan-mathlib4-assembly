# SPDX-License-Identifier: Apache-2.0
# Compare two reified levels for the private family/rule interner. Use
# exactly the kernel's structural test, including complete numeric names.
.globl asm_core_same_level
.hidden asm_core_same_level
.type asm_core_same_level,@function
asm_core_same_level:
    push r14
    push r15
    sub rsp,8
    lea r14,[rsp-262144]
    mov r15d,100000
    call .Llevel_structural
    add rsp,8
    pop r15
    pop r14
    ret
.size asm_core_same_level,.-asm_core_same_level

# RDI = WHNF of a function, RSI = its borrowed final argument, RCX = rule
# table. The six arguments and the registered eliminator are required.
# Permit the K rule only for identical endpoints (pointer identity or the
# very same bound variable). Otherwise require an actual constructor.
# Return an owned minor premise, or null if the term is stuck.
.Lreduce_indexed:
    guard .Lno
    cmp byte ptr [rdi+7],5
    jne .Lno
    mov r10,[rdi+16]                   # right endpoint
    mov rdi,[rdi+8]
    cmp byte ptr [rdi+7],5
    jne .Lno
    mov r8,[rdi+16]                     # minor premise
.rept 2
    mov rdi,[rdi+8]
    cmp byte ptr [rdi+7],5
    jne .Lno
.endr
    mov r11,[rdi+16]                   # left endpoint
    mov rdi,[rdi+8]
    cmp byte ptr [rdi+7],5
    jne .Lno
    mov rdi,[rdi+8]
    mov r9,[rcx]
    add rcx,8
.Lj_search:
    test r9,r9
    jz .Lno
    guard .Lno
    cmp [rcx+J_FN],rdi
    je .Lj_found
    add rcx,J_BYTES
    dec r9
    jmp .Lj_search
.Lj_found:
    cmp r10,r11
    je .Lj_same
    cmp byte ptr [r10+7],0
    jne .Lj_constructor
    cmp byte ptr [r11+7],0
    jne .Lj_constructor
    mov rax,[r10+8]
    cmp rax,[r11+8]
    jne .Lj_constructor
.Lj_same:
    mov rdi,r8
    jmp .Lretain_expr
.Lj_constructor:
    sub rsp,24
    mov [rsp],r8
    mov rax,[rcx+J_FAMILY]
    mov rax,[rax+IX_CTOR]
    mov [rsp+8],rax
    mov rdi,rsi
    call .Lwhnf
    test rax,rax
    jz .Lj_done
    mov [rsp+16],rax
    mov rdi,rax
    mov rsi,[rsp+8]
    mov ecx,2
    xor edx,edx
    call .Lrecord_arg
    test rax,rax
    jz .Lj_stuck
    mov rdi,[rsp]
    call lean_inc
    jmp .Lj_release
.Lj_stuck:
    mov qword ptr [rsp],0
.Lj_release:
    mov rdi,[rsp+16]
    call lean_dec
    mov rax,[rsp]
.Lj_done:
    add rsp,24
    ret
