# SPDX-License-Identifier: Apache-2.0
# Entered after WHNF of the major. RAX = major, RDX = rec M z step,
# R8 = validated descriptor. No reduction on a neutral scrutinee.
.Lpe_reduce:
    cmp rax,[r8+BR_LEFT]
    je .Lbr_choose
    cmp byte ptr [rax+7],5
    jne .Lbr_neutral
    mov rcx,[rax+8]
    cmp rcx,[r8+BR_RIGHT]
    jne .Lbr_neutral
    # Own all three components until their consuming applications.
    mov rdi,[rax+16]
    mov [rsp+24],rdi
    call lean_inc
    mov rdi,[rsp+24]
    call lean_inc
    mov rdi,[rsp]
    call lean_inc
    mov rdi,[rsp]
    mov rdi,[rdi+16]
    mov [rsp+8],rdi
    call lean_inc
    mov rdi,[rsp]
    mov rsi,[rsp+24]
    call lean_expr_mk_app              # rec M z step n
    mov [rsp],rax
    mov rdi,[rsp+8]
    mov rsi,[rsp+24]
    call lean_expr_mk_app              # step n
    mov rdi,rax
    mov rsi,[rsp]
    call lean_expr_mk_app
    mov [rsp],rax
    jmp .Lbr_release_major
