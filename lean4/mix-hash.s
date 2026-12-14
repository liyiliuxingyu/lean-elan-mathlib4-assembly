# SPDX-License-Identifier: Apache-2.0
# Lean 4.19.0, runtime/hash.h hash(uint64, uint64).
.intel_syntax noprefix
.text
.globl lean_uint64_mix_hash
.type lean_uint64_mix_hash,@function
lean_uint64_mix_hash:
    movabs rcx, 0xc6a4a7935bd1e995
    imul rsi, rcx
    mov rax, rsi
    shr rax, 47
    xor rax, rsi
    xor rax, rcx
    xor rax, rdi
    imul rax, rcx
    ret
.size lean_uint64_mix_hash,.-lean_uint64_mix_hash
.section .note.GNU-stack,"",@progbits
