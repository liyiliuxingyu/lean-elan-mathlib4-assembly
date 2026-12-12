# SPDX-License-Identifier: Apache-2.0
# Pinned Init 6caaee842e9495688c1567e78c0e68dbb96942aa: Core.lean
# (and_comm, eq_comm, eq_self_iff_true) and SimpLemmas.lean (and_assoc).
# All four are theorems without axiom dependencies in this Init version.
# Exact types are described by the left/right prefix patterns below. Leaves
# 0..2 reference explicit arguments from last to first in the witness spine.
.equ IF11_AND, 3
.equ IF11_EQ, 4
.equ IF11_TRUE, 5
.pushsection .rodata
.Lif_and_comm:    .asciz "and_comm"
.Lif_and_assoc:   .asciz "and_assoc"
.Lif_eq_comm:     .asciz "eq_comm"
.Lif_eq_self:     .asciz "eq_self_iff_true"
.Lif_comm_pattern:  .byte IF11_AND,1,0, IF11_AND,0,1
.Lif_assoc_pattern: .byte IF11_AND,IF11_AND,2,1,0, IF11_AND,2,IF11_AND,1,0
.Lif_eq_pattern:    .byte IF11_EQ,2,1,0, IF11_EQ,2,0,1
.Lif_self_pattern:  .byte IF11_EQ,1,0,0, IF11_TRUE
.include "replay-rules12-signatures.inc"
.include "replay-signatures18.inc"
.include "replay-signatures20.inc"
.include "replay-signatures21.inc"
.balign 4
.Lif_rules:
.macro iff_init_rule name, pattern, argc, levels, extra=0
    .long \name - .Lif_rules, \pattern - .Lif_rules
    .byte \argc, \levels, \extra, 0
.endm
    iff_init_rule .Lif_and_comm,  .Lif_comm_pattern,  2, 0
    iff_init_rule .Lif_and_assoc, .Lif_assoc_pattern, 3, 0
    iff_init_rule .Lif_eq_comm,   .Lif_eq_pattern,    3, 1
    iff_init_rule .Lif_eq_self,   .Lif_self_pattern,  2, 1
    rules12_entries
    iff18_entries
    iff20_entries
    iff21_entries
.Lif_rules_end:
.Lprop_eq_rules:
    prop_eq18_entries
.Lprop_eq_rules_end:
.include "replay-truth21.inc"
.purgem signature18
.purgem poly20
.purgem iff20_entries
.purgem iff21_entries
.purgem law21
.purgem prop_eq18_entries
.purgem iff18_entries
.purgem rules12_entries
.purgem iff_init_rule
.popsection

# Check a proof of A ↔ B by matching the full instantiated theorem signature.
# rdi=A, rsi=B, rdx=the already parsed witness spine. Return exactly 0 or 1.
.Liff_init_witness:
    lea rcx, [rip+.Lif_rules]
    lea r8, [rip+.Lif_rules_end]
    jmp .Linit_signature
.Lprop_eq_init_witness:
    lea rcx, [rip+.Lprop_eq_rules]
    lea r8, [rip+.Lprop_eq_rules_end]
.Linit_signature:
    push rbx
    push rbp
    push r15
    sub rsp, 32
    mov [rsp+16], r8
    mov [rsp], rdi
    mov [rsp+8], rsi
    mov rbx, rdx
    lea r15, [rip+.Lif_rules]
    mov rbp, rcx
.Lif_find:
    movzx eax, byte ptr [rbp+8]
    cmp [rbx+ARGC], eax
    jne .Lif_next_rule
    movsxd rsi, dword ptr [rbp]
    add rsi, r15
    lea rdi, [rbx+NAME]
    call .Lsame_name
    je .Lif_rule_found
.Lif_next_rule:
    add rbp, 12
    cmp rbp, [rsp+16]
    jb .Lif_find
    lea rax, [rip+.Lif_rules_end]
    cmp rbp, rax
    jne .Lif_failure
    mov rdi, [rsp]
    mov rsi, [rsp+8]
    mov rdx, rbx
    call .Lquant_iff14
    jmp .Lif_done
.Lif_rule_found:
    mov rsi, [rbx+UNIV]
    cmp byte ptr [rbp+9], 0
    jne .Lif_levels
    cmp rsi, 1
    jne .Lif_failure
    movzx ecx, byte ptr [rbp+10]
    test ecx, ecx
    jz .Lif_match_sides
    mov edx, 1                      # Sort 0 for forall_prop_of_true
    jmp .Lif_extra_call21
