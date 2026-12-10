# SPDX-License-Identifier: Apache-2.0
.intel_syntax noprefix
.include "olean_layout.inc"
.text
.globl mathlib_cache_visit_imports
.type mathlib_cache_visit_imports,@function
# (decoded .olean, length, callback, context) -> 0 success, nonzero error.
# The caller owns the image throughout. For each direct import, callback
# receives context, the transient NUL-terminated path, and its byte length.
# Returning nonzero from the callback stops the visit.
mathlib_cache_visit_imports:
    push r12
    push r13
    sub rsp, VIEW_BYTES + 8
    mov r12, rdx
    mov r13, rcx
    test rdi, rdi
    jz .Linvalid
    test r12, r12
    jz .Linvalid
    mov rdx, rsp
    call mathlib_olean_parse
    cmp eax, 1
    jne .Linvalid
    mov rdi, rsp
    mov rsi, r12
    mov rdx, r13
    call mathlib_olean_visit_imports
    jmp .Lreturn
.Linvalid:
    mov eax, -1
.Lreturn:
    add rsp, VIEW_BYTES + 8
    pop r13
    pop r12
    ret
.size mathlib_cache_visit_imports, .-mathlib_cache_visit_imports
.section .note.GNU-stack,"",@progbits
