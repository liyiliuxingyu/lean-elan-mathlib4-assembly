# SPDX-License-Identifier: Apache-2.0
.intel_syntax noprefix
.include "defs.inc"
.section .bss
.align 16
type_next: .quad 0
subst_epoch: .quad 0
type_index: .skip MAX_TYPES * 2 * 8
# tag, left/domain, right/codomain, last substitution epoch and result
types: .skip MAX_TYPES * 40
.section .data
.align 8
.globl sort_prop
sort_prop: .quad Y_SORT, 0, 0, 0, 0
.section .text
.globl fresh_prop, type_node, instantiate, allocate_type
# Proposition variables have fresh identities, including shadowed spellings.
fresh_prop:
    mov edi, Y_VAR
    xor esi, esi
    xor edx, edx
allocate_type:
    mov rax, [rip + type_next]
    cmp rax, MAX_TYPES
    jae fail_limit
    inc qword ptr [rip + type_next]
    imul rax, rax, 40
    lea rcx, [rip + types]
    add rax, rcx
    mov [rax], rdi
    mov [rax + 8], rsi
    mov [rax + 16], rdx
    ret

# Hash-cons compound types. Structural equality of ordinary propositions
# then reduces to pointer identity, including after theorem instantiation.
type_node:
    mov rax, rsi
    shr rax, 3
    imul rax, rax, 1000003
    mov rcx, rdx
    shr rcx, 3
    xor rax, rcx
    imul rax, rax, 1000033
    add rax, rdi
    lea r8, [rip + type_index]
.probe:
    and eax, (MAX_TYPES * 2 - 1)
    lea r9, [r8 + rax*8]
    mov rcx, [r9]
    test rcx, rcx
    jz .new
    cmp [rcx], rdi
    jne .next
    cmp [rcx + 8], rsi
    jne .next
    cmp [rcx + 16], rdx
    je .found
.next:
    sub qword ptr [rip + fuel], 1
    jz fail_limit
    inc eax
    jmp .probe
.new:
    call allocate_type
    mov [r9], rax
    ret
.found:
    mov rax, rcx
    ret

# Replace one quantified proposition variable with an actual proposition in
# a theorem signature. Memoization visits each shared type at most once.
instantiate:
    inc qword ptr [rip + subst_epoch]
substitute:
    guard
    cmp rdi, rsi
    je .actual
    mov rax, rdi
    cmp qword ptr [rdi], Y_VAR
    je .unchanged
    cmp qword ptr [rdi], Y_SORT
    je .unchanged
    cmp qword ptr [rdi], Y_META
    je .unchanged
    mov rcx, [rip + subst_epoch]
    cmp [rdi + 24], rcx
    je .cached
    push rbx
    push r12
    push r13
    push r14
    mov rbx, rdi
    mov r12, rsi
    mov r13, rdx
    mov rdi, [rbx + 8]
    cmp qword ptr [rbx], Y_FORALL
    jne .left
    cmp rdi, r12
    je .bound
    mov r14, rdi                     # a binder identity is never rewritten
    jmp .right
.left:
    call substitute
    mov r14, rax
.right:
    mov rdi, [rbx + 16]
    mov rsi, r12
    mov rdx, r13
    call substitute
    mov rdi, [rbx]
    mov rsi, r14
    mov rdx, rax
    call type_node
    jmp .save
.bound:
    mov rax, rbx
.save:
    mov rcx, [rip + subst_epoch]
    mov [rbx + 24], rcx
    mov [rbx + 32], rax
    pop r14
    pop r13
    pop r12
    pop rbx
.unchanged:
    ret
.cached:
    mov rax, [rdi + 32]
    ret
.actual:
    mov rax, rdx
    ret
.section .note.GNU-stack,"",@progbits
