# SPDX-License-Identifier: Apache-2.0
# Lean 4.19.0 Init, commit 6caaee842e9495688c1567e78c0e68dbb96942aa.
# @Eq.symm.{u}  {α : Sort u} {a b : α} : a = b → b = a
# @Eq.trans.{u} {α : Sort u} {a b c : α} : a = b → b = c → a = c
.pushsection .rodata
.Leq_symm_name:  .asciz "Eq.symm"
.Leq_trans_name: .asciz "Eq.trans"
.popsection

# Entry from .Lgoal_spine for a goal with three arguments. All unrelated
# candidate heads use the original Eq.refl/rfl rule and its existing behavior.
.include "replay-equality20.inc"
.Lstage11_equality:
    cmp dword ptr [rsp+SPINE+ARGC], 2
    je .Ltry_eq_false20
    cmp dword ptr [rsp+SPINE+ARGC], 4
    je .Leq_outer_symm
    cmp dword ptr [rsp+SPINE+ARGC], 6
    jne .Lequality
    lea rsi, [rip+.Leq_trans_name]
    jmp .Leq_outer_name
.Leq_outer_symm:
    lea rsi, [rip+.Leq_symm_name]
.Leq_outer_name:
    lea rdi, [rsp+SPINE+NAME]
    call .Lsame_name
    jne .Lunknown
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Leq]
    call .Lsame_name
    jne .Lunknown

    cmp dword ptr [rsp+SPINE+ARGC], 4
    je .Ltry_prop_symm20
.Loriginal_eq20:
    # A valid goal supplies the universe once. Every recursive witness must
    # instantiate its Eq or Eq rule with this same single-element list.
    mov rsi, [rsp+UNIV]
    mov rdi, r12
    mov edx, 24
    call mathlib_olean_object
    test rax, rax
    jz .Lunknown
    cmp dword ptr [rax+4], 0x01020018
    jne .Lunknown
    cmp qword ptr [rax+16], 1
    jne .Lunknown

    # In the first four slots build (universe list, carrier, left, right).
    mov rax, [rsp]
    mov rdx, [rsp+8]
    mov rcx, [rsp+16]
    mov rsi, [rsp+UNIV]
    mov [rsp], rsi
    mov [rsp+8], rcx
    mov [rsp+16], rdx
    mov [rsp+24], rax
    mov rdi, rsp
    mov rsi, r15                    # mapped proof root from .Lcheck_outer
    sub rsi, [r12+VIEW_MAPPING]
    add rsi, [r12+VIEW_BASE]
    mov edx, 128
    call .Leq_witness
    jmp .Lchecked_return

# Check an equality witness relative to the unchanged context in r14.
# rdi points to (universe list, carrier, left, right), rsi is the proof,
# edx limits nesting. The first four slots past the spine hold the subgoal.
.equ EQ_FRAME, (SPINE+32+15) & -16
.Leq_witness:
    test edx, edx
    jz .Leq_empty
    sub dword ptr [r13+FUEL], 1
    js .Leq_empty
    push rbx
    push rbp
    push r15
    sub rsp, EQ_FRAME
    mov r15, rdi
    mov rbp, rsi
    lea ebx, [edx-1]
    call .Lexpr
    test rax, rax
    jz .Leq_reject
    cmp byte ptr [rax+7], 0
    jne .Leq_rule

    # h is a local proof. Its binder domain was formed before h existed.
    # Compare all three arguments after lifting from that lexical context.
    mov rsi, [rax+8]
    call .Lhyp_domain
    jnc .Leq_reject
    mov ebx, r14d
    sub ebx, ecx
    mov rdi, rsp
    call .Lspine
    test eax, eax
    jz .Leq_reject
    cmp dword ptr [rsp+ARGC], 3
    jne .Leq_reject
    mov rax, [rsp+UNIV]
    cmp rax, [r15]
    jne .Leq_reject
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Leq]
    call .Lsame_name
    jne .Leq_reject
    mov ebp, 1                      # expected[1..3] vs spine.args[2..0]
.Leq_hyp_arg:
    mov rdi, [r15+rbp*8]
    mov eax, 3
    sub eax, ebp
    mov rsi, [rsp+rax*8]
    mov edx, ebx
    xor ecx, ecx
    call .Lshift_equal
    test eax, eax
    jz .Leq_reject
    inc ebp
    cmp ebp, 4
    jb .Leq_hyp_arg
    jmp .Leq_accept

.Leq_rule:
    mov rsi, rbp
    mov rdi, rsp
    call .Lspine
    test eax, eax
    jz .Leq_reject
    mov rax, [r15]
    cmp rax, [rsp+UNIV]
    jne .Leq_reject
    mov [rsp+SPINE], rax
    mov rax, [r15+8]
    mov [rsp+SPINE+8], rax
    mov eax, [rsp+ARGC]
    cmp eax, 4
    je .Leq_symm
    cmp eax, 6
    je .Leq_trans
    cmp eax, 2
    jne .Leq_reject
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Leq_refl]
    call .Lsame_name
    je .Leq_refl_args11
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Lrfl]
    call .Lsame_name
    jne .Leq_reject
.Leq_refl_args11:
    mov rax, [r15+8]
    cmp rax, [rsp+8]
    jne .Leq_reject
    mov rax, [rsp]
    cmp rax, [r15+16]
    jne .Leq_reject
    cmp rax, [r15+24]
    jne .Leq_reject
.Leq_accept:
    mov eax, 1
    jmp .Leq_done

.Leq_symm:
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Leq_symm_name]
    call .Lsame_name
    jne .Leq_reject
    mov rax, [r15+8]
    cmp rax, [rsp+24]               # α
    jne .Leq_reject
    mov rax, [rsp+16]               # a = expected right
    cmp rax, [r15+24]
    jne .Leq_reject
    mov [rsp+SPINE+16], rax
    mov rax, [rsp+8]                # b = expected left
    cmp rax, [r15+16]
    jne .Leq_reject
    mov [rsp+SPINE+24], rax
    jmp .Leq_last_witness

.Leq_trans:
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Leq_trans_name]
    call .Lsame_name
    jne .Leq_reject
    mov rax, [r15+8]
    cmp rax, [rsp+40]               # α
    jne .Leq_reject
    mov rax, [r15+16]
    cmp rax, [rsp+32]               # a
    jne .Leq_reject
    mov [rsp+SPINE+16], rax
    mov rax, [r15+24]
    cmp rax, [rsp+16]               # c
    jne .Leq_reject
    mov rax, [rsp+24]               # b, used for both obligations
    mov [rsp+SPINE+24], rax
    lea rdi, [rsp+SPINE]
    mov rsi, [rsp+8]                # hab
    mov edx, ebx
    call .Leq_witness
    test eax, eax
    jz .Leq_reject
    mov rax, [rsp+24]
    mov [rsp+SPINE+16], rax
    mov rax, [r15+24]
    mov [rsp+SPINE+24], rax
.Leq_last_witness:
    lea rdi, [rsp+SPINE]
    mov rsi, [rsp]                  # hab of symm, or hbc of trans
    mov edx, ebx
    call .Leq_witness
    jmp .Leq_done
.Leq_reject:
    xor eax, eax
.Leq_done:
    add rsp, EQ_FRAME
    pop r15
    pop rbp
    pop rbx
    ret
.Leq_empty:
    xor eax, eax
    ret
