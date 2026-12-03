# SPDX-License-Identifier: Apache-2.0
# Decode an entire LTAR member before exposing its reconstructed file bytes.
.intel_syntax noprefix
.section .rodata
.Lprefix: .ascii "{\"log\":[],\"depHash\":\""
.equ PREFIX_LEN, .-.Lprefix
.text
.globl mathlib_ltar_member_bytes
.type mathlib_ltar_member_bytes,@function
# (kind, payload, stored_size, result[80]) -> 0 or nonzero on failure.
# result holds (address, length) followed by 64 bytes for hash/trace text.
# For kinds 0 and 1, release the returned mmap with max(1, length).
mathlib_ltar_member_bytes:
    test edi, edi
    jz .Lzstd
    cmp edi, 1
    je .Lolean
    # Hash-plain and the legacy header become decimal ASCII; hash-json
    # wraps exactly the same unsigned decimal digits in a Lake trace.
    lea r8, [rcx+80]
    cmp edi, 3
    jne .Ldecimal
    mov word ptr [r8-2], 0x7d22     # closing quote and brace
    sub r8, 2
.Ldecimal:
    mov rax, [rsi]
    mov r9d, 10
.Ldigit:
    xor edx, edx
    div r9
    add dl, '0'
    dec r8
    mov [r8], dl
    test rax, rax
    jnz .Ldigit
    cmp edi, 3
    jne .Lfinish
    sub r8, PREFIX_LEN
    mov rdi, r8
    lea rsi, [rip+.Lprefix]
    mov r10, rcx
    mov ecx, PREFIX_LEN
    rep movsb
    mov rcx, r10
.Lfinish:
    lea rax, [rcx+80]
    sub rax, r8
    mov [rcx], r8
    mov [rcx+8], rax
    xor eax, eax
    ret
.Lolean:
    mov rdi, rsi
    mov rsi, rdx
    mov rdx, rcx
    add rcx, 8
    jmp mathlib_ltar_decode_olean
.Lzstd:
    mov rdi, rsi
    mov rsi, rdx
    mov r8, rcx
    lea r9, [rcx+8]
    xor edx, edx
    xor ecx, ecx
    jmp mathlib_ltar_zstd_stream
.size mathlib_ltar_member_bytes,.-mathlib_ltar_member_bytes
.section .note.GNU-stack,"",@progbits
