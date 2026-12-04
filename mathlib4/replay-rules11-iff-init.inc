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
.balign 4
.Lif_rules:
.macro iff_init_rule name, pattern, argc, levels
    .long \name - .Lif_rules, \pattern - .Lif_rules
    .byte \argc, \levels, 0, 0
.endm
    iff_init_rule .Lif_and_comm,  .Lif_comm_pattern,  2, 0
    iff_init_rule .Lif_and_assoc, .Lif_assoc_pattern, 3, 0
    iff_init_rule .Lif_eq_comm,   .Lif_eq_pattern,    3, 1
    iff_init_rule .Lif_eq_self,   .Lif_self_pattern,  2, 1
    rules12_entries
    iff18_entries
.Lif_rules_end:
.Lprop_eq_rules:
    prop_eq18_entries
.Lprop_eq_rules_end:
.purgem signature18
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
    jne .Lif_one_level
    cmp rsi, 1
    jne .Lif_failure
    jmp .Lif_match_sides
.Lif_one_level:
    mov rdi, r12
    mov edx, 24
    call mathlib_olean_object
    test rax, rax
    jz .Lif_failure
    cmp dword ptr [rax+4], 0x01020018
    jne .Lif_failure
    cmp qword ptr [rax+16], 1
    jne .Lif_failure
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
    cmp al, IF11_AND
    jae .Lif_constructor
    test ecx, ecx
    jnz .Lif_lifted_leaf
    cmp rdi, [rbx+rax*8]
    jne .Lif_leaf_fail
    mov rax, rsi
    ret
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
    mov rdi, rsp
    call .Lspine
    test eax, eax
    jz .Lif_node_fail
    mov edx, 1
    cmp r15d, IF11_AND
    je .Lif_node_and
    cmp r15d, IF11_EQ
    je .Lif_node_eq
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
    mov rdx, [rbx+UNIV]             # Eq.{u} exactly instantiates the witness u
    lea rsi, [rip+.Leq]
    mov r15d, 3
    jmp .Lif_check_head
.Lif_node_and:
    lea rsi, [rip+.Land]
    mov r15d, 2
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
