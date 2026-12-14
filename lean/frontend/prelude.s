# SPDX-License-Identifier: Apache-2.0
.intel_syntax noprefix
.include "defs.inc"
.section .rodata
.equ IFF_NAME, 12
.equ IFF_INTRO, 13
.equ IFF_MP, 14
.equ IFF_MPR, 15
.equ IFF_SYMM, 16
.equ IFF_TRANS, 17
.equ IFF_REFL, 18
.equ IFF_RFL, 19
.equ NOT_NAME, 20
.equ NOT_FALSE, 21
.equ NOT_INTRO, 22
.equ NOT_NOT_INTRO, 23
.equ ABSURD, 24
.equ NOT_ELIM, 25
.equ MT, 26
.equ NOT_IMP, 27
.equ BUILTIN_COUNT, 28
spellings:
    .asciz "True", "False", "And", "True.intro", "False.elim", "And.intro", "And.left", "And.right"
    .asciz "Or", "Or.inl", "Or.inr", "Or.elim"
    .asciz "Iff", "Iff.intro", "Iff.mp", "Iff.mpr", "Iff.symm", "Iff.trans", "Iff.refl", "Iff.rfl"
    .asciz "Not", "not_false", "Not.intro", "not_not_intro", "absurd", "Not.elim", "mt", "Not.imp"
    .asciz "_root_.True", "_root_.False", "_root_.And", "_root_.True.intro", "_root_.False.elim"
    .asciz "_root_.And.intro", "_root_.And.left", "_root_.And.right"
    .asciz "_root_.Or", "_root_.Or.inl", "_root_.Or.inr", "_root_.Or.elim"
    .asciz "_root_.Iff", "_root_.Iff.intro", "_root_.Iff.mp", "_root_.Iff.mpr"
    .asciz "_root_.Iff.symm", "_root_.Iff.trans", "_root_.Iff.refl", "_root_.Iff.rfl"
    .asciz "_root_.Not", "_root_.not_false", "_root_.Not.intro", "_root_.not_not_intro"
    .asciz "_root_.absurd", "_root_.Not.elim", "_root_.mt", "_root_.Not.imp"
    .asciz "left", "right", "elim", "mp", "mpr", "symm", "trans"
    .asciz "intro", "exact", "assumption", "this", "constructor"
    .asciz "all_goals", "focus", "skip", "done", "rotate_left", "rotate_right", "apply"
.align 8
# Stable identities for the closed propositions, disjoint from local variables.
.globl prop_true, prop_false
prop_true: .quad Y_VAR, 0, 0, 0, 0
prop_false: .quad Y_VAR, 0, 0, 0, 0
and_constructor: .quad Y_BINARY_CTOR, Y_AND, 0, 0, 0
or_constructor: .quad Y_BINARY_CTOR, Y_OR, 0, 0, 0
iff_constructor: .quad Y_BINARY_CTOR, Y_IFF, 0, 0, 0
not_constructor: .quad Y_NOT_CTOR, 0, 0, 0, 0
.section .bss
.align 8
names: .skip BUILTIN_COUNT * 8
rooted_names: .skip BUILTIN_COUNT * 8
.globl field_left, field_right, word_constructor
field_left: .quad 0
field_right: .quad 0
field_elim: .quad 0
field_mp: .quad 0
field_mpr: .quad 0
field_symm: .quad 0
field_trans: .quad 0
.globl word_intro, word_exact, word_assumption, word_this
word_intro: .quad 0
word_exact: .quad 0
word_assumption: .quad 0
word_this: .quad 0
word_constructor: .quad 0
.globl word_all_goals, word_focus, word_skip, word_done
word_all_goals: .quad 0
word_focus: .quad 0
word_skip: .quad 0
word_done: .quad 0
.globl word_rotate_left, word_rotate_right
word_rotate_left: .quad 0
word_rotate_right: .quad 0
.globl word_apply
word_apply: .quad 0
names_end:
.section .text
.globl init_prelude, prelude_type
init_prelude:
    push rbx
    push r12
    push r13
    lea rbx, [rip + spellings]
    lea r12, [rip + names]
    lea r13, [rip + names_end]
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
    lea rcx, [rip + rooted_names]
    xor r12d, r12d
