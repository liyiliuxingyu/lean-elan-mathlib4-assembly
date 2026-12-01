# SPDX-License-Identifier: Apache-2.0
# Test-only Lean FFI. Borrow an official ByteArray containing the raw .olean,
# classify the theorem at the supplied ConstantInfo ordinal, and return 0, 1,
# or 2 for an unreadable record. The borrowed array is live across all calls.
.intel_syntax noprefix
.include "olean_layout.inc"
.text
.globl statement11_check
.type statement11_check,@function
statement11_check:
    push rbx
    sub rsp, VIEW_BYTES+RESULT_BYTES
    mov rbx, rsi
    mov rsi, [rdi+8]                # lean_sarray_object.m_size
    add rdi, 24                     # m_data, following header, size, capacity
    mov rdx, rsp
    call mathlib_olean_parse
    cmp eax, 1
    jne .Linvalid
    mov rdi, rsp
    mov rsi, rbx
    lea rdx, [rsp+VIEW_BYTES]
    call mathlib_olean_record
    cmp eax, 1
    jne .Linvalid
    cmp qword ptr [rsp+VIEW_BYTES+RESULT_KIND], 2
    jne .Linvalid
    mov rdi, rsp
    mov rsi, [rsp+VIEW_BYTES+RESULT_TYPE]
    mov rdx, [rsp+VIEW_BYTES+RESULT_RECORD]
    call mathlib_replay_closed_decl
    jmp .Ldone
.Linvalid:
    mov eax, 2
.Ldone:
    add rsp, VIEW_BYTES+RESULT_BYTES
    pop rbx
    ret
.size statement11_check,.-statement11_check
.section .note.GNU-stack,"",@progbits
