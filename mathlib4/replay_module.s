# SPDX-License-Identifier: Apache-2.0
# Replay every theorem in one mapped module, preserving declaration-array order.
.intel_syntax noprefix
.include "olean_layout.inc"
.text
.globl mathlib_replay_module
.hidden mathlib_replay_module
.type mathlib_replay_module,@function
# (view, emit_row) -> 0 all verified; 1 some unverified; -1 corrupt; -2 output error.
# emit_row(label, label_length, decimal_ordinal, digit_count) -> 0 on success.
# The label includes the separating tab. The callback appends the newline.
mathlib_replay_module:
    push rbx
    push r12
    push r13
    push r14
    sub rsp, RESULT_BYTES + 24       # aligned calls, result + uint64 digit buffer
    mov r12, rdi
    mov r13, rsi
    xor ebx, ebx
    xor r14d, r14d
.Lnext:
    cmp rbx, [r12+VIEW_COUNT]
    jae .Ldone
    mov rdi, r12
    mov rsi, rbx
    mov rdx, rsp
    call mathlib_olean_record
    cmp eax, 1
    jne .Lcorrupt
    cmp qword ptr [rsp+RESULT_KIND], 2
    jne .Ladvance
    mov rdi, r12
    mov rsi, [rsp+RESULT_TYPE]
    mov rdx, [rsp+RESULT_PROOF]
    mov rcx, [rsp+RESULT_RECORD]
    call mathlib_replay_classify_decl
    test eax, eax
    js .Lcorrupt
    jnz .Lrow
    mov r14d, 1
.Lrow:
    mov rdi, rdx
    mov esi, ecx
    lea rcx, [rsp+RESULT_BYTES+24]
    mov r8, rcx
    mov rax, rbx
    mov r9d, 10
.Ldigit:
    xor edx, edx
    div r9
    dec r8
    add dl, '0'
    mov [r8], dl
    test rax, rax
    jnz .Ldigit
    sub rcx, r8
    mov rdx, r8
    call r13
    test eax, eax
    jnz .Lwrite_error
.Ladvance:
    inc rbx
    jmp .Lnext
.Ldone:
    mov eax, r14d
    jmp .Lreturn
.Lcorrupt:
    mov eax, -1
    jmp .Lreturn
.Lwrite_error:
    mov eax, -2
.Lreturn:
    add rsp, RESULT_BYTES + 24
    pop r14
    pop r13
    pop r12
    pop rbx
    ret
.size mathlib_replay_module,.-mathlib_replay_module
.section .note.GNU-stack,"",@progbits