.find:
    cmp rdi, [rbx + r12*8]
    je .resolved
    cmp rdi, [rcx + r12*8]
    je .resolved
    inc r12d
    cmp r12d, BUILTIN_COUNT
    jb .find
    jmp fail_scope
.resolved:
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
    lea rax, [rip + or_constructor]
    cmp r12d, 8
    je .proof
    lea rax, [rip + prop_true]
    cmp r12d, 3
    je .proof
    lea rax, [rip + iff_constructor]
    cmp r12d, IFF_NAME
    je .proof
    cmp r12d, NOT_NAME
    jb .old_rule
    lea rax, [rip + not_constructor]
    je .proof
    call negation_rule
    jmp .proof
.old_rule:
    cmp r12d, IFF_REFL
    je .explicit_refl
    call fresh_meta
    mov rbx, rax
    cmp r12d, IFF_RFL
    je .reflexive
    cmp r12d, 4
    je .false_elim
    call fresh_meta
    mov r13, rax
    cmp r12d, IFF_INTRO
    jae .iff_rule
    mov edi, Y_AND
    cmp r12d, 9
    jb .connective
    mov edi, Y_OR
.connective:
    mov rsi, rbx
    mov rdx, r13
    call type_node
    cmp r12d, 9
    jae .from_or_rule
    mov edi, Y_ARROW
    cmp r12d, 5
    je .and_intro
    # And.left/right : a ∧ b → a/b
    mov rsi, rax
    mov rdx, rbx
    cmp r12d, 6
    cmovne rdx, r13
    jmp .arrow
.from_or_rule:
    cmp r12d, 11
    je .or_elim
    # Or.inl : a → a ∨ b; Or.inr : b → a ∨ b
    mov rsi, rbx
    cmp r12d, 9
    cmovne rsi, r13
    mov rdx, rax
    jmp .arrow
.or_elim:
    mov rbx, rax
    mov rdi, rbx
    call or_handlers
    mov rsi, rbx
    mov rdx, rax
    jmp .arrow
.explicit_refl:
    call fresh_prop
    mov rbx, rax
.reflexive:
    # Iff.refl explicitly takes a proposition; Iff.rfl infers it.
    mov edi, Y_IFF
    mov rsi, rbx
    mov rdx, rbx
    call type_node
    cmp r12d, IFF_RFL
    je .proof
    mov edi, Y_FORALL
    mov rsi, rbx
    mov rdx, rax
    call type_node
    jmp .proof
.iff_rule:
    mov edi, Y_IFF
    mov rsi, rbx
    mov rdx, r13
    call type_node
    mov rbx, rax
    mov rdi, rbx
    cmp r12d, IFF_INTRO
    je .iff_intro
    mov esi, r12d
    call iff_field_type
    # Global projection/theorem takes the equivalence before its field arguments.
    mov rsi, rbx
    mov rdx, rax
    jmp .arrow
.iff_intro:
    # (a → b) → (b → a) → (a ↔ b)
    mov esi, IFF_MPR
    call iff_field_type
    mov edi, Y_ARROW
    mov rsi, rax
    mov rdx, rbx
    call type_node
    mov r13, rax
    mov rdi, rbx
    mov esi, IFF_MP
    call iff_field_type
    mov rsi, rax
    mov rdx, r13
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

# Not p definitionally reduces to p → False, including under substitution.
# Use the canonical arrow node for both the notation and the Init rules.
.globl negate_type
negate_type:
    lea rdx, [rip + prop_false]
    mov edi, Y_ARROW
    jmp type_node

# r12d selects the rule. Instantiate only the proposition parameters required
# by that rule. For absurd and Not.elim the result universe is limited to Prop.
negation_rule:
    cmp r12d, NOT_FALSE
    jne .parametric_not
    lea rsi, [rip + prop_false]
    jmp negate_type
.parametric_not:
    push r14
    call fresh_meta
    mov rbx, rax                        # a
    mov rsi, rbx
    call negate_type
    mov r14, rax                        # ¬a
    mov rsi, r14
    mov rdx, r14
    cmp r12d, NOT_INTRO
    je .not_arrow                       # ¬a → ¬a
    cmp r12d, NOT_NOT_INTRO
    jne .two_parameters
    call negate_type                    # ¬¬a
    mov rsi, rbx
    mov rdx, rax
    jmp .not_arrow
