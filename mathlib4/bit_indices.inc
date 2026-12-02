# SPDX-License-Identifier: Apache-2.0
# Nat.bitIndices, Mathlib/Data/Nat/BitIndices.lean (v4.19.0).
# rdi = canonical base-10^8 natural of k limbs; rsi = k+1 scratch qwords;
# rdx = output space for 27*k qword indices. Buffers are disjoint.
# Returns the length in rax. The output lists the set bits in increasing order.
.globl mathlib_nat_bit_indices
.type mathlib_nat_bit_indices,@function
mathlib_nat_bit_indices:
    mov r11, rdx
    mov r8, [rdi]               # number of significant decimal limbs
    xor r9d, r9d                # bit offset of current 32-bit chunk
    xor r10d, r10d              # output length
    test r8, r8
    jz .Lindices_done
.Lindices_chunk:
    # Long division by 2^32: remainder * 10^8 + digit always fits a qword.
    xor edx, edx
    mov rcx, r8
.Lindices_divide:
    imul rdx, rdx, RADIX
    add rdx, [rdi+rcx*8]
    mov rax, rdx
    shr rax, 32
    mov [rsi+rcx*8], rax
    mov edx, edx                # retain the low 32 bits as remainder
    dec rcx
    jnz .Lindices_divide
    test edx, edx
    jz .Lindices_next
.Lindices_emit:
    bsf ecx, edx
    add rcx, r9
    mov [r11+r10*8], rcx
    inc r10
    lea eax, [rdx-1]
    and edx, eax                # clear the least significant set bit
    jnz .Lindices_emit
.Lindices_next:
    mov rdi, rsi                # subsequent divisions update scratch in place
    add r9, 32
.Lindices_trim:
    cmp qword ptr [rdi+r8*8], 0
    jne .Lindices_chunk
    dec r8
    jnz .Lindices_trim
.Lindices_done:
    mov rax, r10
    ret
.size mathlib_nat_bit_indices,.-mathlib_nat_bit_indices