.Lif_levels:
    mov rdi, r12
    mov edx, 24
    call mathlib_olean_object
    test rax, rax
    jz .Lif_failure
    cmp dword ptr [rax+4], 0x01020018
    jne .Lif_failure
    cmp byte ptr [rbp+9], 2
    jne .Lif_last_level
    mov rdx, [rax+8]
    mov [rsp+24], rdx
    mov rsi, [rax+16]
    mov rdi, r12
    mov edx, 24
    call mathlib_olean_object
    test rax, rax
    jz .Lif_failure
    cmp dword ptr [rax+4], 0x01020018
    jne .Lif_failure
.Lif_last_level:
    cmp qword ptr [rax+16], 1
    jne .Lif_failure
    movzx ecx, byte ptr [rbp+10]
    test ecx, ecx
    jz .Lif_match_sides
    mov rdx, [rax+8]
    cmp ecx, SORT_FIRST21
    jne .Lif_extra_call21
    mov rdx, [rsp+24]
    mov ecx, SORT20
.Lif_extra_call21:
    call .Lif_extra20
    test eax, eax
    jz .Lif_failure
.Lif_match_sides:
    movsxd rsi, dword ptr [rbp+4]
    add rsi, r15
    mov rdi, [rsp]
    xor ecx, ecx
    call .Lif_match_expr
    test rax, rax
    jz .Lif_done
    mov rsi, rax
    mov rdi, [rsp+8]
    xor ecx, ecx
    call .Lif_match_expr
    test rax, rax
    setnz al
    movzx eax, al
    jmp .Lif_done
.Lif_failure:
    xor eax, eax
.Lif_done:
    add rsp, 32
    pop r15
    pop rbp
    pop rbx
    ret

# Match one fixed signature subtree to the serialized expression in rdi.
# ecx is the number of signature binders crossed since the explicit arguments.
# Return the next pattern byte or zero. Recursion depth and traversal count
# are bounded by the static signature table, independently of archive data.
.Lif_match_expr:
    movzx eax, byte ptr [rsi]
    inc rsi
    cmp al, IF20_ARG3
    je .Lif_arg3
    cmp al, IF21_ARG4
    je .Lif_arg4
    cmp al, IF11_AND
    jae .Lif_constructor
.Lif_argument:
    test ecx, ecx
    jnz .Lif_lifted_leaf
    cmp rdi, [rbx+rax*8]
    jne .Lif_leaf_fail
    mov rax, rsi
    ret
.Lif_arg3:
    mov eax, 3
    jmp .Lif_argument
.Lif_arg4:
    mov eax, 4
    jmp .Lif_argument
.Lif_lifted_leaf:
    push rsi
    mov rsi, [rbx+rax*8]
    mov edx, ecx
    xor ecx, ecx
    call .Lshift_equal
    pop rsi
    test eax, eax
    jz .Lif_leaf_fail
    mov rax, rsi
    ret
.Lif_leaf_fail:
    xor eax, eax
    ret
.Lif_constructor:
    push rbp
    push r15
    push r14
    sub rsp, (SPINE+15) & -16
    mov r14d, ecx
    mov rbp, rsi
    mov r15d, eax
    mov rsi, rdi
    cmp r15d, IF12_ARROW
    je .Lif_arrow
    cmp r15d, IF20_LAMBDA
    je .Lif_lambda20
    cmp r15d, IF20_APP
    je .Lif_app20
    cmp r15d, IF20_B0
    je .Lif_var20
    cmp r15d, IF20_B1
    je .Lif_var20
    cmp r15d, IF21_B2
    je .Lif_outer_var21
    cmp r15d, IF21_B3
    je .Lif_outer_var21
    cmp r15d, IF21_LITERAL0
    je .Lif_literal21
    cmp r15d, IF21_LITERAL1
    je .Lif_literal21
    mov rdi, rsp
    call .Lspine
    test eax, eax
    jz .Lif_node_fail
    cmp r15d, IF21_HEAD
    jae .Lif_node21
    cmp r15d, IF20_EXINTRO
    jae .Lif_poly_head20
    mov edx, 1
    cmp r15d, IF11_AND
    je .Lif_node_and
    cmp r15d, IF11_EQ
    je .Lif_node_eq
    cmp r15d, IF20_NE
    je .Lif_node_ne20
    cmp r15d, IF20_EXISTS
    je .Lif_exists_prop
    cmp r15d, IF12_EXISTS_PROP
    je .Lif_exists_prop
    cmp r15d, IF18_PROP_EQ
    je .Lif_prop_eq
    cmp r15d, IF18_IFF
    je .Lif_node_iff
    cmp r15d, IF12_OR
    je .Lif_node_or
    cmp r15d, IF12_NOT
    je .Lif_node_not
    lea rsi, [rip+.Ltrue]
    cmp r15d, IF11_TRUE
    je .Lif_nullary
    lea rsi, [rip+.Lfalse]
