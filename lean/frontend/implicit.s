# SPDX-License-Identifier: Apache-2.0
.intel_syntax noprefix
.include "defs.inc"
.section .bss
.align 8
metas: .quad 0
.section .text
.globl fresh_meta, resolve_type, unify_types, finish_implicits
.globl metas, check_implicits_until
# Metavariables exist only while checking one proof. Their only admissible
# solutions are propositions. A chain through offset 16 records all of them.
fresh_meta:
    mov edi, Y_META
    xor esi, esi
    mov rdx, [rip + metas]
    call allocate_type
    mov [rip + metas], rax
    mov rcx, [rip + error_pos]
    mov [rax + 32], rcx
    ret

finish_implicits:
    xor edi, edi
    call check_implicits_until
    mov qword ptr [rip + metas], 0
    ret

# A tactic must resolve its own new metavariables before the next step.
# Earlier metavariables may belong to a surrounding term still being checked.
check_implicits_until:
    mov rax, [rip + metas]
.next_meta:
    cmp rax, rdi
    je .finished
    cmp qword ptr [rax + 8], 0
    je .unsolved
    mov rax, [rax + 16]
    jmp .next_meta
.finished:
    ret
.unsolved:
    mov rax, [rax + 32]
    mov [rip + error_pos], rax
    jmp fail_implicit

# Follow solved proposition parameters. Input and result are both in rax.
resolve_type:
    cmp qword ptr [rax], Y_META
    jne .resolved
    mov rcx, [rax + 8]
    test rcx, rcx
    jz .resolved
    mov rax, rcx
    sub qword ptr [rip + fuel], 1
    jnz resolve_type
    jmp fail_limit
.resolved:
    ret

# Read-only test for assumption. Trying a candidate must not assign
# metavariables that would constrain the following candidates.
.globl same_proposition
same_proposition:
    guard
    push rbx
    push r12
    mov rax, rdi
    call resolve_type
    mov rbx, rax
    mov rax, rsi
    call resolve_type
    mov r12, rax
    cmp rbx, r12
    je .same
    mov ecx, [rbx]
    cmp ecx, [r12]
    jne .different
    cmp ecx, Y_ARROW
    je .compare_parts
    cmp ecx, Y_AND
    je .compare_parts
    cmp ecx, Y_OR
    je .compare_parts
    cmp ecx, Y_IFF
    jne .different
.compare_parts:
    mov rdi, [rbx + 8]
    mov rsi, [r12 + 8]
    call same_proposition
    test eax, eax
    jz .comparison_done
    mov rdi, [rbx + 16]
    mov rsi, [r12 + 16]
    call same_proposition
    jmp .comparison_done
.same:
    mov eax, 1
    jmp .comparison_done
.different:
    xor eax, eax
.comparison_done:
    pop r12
    pop rbx
    ret

# Check two types for structural equality, solving fresh implicit parameters.
unify_types:
    guard
    push rbx
    push r12
    mov rax, rdi
    call resolve_type
    mov rbx, rax
    mov rax, rsi
    call resolve_type
    mov r12, rax
    cmp rbx, r12
    je .unified
    cmp qword ptr [rbx], Y_META
    je .solve
    cmp qword ptr [r12], Y_META
    jne .compare
    xchg rbx, r12
.solve:
    mov rdi, r12
    mov rsi, rbx
    call valid_solution
    mov [rbx + 8], r12
    jmp .unified
.compare:
    mov eax, [rbx]
    cmp eax, [r12]
    jne fail_type
    cmp eax, Y_AND
    je .compound
    cmp eax, Y_OR
    je .compound
    cmp eax, Y_IFF
    je .compound
    cmp eax, Y_ARROW
    je .compound
    cmp eax, Y_FORALL
    jne fail_type
.compound:
    mov rdi, [rbx + 8]
    mov rsi, [r12 + 8]
    call unify_types
    mov rdi, [rbx + 16]
    mov rsi, [r12 + 16]
    call unify_types
.unified:
    pop r12
    pop rbx
    ret

# The occurs check prevents cyclic solutions. Visiting both children also
# excludes higher sorts hidden inside a function type.
valid_solution:
    guard
    mov rax, rdi
    call resolve_type
    cmp rax, rsi
    je fail_type
    mov ecx, [rax]
    cmp ecx, Y_VAR
    je .valid
    cmp ecx, Y_META
    je .valid
    cmp ecx, Y_AND
    je .children
    cmp ecx, Y_OR
    je .children
    cmp ecx, Y_IFF
    je .children
    cmp ecx, Y_ARROW
    je .children
    cmp ecx, Y_FORALL
    jne fail_type
.children:
    push rbx
    push r12
    mov rbx, rax
    mov r12, rsi
    mov rdi, [rbx + 8]
    call valid_solution
    mov rdi, [rbx + 16]
    mov rsi, r12
    call valid_solution
    pop r12
    pop rbx
.valid:
    ret
.section .note.GNU-stack,"",@progbits
