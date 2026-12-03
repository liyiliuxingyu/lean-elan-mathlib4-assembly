# SPDX-License-Identifier: Apache-2.0
# Nat.log / Nat.clog, Mathlib/Data/Nat/Log.lean (v4.19.0).
# rdi = base, rsi = argument, rdx = disjoint workspace of 8*L+258 qwords,
# where L is the argument's limb count. Returns floor/ceiling in rax/rdx.
.globl mathlib_nat_log_bounds
.type mathlib_nat_log_bounds,@function
mathlib_nat_log_bounds:
    cmp qword ptr [rdi], 1
    jb .Llog_zero
    ja .Llog_argument
    cmp qword ptr [rdi+8], 1
    jbe .Llog_zero
.Llog_argument:
    mov rcx, [rsi]
    cmp rcx, 1
    jb .Llog_zero
    ja .Llog_search
    cmp qword ptr [rsi+8], 1
    jbe .Llog_zero
.Llog_search:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp, 8
    mov rbp, rsi                  # n
    mov r15, rdi                  # base; also the first power
    mov r12, rdx                  # accumulation buffer
    lea rcx, [rcx+rcx+1]
    lea r13, [r12+rcx*8]          # disjoint product buffer
    lea r14, [r13+rcx*8]          # arena for the successive powers
    call compare
    test eax, eax
    jle .Llog_powers
    xor eax, eax                  # 1 < n < b
    mov edx, 1
    jmp .Llog_done

.Llog_powers:
    mov rbx, r15
.Llog_square:
    # Store b^(2^i) up to n, with a back-link before each new number.
    mov rcx, [rbx]
    lea rcx, [rcx+rcx-1]          # minimum length of the next square
    cmp rcx, [rbp]
    ja .Llog_top
    mov [r14], rbx
    lea rdi, [r14+8]
    mov rsi, rbx
    call square
    lea rdi, [r14+8]
    mov rsi, rbp
    call compare
    test eax, eax
    jg .Llog_top
    lea rbx, [r14+8]
    mov rcx, [rbx]
    lea r14, [rbx+rcx*8+8]
    jmp .Llog_square

.Llog_top:
    mov rsi, rbx
    mov rdi, r12
    mov rcx, [rbx]
    inc rcx
    rep movsq
    mov r14d, 1                   # high bit of the exponent
.Llog_lower:
    cmp rbx, r15
    je .Llog_round
    add r14, r14
    mov rbx, [rbx-8]
    # Include this power if it keeps the product at most n.
    mov rcx, [r12]
    add rcx, [rbx]
    dec rcx
    cmp rcx, [rbp]
    ja .Llog_lower
    mov rdi, r13
    mov rsi, r12
    mov rdx, rbx
    call multiply
    mov rdi, r13
    mov rsi, rbp
    call compare
    test eax, eax
    jg .Llog_lower
    xchg r12, r13
    inc r14
    jmp .Llog_lower
.Llog_round:
    mov rdi, r12
    mov rsi, rbp
    call compare
    shr eax, 31                   # one extra for a nonexact power
    lea rdx, [r14+rax]
    mov rax, r14
.Llog_done:
    add rsp, 8
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret
.Llog_zero:
    xor eax, eax
    xor edx, edx
    ret
.size mathlib_nat_log_bounds,.-mathlib_nat_log_bounds