.Lif_nullary:
    xor r15d, r15d
    jmp .Lif_check_head
.Lif_prop_eq:
    cmp dword ptr [rsp+ARGC], 3
    jne .Lif_node_fail
    mov rdi, rsp
    call .Lprop_eq14                # exactly Eq.{1} (Sort 0) A B
    test eax, eax
    jz .Lif_node_fail
    mov r15d, 2                     # the remaining pattern describes A and B
    jmp .Lif_children
.Lif_node_iff:
    lea rsi, [rip+.Liff]
    jmp .Lif_binary
.Lif_node_or:
    lea rsi, [rip+.Lor]
.Lif_binary:
    mov r15d, 2
    jmp .Lif_check_head
.Lif_node_not:
    lea rsi, [rip+.Lif_not]
    mov r15d, 1
    jmp .Lif_check_head
.Lif_node_eq:
    lea rsi, [rip+.Leq]
    jmp .Lif_relation20
.Lif_node_ne20:
    lea rsi, [rip+.Lne20]
.Lif_relation20:
    mov rdx, [rbx+UNIV]             # Eq.{u} or Ne.{u} uses the witness u
    mov r15d, 3
    jmp .Lif_check_head
.Lif_node_and:
    lea rsi, [rip+.Land]
    mov r15d, 2
    jmp .Lif_check_head
.Lif_poly_head20:
    # Match a constructor or its type at exactly the theorem's levels.
    mov rdx, [rbx+UNIV]
    lea rsi, [rip+.Lsubtype20]
    cmp r15d, IF20_SUBTYPE
    je .Lif_binary
    lea rsi, [rip+.Lprod20]
    cmp r15d, IF20_PROD
    je .Lif_binary
    lea rsi, [rip+.Lexintro20]
    cmp r15d, IF20_EXINTRO
    je .Lif_intro20
    lea rsi, [rip+.Lsubmk20]
    cmp r15d, IF20_SUBMK
    je .Lif_intro20
    lea rsi, [rip+.Lprodmk20]
.Lif_intro20:
    mov r15d, 4
.Lif_check_head:
    cmp [rsp+ARGC], r15d
    jne .Lif_node_fail
    cmp [rsp+UNIV], rdx
    jne .Lif_node_fail
    lea rdi, [rsp+NAME]
    call .Lsame_name
    jne .Lif_node_fail
.Lif_children:
    test r15d, r15d
    jz .Lif_node_ok
    dec r15d
    mov rdi, [rsp+r15*8]
    mov rsi, rbp
    mov ecx, r14d
    call .Lif_match_expr
    test rax, rax
    jz .Lif_node_done
    mov rbp, rax
    jmp .Lif_children
.Lif_exists_prop:
    # @Exists.{0} A (fun _ : A => B). The result depends on the actual
    # abstraction and its two typed operands, not its cached occurrence bit.
    cmp dword ptr [rsp+ARGC], 2
    jne .Lif_node_fail
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Lif_exists]
    call .Lsame_name
    jne .Lif_node_fail
    cmp r15d, IF20_EXISTS
    jne .Lif_exists_level_zero
    mov rax, [rbx+UNIV]             # already checked singleton universe list
    cmp [rsp+UNIV], rax
    jne .Lif_node_fail
    jmp .Lif_exists_lambda
.Lif_exists_level_zero:
    mov rdi, r12
    mov rsi, [rsp+UNIV]
    mov edx, 24
    call mathlib_olean_object
    test rax, rax
    jz .Lif_node_fail
    cmp dword ptr [rax+4], 0x01020018
    jne .Lif_node_fail
    cmp qword ptr [rax+8], 1
    jne .Lif_node_fail
    cmp qword ptr [rax+16], 1
    jne .Lif_node_fail
.Lif_exists_lambda:
    mov rsi, [rsp]
    call .Lexpr
    test rax, rax
    jz .Lif_node_fail
    cmp byte ptr [rax+7], 6
    jne .Lif_node_fail
    mov rcx, [rax+16]
    cmp rcx, [rsp+8]
    jne .Lif_node_fail
    jmp .Lif_binder
