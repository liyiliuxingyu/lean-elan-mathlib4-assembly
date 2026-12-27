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

# Indexed proofs in v2: rec n M base step m h, with h in WHNF.
# Only an exact, fully applied constructor can trigger a reduction.
# A v5 family without stored rules has arity zero and cannot enter here.
.Lle_reduce:
    cmp byte ptr [rax+7],5
    jne .Lbr_neutral
    mov rcx,[rax+8]
    mov rdx,[rdx+8]                   # rec n M base step
    cmp rcx,[r8+BR_LEFT]
    jne .Lle_step_major
    mov rdx,[rdx+8]
    jmp .Lbr_take
.Lle_step_major:
    cmp byte ptr [rcx+7],5
    jne .Lbr_neutral
    mov r9,[rcx+8]
    cmp byte ptr [r9+7],5
    jne .Lbr_neutral
    mov r9,[r9+8]
    cmp r9,[r8+BR_RIGHT]
    jne .Lbr_neutral
    # h = stepCtor n k hk. Keep the major during all borrows.
    mov [rsp],rdx
    mov rdi,[rcx+16]
    mov [rsp+8],rdi                   # k
    mov rsi,[rax+16]
    mov [rsp+24],rsi                  # hk
    mov rsi,[rdx+16]
    mov [rsp+32],rsi                  # step
    call lean_inc
    mov rdi,[rsp+8]
    call lean_inc
    mov rdi,[rsp+24]
    call lean_inc
    mov rdi,[rsp+24]
    call lean_inc
    mov rdi,[rsp+32]
    call lean_inc
    mov rdi,[rsp]
    call lean_inc
    mov rdi,[rsp]
    mov rsi,[rsp+8]
    call lean_expr_mk_app
    mov rdi,rax
    mov rsi,[rsp+24]
    call lean_expr_mk_app             # rec n M base step k hk
    mov [rsp],rax
    mov rdi,[rsp+32]
    mov rsi,[rsp+8]
    call lean_expr_mk_app
    mov rdi,rax
    mov rsi,[rsp+24]
    call lean_expr_mk_app             # step k hk
    mov rdi,rax
    mov rsi,[rsp]
    call lean_expr_mk_app
    mov [rsp],rax
    jmp .Lbr_release_major
