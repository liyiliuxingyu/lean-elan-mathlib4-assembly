# SPDX-License-Identifier: Apache-2.0
# Enter with the same frame as .Lbranch_reduce. The major in RAX
# is owned until .Lbr_release_major. Only an exact, saturated constructor
# of this instance may choose a branch. The parameters are already typed.
.Lvx_reduce:
    cmp byte ptr [rax+7],5
    jne .Lbr_neutral
    mov r9,[rax+8]
    cmp qword ptr [r8+IX_PARAMS],5
    je .Lvx_sum
    # none A or nil A, otherwise some A x or cons A x xs.
    cmp r9,[r8+IX_CTOR]
    je .Lvx_left
    cmp byte ptr [r9+7],5
    jne .Lbr_neutral
    cmp qword ptr [r8+IX_FORM],VX_LIST
    je .Lvx_list
    mov r9,[r9+8]
    cmp r9,[r8+IX_ALT]
    jne .Lbr_neutral
    jmp .Lvx_field
.Lvx_sum:
    # inl A B x or inr A B y
    cmp byte ptr [r9+7],5
    jne .Lbr_neutral
    mov r9,[r9+8]
    cmp byte ptr [r9+7],5
    jne .Lbr_neutral
    mov r9,[r9+8]
    cmp r9,[r8+IX_ALT]
    je .Lvx_field
    cmp r9,[r8+IX_CTOR]
    jne .Lbr_neutral
    mov rdx,[rdx+8]
.Lvx_field:
    mov rcx,[rax+16]
    mov [rsp+24],rcx
    jmp .Lbr_take
.Lvx_left:
    mov rdx,[rdx+8]
    jmp .Lbr_take

.Lvx_list:
    mov rcx,[r9+8]
    cmp byte ptr [rcx+7],5
    jne .Lbr_neutral
    mov rcx,[rcx+8]
    cmp rcx,[r8+IX_ALT]
    jne .Lbr_neutral
    # (rec A M n c) (cons A x xs) = c x xs (rec A M n c xs).
    # Construct the recursive application lazily. The normal WHNF budget
    # applies if a later step forces it. Each mk_app consumes its inputs.
    mov rcx,[r9+16]
    mov [rsp+32],rcx                  # x
    mov rcx,[rax+16]
    mov [rsp+24],rcx                  # xs, used twice
    mov rdi,rcx
    call lean_inc
    mov rdi,[rsp+24]
    call lean_inc
    mov rdi,[rsp+32]
    call lean_inc
    mov rdi,[rsp]
    call lean_inc
    mov rdi,[rsp]
    mov rdi,[rdi+16]
    mov [rsp+8],rdi                   # c
    call lean_inc
    mov rdi,[rsp]
    mov rsi,[rsp+24]
    call lean_expr_mk_app
    mov [rsp],rax
    mov rdi,[rsp+8]
    mov rsi,[rsp+32]
    call lean_expr_mk_app
    mov rdi,rax
    mov rsi,[rsp+24]
    call lean_expr_mk_app
    mov rdi,rax
    mov rsi,[rsp]
    call lean_expr_mk_app
    mov [rsp],rax
    jmp .Lbr_release_major
