# SPDX-License-Identifier: Apache-2.0
.intel_syntax noprefix
.include "olean_layout.inc"

.equ PATH_BYTES, 4096
.equ FRAME_BYTES, PATH_BYTES + 8

.section .rodata
.Lordinary: .ascii "import\t"
.equ ORDINARY_LEN, .-.Lordinary
.Lruntime:  .ascii "runtime-only\t"
.equ RUNTIME_LEN, .-.Lruntime

.text
.globl mathlib_olean_list_imports
.hidden mathlib_olean_list_imports
.type mathlib_olean_list_imports,@function
# (view, write_row(prefix, prefix_len, value, value_len)) -> 0, -1 input, -2 output.
mathlib_olean_list_imports:
    mov rdx, rsi
    lea rsi, [rip+.Lemit_list_row]
    jmp mathlib_olean_visit_imports
.size mathlib_olean_list_imports, .-mathlib_olean_list_imports

# Adapt visit(context, path, length, runtimeOnly) to the CLI's two-field row.
.Lemit_list_row:
    mov rax, rdi
    mov r8d, ecx
    mov ecx, edx
    mov rdx, rsi
    lea rdi, [rip+.Lordinary]
    mov esi, ORDINARY_LEN
    test r8d, r8d
    jz .Lemit
    lea rdi, [rip+.Lruntime]
    mov esi, RUNTIME_LEN
.Lemit:
    jmp rax

.globl mathlib_olean_visit_imports
.hidden mathlib_olean_visit_imports
.type mathlib_olean_visit_imports,@function
# (view, visit, context) -> 0 success, -1 invalid input, -2 callback error.
# The path remains valid during the callback. Runtime-only edges are visited.
mathlib_olean_visit_imports:
    push rbx
    push r12
    push r13
    push r14
    sub rsp, FRAME_BYTES                # PATH_MAX path buffer and runtimeOnly flag
    mov r12, rdi
    mov r13, rsi
    mov r14, rdx
    xor ebx, ebx
.Lnext:
    cmp rbx, [r12+VIEW_IMPORTS]
    jae .Ldone
    mov rdi, r12
    mov rsi, rbx
    mov rdx, rsp
    mov ecx, PATH_BYTES
    lea r8, [rsp+PATH_BYTES]
    call mathlib_olean_import_entry
    test eax, eax
    js .Lbad_input
    mov edx, eax
    movzx ecx, byte ptr [rsp+PATH_BYTES]
    mov rdi, r14
    mov rsi, rsp
    call r13
    test eax, eax
    jnz .Lbad_output
    inc rbx
    jmp .Lnext
.Lbad_input:
    mov eax, -1
    jmp .Lreturn
.Lbad_output:
    mov eax, -2
    jmp .Lreturn
.Ldone:
    xor eax, eax
.Lreturn:
    add rsp, FRAME_BYTES
    pop r14
    pop r13
    pop r12
    pop rbx
    ret
.size mathlib_olean_visit_imports, .-mathlib_olean_visit_imports
.section .note.GNU-stack,"",@progbits
