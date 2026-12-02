# SPDX-License-Identifier: Apache-2.0
.intel_syntax noprefix
.include "defs.inc"
.section .rodata
spellings:
    .asciz "True", "False", "And", "True.intro", "False.elim", "And.intro", "And.left", "And.right"
    .asciz "_root_.True", "_root_.False", "_root_.And", "_root_.True.intro", "_root_.False.elim"
    .asciz "_root_.And.intro", "_root_.And.left", "_root_.And.right"
    .asciz "left", "right", "elim"
.align 8
# Stable identities for the closed propositions, disjoint from local variables.
.globl prop_true, prop_false, and_constructor
prop_true: .quad Y_VAR, 0, 0, 0, 0
prop_false: .quad Y_VAR, 0, 0, 0, 0
and_constructor: .quad Y_AND_CTOR, 0, 0, 0, 0
.section .bss
.align 8
names: .skip 19 * 8
.section .text
.globl init_prelude, prelude_type
init_prelude:
    push rbx
    push r12
    push r13
    lea rbx, [rip + spellings]
    lea r12, [rip + names]
    lea r13, [r12 + 19*8]
.register:
    mov rdi, rbx
    xor esi, esi
.length:
    cmp byte ptr [rbx + rsi], 0
    je .intern
    inc rsi
    jmp .length
.intern:
    lea rbx, [rbx + rsi + 1]
    call intern_word
    mov [r12], rax
    add r12, 8
    cmp r12, r13
    jb .register
    pop r13
    pop r12
    pop rbx
    ret

# Resolve the supported Init names and instantiate their implicit proposition
# parameters afresh on each occurrence. Return a type and, for propositions,
# a value. Local identifiers have already been resolved by the caller.
prelude_type:
    push rbx
    push r12
    push r13
    mov r13, rdi
    call local_fields
    test rax, rax
    jnz .proof
    mov rdi, r13
    lea rbx, [rip + names]
    xor r12d, r12d
.find:
    cmp rdi, [rbx + r12*8]
    je .resolved
    inc r12d
    cmp r12d, 16
    jb .find
    jmp fail_scope
.resolved:
    and r12d, 7                       # _root_ aliases use identical rules
.dispatch:
    lea rax, [rip + sort_prop]
    lea rdx, [rip + prop_true]
    test r12d, r12d
    jz .done
    lea rdx, [rip + prop_false]
    cmp r12d, 1
    je .done
    lea rax, [rip + and_constructor]
    cmp r12d, 2
    je .proof
    lea rax, [rip + prop_true]
    cmp r12d, 3
    je .proof
    call fresh_meta
    mov rbx, rax
    cmp r12d, 4
    je .false_elim
    call fresh_meta
    mov r13, rax
    mov edi, Y_AND
    mov rsi, rbx
    mov rdx, r13
    call type_node
    mov edi, Y_ARROW
    cmp r12d, 5
    je .and_intro
    # And.left/right : a ∧ b → a/b
    mov rsi, rax
    mov rdx, rbx
    cmp r12d, 6
    cmovne rdx, r13
    jmp .arrow
.and_intro:
    # And.intro : a → b → a ∧ b
    mov rsi, r13
    mov rdx, rax
    call type_node
    mov rsi, rbx
    mov rdx, rax
    jmp .arrow
.false_elim:
    # Restrict the universe-polymorphic codomain of False.elim to Prop.
    lea rsi, [rip + prop_false]
    mov rdx, rbx
.arrow:
    mov edi, Y_ARROW
    call type_node
.proof:
    xor edx, edx
.done:
    pop r13
    pop r12
    pop rbx
    ret

# A local first component takes priority over a namespace. For example, with
# (And : p ∧ q), And.left is the projection of that local proof. A dotted
# chain can also project nested conjunctions and eliminate a proof of False.
local_fields:
    push rbx
    push r12
    push r13
    push r14
    mov rbx, [rdi]
    mov r12, [rdi + 8]
    add r12, rbx
    mov r13, rbx
.first_dot:
    cmp r13, r12
    je .no_prefix
    cmp byte ptr [r13], '.'
    je .receiver
    inc r13
    jmp .first_dot
.receiver:
    mov rdi, rbx
    mov rsi, r13
    sub rsi, rbx
    call intern_word
    mov rdi, rax
    call find_local
    test rax, rax
    jz .no_prefix
    mov r14, [rax + 8]
.field:
    lea rbx, [r13 + 1]
    mov r13, rbx
.scan_field:
    cmp r13, r12
    je .select
    cmp byte ptr [r13], '.'
    je .select
    inc r13
    jmp .scan_field
.select:
    mov rdi, rbx
    mov rsi, r13
    sub rsi, rbx
    call intern_word
    mov rbx, rax
    mov rax, r14
    call resolve_type
    lea rcx, [rip + names]
    cmp qword ptr [rax], Y_AND
    je .from_pair
    lea rdx, [rip + prop_false]
    cmp rax, rdx
    jne fail_scope
    cmp rbx, [rcx + 18*8]             # .elim
    jne fail_scope
    call fresh_meta
    mov r14, rax
    jmp .selected
.from_pair:
    mov r14, [rax + 8]
    cmp rbx, [rcx + 16*8]             # .left
    je .selected
    cmp rbx, [rcx + 17*8]             # .right
    jne fail_scope
    mov r14, [rax + 16]
.selected:
    cmp r13, r12
    jb .field
    mov rax, r14
    jmp .field_done
.no_prefix:
    xor eax, eax
.field_done:
    pop r14
    pop r13
    pop r12
    pop rbx
    ret
.section .note.GNU-stack,"",@progbits
