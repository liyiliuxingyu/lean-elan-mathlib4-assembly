# SPDX-License-Identifier: Apache-2.0
# Test-only callable adapters for the seven inline functions in pinned lean.h.
# Stock executable links these; all big comparisons call the official DSO.
.intel_syntax noprefix
.text
.macro full name,cond
.globl lean_nat_\name
.type lean_nat_\name,@function
lean_nat_\name:
    mov eax,edi
    and eax,esi
    test al,1
    jz lean_nat_big_\name@PLT
    cmp rdi,rsi
    set\cond al
    movzx eax,al
    ret
.size lean_nat_\name,.-lean_nat_\name
.endm
full eq,e
full le,be
full lt,b
.globl lean_nat_ne
.type lean_nat_ne,@function
lean_nat_ne:
    sub rsp,8
    call lean_nat_eq
    xor eax,1
    add rsp,8
    ret
.size lean_nat_ne,.-lean_nat_ne
.macro alias name,target
.globl \name
.type \name,@function
\name:
    jmp \target
.size \name,.-\name
.endm
alias lean_nat_dec_eq,lean_nat_eq
alias lean_nat_dec_le,lean_nat_le
alias lean_nat_dec_lt,lean_nat_lt
.section .note.GNU-stack,"",@progbits