.Lif_app20:
    call .Lexpr
    test rax, rax
    jz .Lif_node_fail
    cmp byte ptr [rax+7], 5
    jne .Lif_node_fail
    mov rdx, [rax+8]
    mov [rsp+8], rdx
    mov rdx, [rax+16]
    mov [rsp], rdx
    mov r15d, 2
    jmp .Lif_children
.Lif_outer_var21:
    sub r15d, IF21_B2-IF20_B0-2
.Lif_var20:
    call .Lexpr
    test rax, rax
    jz .Lif_node_fail
    cmp byte ptr [rax+7], 0
    jne .Lif_node_fail
    sub r15d, IF20_B0
    cmp r15d, r14d
    jae .Lif_node_fail
    lea edx, [r15*2+1]
    cmp [rax+8], rdx
    jne .Lif_node_fail
    jmp .Lif_node_ok
.Lif_lambda20:
    call .Lexpr
    test rax, rax
    jz .Lif_node_fail
    cmp byte ptr [rax+7], 6
    jne .Lif_node_fail
    jmp .Lif_binder
.Lif_arrow:
    call .Lexpr
    test rax, rax
    jz .Lif_node_fail
    cmp byte ptr [rax+7], 7
    jne .Lif_node_fail
.Lif_binder:
    mov r15, [rax+24]
    mov rdi, [rax+16]
    mov rsi, rbp
    mov ecx, r14d
    call .Lif_match_expr
    test rax, rax
    jz .Lif_node_done
    mov rdi, r15
    mov rsi, rax
    lea ecx, [r14+1]
    call .Lif_match_expr
    jmp .Lif_node_done
.Lif_node_ok:
    mov rax, rbp
    jmp .Lif_node_done
.Lif_node_fail:
    xor eax, eax
.Lif_node_done:
    add rsp, (SPINE+15) & -16
    pop r14
    pop r15
    pop rbp
    ret

# Additional obligations that are not determined by syntactically matching
# the two sides. rbx is the parsed proof, rbp the rule, rdx its universe.
.Lif_extra20:
    push r15
    sub rsp, (SPINE+15) & -16
    cmp ecx, SORT20
    jne .Lif_instance20
    # A forall by itself does not record its domain universe. For
    # forall_and and imp_true_iff read the local carrier's type Sort u.
    mov r15, rdx
    movzx eax, byte ptr [rbp+8]
    mov rsi, [rbx+rax*8-8]
    mov edx, BINDERS
    call .Llocal_type
    test rax, rax
    jz .Lif_extra_done20
    mov rsi, rax
    call .Lexpr
    test rax, rax
    jz .Lif_extra_done20
    cmp byte ptr [rax+7], 3
    jne .Lif_extra_fail20
    cmp [rax+8], r15
    sete al
    movzx eax, al
    jmp .Lif_extra_done20
.Lif_instance20:
    # For the two constant quantifiers: [b, A, inst]. For the singleton
    # equality law: [A, inst, x, y]. Offsets count backwards from the end.
    xor r15d, r15d
    cmp ecx, NONEMPTY20
    je .Lif_get_instance20
    cmp ecx, DECIDABLE21
    je .Lif_get_instance20
    mov r15d, 2
.Lif_get_instance20:
    mov rsi, [rbx+r15*8]
    mov edx, BINDERS
    call .Llocal_type
    test rax, rax
    jz .Lif_extra_done20
    mov [rsp+SPINE], ecx
    mov rdi, rsp
    mov rsi, rax
    call .Lspine
    test eax, eax
    jz .Lif_extra_done20
    cmp dword ptr [rsp+ARGC], 1
    jne .Lif_extra_fail20
    mov rax, [rsp+UNIV]
    cmp rax, [rbx+UNIV]
    jne .Lif_extra_fail20
    lea rsi, [rip+.Ldecidable21]
    cmp byte ptr [rbp+10], DECIDABLE21
    je .Lif_instance_type20
    lea rsi, [rip+.Lnonempty20]
    test r15d, r15d
    jz .Lif_instance_type20
    lea rsi, [rip+.Lsubsingleton20]
.Lif_instance_type20:
    lea rdi, [rsp+NAME]
    call .Lsame_name
    jne .Lif_extra_fail20
    mov rdi, [rbx+r15*8+8]            # explicit A in the proof
    mov rsi, [rsp]                    # A in the type of the actual instance
    mov edx, r14d
    sub edx, [rsp+SPINE]
    xor ecx, ecx
    call .Lshift_equal
    jmp .Lif_extra_done20
.Lif_extra_fail20:
    xor eax, eax
.Lif_extra_done20:
    add rsp, (SPINE+15) & -16
    pop r15
    ret
