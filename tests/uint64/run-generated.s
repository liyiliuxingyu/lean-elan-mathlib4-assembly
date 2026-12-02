# SPDX-License-Identifier: Apache-2.0
# Test harness for the generated (fixed-arity, up to six arguments) entry.
.intel_syntax noprefix
.section .rodata
.align 8
vectors:
.include "vectors.inc"
vectors_end:
.text
.globl _start
_start:
    lea r12, [rip+vectors]
    lea r13, [rip+vectors_end]
.next:
    cmp r12, r13
    je .done
    mov rdi, [r12]
    mov rsi, [r12+8]
    mov rdx, [r12+16]
    mov rcx, [r12+24]
    mov r8, [r12+32]
    mov r9, [r12+40]
    call lean_u64_eval
    push rax
    mov rsi, rsp
    mov edx, 8
.write:
    mov edi, 1
    mov eax, 1
    syscall
    cmp rax, -4
    je .write
    test rax, rax
    jle .error
    sub rdx, rax
    add rsi, rax
    test rdx, rdx
    jnz .write
    add rsp, 8
    add r12, 48
    jmp .next
.done:
    xor edi, edi
    jmp .exit
.error:
    mov edi, 1
.exit:
    mov eax, 60
    syscall
.section .note.GNU-stack,"",@progbits
