# SPDX-License-Identifier: Apache-2.0
# Input RDX = J A [p] M f, RSI = evidence, RCX = verified rule.
# Compute f x [hx] only for a saturated constructor of the same family
# and universe. Keep the WHNF alive until the field references are owned.
.Lw_reduce:
    sub rsp,40
    mov [rsp],rdx
    mov [rsp+8],rcx
    mov rdi,rsi
    call .Lwhnf
    test rax,rax
    jz .Lw_done
    mov [rsp+16],rax
    mov qword ptr [rsp+32],0
    mov rcx,[rsp+8]
    mov r8,[rcx+J_FAMILY]
    cmp qword ptr [rcx+J_KIND],J_REFLECT
    je .Lw_two
    cmp qword ptr [rcx+J_ARITY],4
    je .Lw_field
    cmp qword ptr [rcx+J_ARITY],5
    jne .Lw_neutral
.Lw_two:
    cmp byte ptr [rax+7],5
    jne .Lw_neutral
    mov rdx,[rax+16]                   # hx
    mov [rsp+32],rdx
    mov rax,[rax+8]
.Lw_field:
    cmp byte ptr [rax+7],5
    jne .Lw_neutral
    mov rdx,[rax+16]                   # x
    mov [rsp+24],rdx
    mov rax,[rax+8]
    cmp qword ptr [rcx+J_ARITY],4
    je .Lw_parent
    cmp byte ptr [rax+7],5             # p
    jne .Lw_neutral
    mov rax,[rax+8]
.Lw_parent:
    cmp byte ptr [rax+7],5             # A
    jne .Lw_neutral
    mov rax,[rax+8]
    # J_REFLECT carries a branch descriptor, not an IX family. The
    # layouts are independent even though both have a single constructor.
    mov rdx,[r8+IX_CTOR]
    cmp qword ptr [rcx+J_KIND],J_REFLECT
    cmove rdx,[r8+BR_LEFT]
    cmp rax,rdx
    jne .Lw_neutral
    mov rdx,[rsp]
    mov rdi,[rdx+16]
    mov [rsp],rdi
    call lean_inc
    mov rdi,[rsp+24]
    call lean_inc
    mov rdi,[rsp]
    mov rsi,[rsp+24]
    call lean_expr_mk_app
    mov [rsp],rax
    mov rdi,[rsp+32]
    test rdi,rdi
    jz .Lw_release
    call lean_inc
    mov rdi,[rsp]
    mov rsi,[rsp+32]
    call lean_expr_mk_app
    mov [rsp],rax
    jmp .Lw_release
.Lw_neutral:
    mov qword ptr [rsp],0
.Lw_release:
    mov rdi,[rsp+16]
    call lean_dec
    mov rax,[rsp]
.Lw_done:
    add rsp,40
    ret