.two_parameters:
    call fresh_meta
    mov r13, rax                        # b
    cmp r12d, MT
    jae .contrapositive
    mov rsi, rbx
    mov rdx, r14
    cmp r12d, ABSURD
    je .two_domains
    xchg rsi, rdx                       # Not.elim takes ¬a before a
    jmp .two_domains
.contrapositive:
    mov edi, Y_ARROW
    mov rsi, rbx
    mov rdx, r13
    call type_node
    mov rbx, rax                        # a → b
    mov rsi, r13
    call negate_type
    mov rsi, rbx
    mov rdx, rax
    mov r13, r14                        # both rules conclude ¬a
    cmp r12d, MT
    je .two_domains
    xchg rsi, rdx                       # Not.imp takes ¬b before a → b
.two_domains:
    mov rbx, rsi
    mov rsi, rdx
    mov rdx, r13
    mov edi, Y_ARROW
    call type_node
    mov rsi, rbx
    mov rdx, rax
.not_arrow:
    mov edi, Y_ARROW
    call type_node
    pop r14
    ret

# Type after applying the equivalence receiver (rdi). The operation in
# esi is one of IFF_MP, IFF_MPR, IFF_SYMM or IFF_TRANS.
iff_field_type:
    mov ecx, esi
    cmp ecx, IFF_TRANS
    je .iff_trans
    mov rsi, [rdi + 8]
    mov rdx, [rdi + 16]
    mov edi, Y_ARROW
    cmp ecx, IFF_MP
    je type_node
    xchg rsi, rdx
    cmp ecx, IFF_MPR
    je type_node
    mov edi, Y_IFF
    jmp type_node
.iff_trans:
    # (b ↔ c) → (a ↔ c) with one fresh implicit proposition c.
    push rbx
    push r13
    push r14
    mov rbx, rdi
    call fresh_meta
    mov r13, rax
    mov edi, Y_IFF
    mov rsi, [rbx + 8]
    mov rdx, r13
    call type_node
    mov r14, rax
    mov edi, Y_IFF
    mov rsi, [rbx + 16]
    mov rdx, r13
    call type_node
    mov edi, Y_ARROW
    mov rsi, rax
    mov rdx, r14
    call type_node
    pop r14
    pop r13
    pop rbx
    ret

# Given a ∨ b, build (a → c) → (b → c) → c with one fresh c.
# Both Or.elim and the partially applied local h.elim share this signature.
or_handlers:
    push rbx
    push r12
    push r13
    mov rbx, rdi
    call fresh_meta
    mov r12, rax
    mov edi, Y_ARROW
    mov rsi, [rbx + 16]
    mov rdx, r12
    call type_node
    mov edi, Y_ARROW
    mov rsi, rax
    mov rdx, r12
    call type_node
    mov r13, rax
    mov edi, Y_ARROW
    mov rsi, [rbx + 8]
    mov rdx, r12
    call type_node
    mov edi, Y_ARROW
    mov rsi, rax
    mov rdx, r13
    call type_node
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
    cmp qword ptr [rax], Y_AND
    je .from_pair
    cmp qword ptr [rax], Y_IFF
    je .from_iff_field
    cmp rbx, [rip + field_elim]
    jne fail_scope
    cmp qword ptr [rax], Y_OR
    je .from_or_field
    lea rdx, [rip + prop_false]
    cmp rax, rdx
    jne fail_scope
    call fresh_meta
    jmp .elim_type
.from_or_field:
    mov rdi, rax
    call or_handlers
.elim_type:
    mov r14, rax
    jmp .selected
.from_iff_field:
    mov rdi, rax
    lea rcx, [rip + field_mp]
    xor edx, edx
.iff_select:
    cmp rbx, [rcx + rdx*8]
    je .iff_selected
    inc edx
    cmp edx, 4
    jb .iff_select
    jmp fail_scope
.iff_selected:
    lea esi, [rdx + IFF_MP]
    call iff_field_type
    mov r14, rax
    jmp .selected
.from_pair:
    mov r14, [rax + 8]
    cmp rbx, [rip + field_left]
    je .selected
    cmp rbx, [rip + field_right]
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
