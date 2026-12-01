# SPDX-License-Identifier: Apache-2.0
# Nat.fastFibAux, with three squares per binary digit in radix 10^8.
# (uint64 index, workspace of five disjoint slots, byte stride)
# -> rax points to F(n), rdx to F(n+1). A stride of 8*(floor(n/24)+5)
# suffices: F(k+2)^2 <= 2^(2k+2) and 10^8 > 2^24. Extra limbs
# include the temporary leading zero that square() removes on return.
.text
.globl mathlib_nat_fibpair
.type mathlib_nat_fibpair,@function
mathlib_nat_fibpair:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp, 8
    mov r12, rdi                  # n
    mov r13, rsi                  # a = F(k), b = F(k+1) one stride later
    mov r14, rdx
    lea rbx, [r13+r14*2]          # x = a^2
    lea rbp, [rbx+r14]            # y = b^2; z follows y
    mov qword ptr [r13], 0
    mov qword ptr [r13+r14], 1
    mov qword ptr [r13+r14+8], 1
    test r12, r12
    jz .Lfib_done
    bsr rcx, r12
    mov r15d, 1
    shl r15, cl
.Lfib_bit:
    mov rdi, rbx
    mov rsi, r13
    call square
    mov rdi, rbp
    lea rsi, [r13+r14]
    call square
    mov rdi, r13
    lea rsi, [r13+r14]
    call add_nat
    lea rdi, [rbp+r14]
    mov rsi, r13
    call square                  # z = (a+b)^2
    lea rdi, [rbp+r14]
    mov rsi, rbp
    call sub_nat
    lea rdi, [rbp+r14]
    mov rsi, rbx
    call sub_nat
    lea rdi, [rbp+r14]
    mov rsi, rbx
    call sub_nat                 # z = 2ab-a^2 = F(2k)
    mov rdi, rbp
    mov rsi, rbx
    call add_nat                 # y = a^2+b^2 = F(2k+1)
    test r12, r15
    jz .Lfib_even
    lea rdi, [rbp+r14]
    mov rsi, rbp
    call add_nat                 # z = F(2k+2)
    mov rdi, r13
    mov rsi, rbp
    call .Lfib_copy
    lea rsi, [rbp+r14]
    jmp .Lfib_second
.Lfib_even:
    mov rdi, r13
    lea rsi, [rbp+r14]
    call .Lfib_copy
    mov rsi, rbp
.Lfib_second:
    lea rdi, [r13+r14]
    call .Lfib_copy
    shr r15, 1
    jnz .Lfib_bit
.Lfib_done:
    mov rax, r13
    lea rdx, [r13+r14]
    add rsp, 8
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret
.size mathlib_nat_fibpair,.-mathlib_nat_fibpair

.Lfib_copy:
    mov rcx, [rsi]
    inc rcx
    rep movsq
    ret
