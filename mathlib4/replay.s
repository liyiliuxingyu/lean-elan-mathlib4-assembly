# SPDX-License-Identifier: Apache-2.0
# Check a small proof fragment relative to a well-formed theorem statement and
# the pinned Init signature. All expression references are serialized pointers.
.intel_syntax noprefix
.include "olean_layout.inc"
.equ BINDERS, 128
.equ FUEL, 8*BINDERS
.equ BAD, FUEL+4
# Each application spine stores the outermost argument first.
.equ ARGC, 48
.equ UNIV, 56
.equ NAME, 64
.equ SPINE, 104
.section .rodata
.Lsizes: .byte 24,24,24,24,32,32,48,48,56,24,32,40
.Lfields: .byte 1,1,1,1,2,2,3,3,4,1,2,3
.Ltrue: .asciz "True"
.Lintro: .asciz "True.intro"
.Lor: .asciz "Or"
.Linl: .asciz "Or.inl"
.Linr: .asciz "Or.inr"
.Lfalse: .asciz "False"
.Labsurd: .asciz "False.elim"
.Lrfl: .asciz "rfl"
.Land: .asciz "And"
.Lpair: .asciz "And.intro"
.Liff: .asciz "Iff"
.Lmp: .asciz "Iff.mp"
.Lmpr: .asciz "Iff.mpr"
.Liff_rfl: .asciz "Iff.rfl"
.Liff_refl: .asciz "Iff.refl"
.Leq: .asciz "Eq"
.Leq_refl: .asciz "Eq.refl"
.text
.globl mathlib_replay
.type mathlib_replay,@function
# (view, type file offset, proof file offset) -> 1 verified, 0 unverified,
# -1 malformed traversed expression. No cache hash is trusted for equality.
mathlib_replay:
    test rdi, rdi
    jz .Lno_view
    push r12
    push r13
    sub rsp, FUEL+8
    sub rsp, 8
    mov r12, rdi
    mov r13, rsp
    mov dword ptr [r13+FUEL], 4096
    mov dword ptr [r13+BAD], 0
    add rsi, [r12+VIEW_BASE]
    jc .Lbad_root
    add rdx, [r12+VIEW_BASE]
    jc .Lbad_root
    mov rdi, rsi
    mov rsi, rdx
    xor edx, edx
    call .Lcheck
    cmp dword ptr [r13+BAD], 0
    je .Lreturn
.Lbad_root:
    mov eax, -1
.Lreturn:
    add rsp, FUEL+16
    pop r13
    pop r12
    ret
.Lno_view:
    mov eax, -1
    ret
.size mathlib_replay,.-mathlib_replay

# rsi=serialized expression. Validate the tag, object field count and the
# byte span used for this constructor before reading its fields.
.Lexpr:
    sub rsp, 8
    mov rdi, r12
    mov edx, 8
    call mathlib_olean_object
    test rax, rax
    jz .Lbad_expr
    movzx ecx, byte ptr [rax+7]
    cmp ecx, 11
    ja .Lbad_expr
    lea rdx, [rip+.Lfields]
    mov dl, [rdx+rcx]
    cmp [rax+6], dl
    jne .Lbad_expr
    lea rdx, [rip+.Lsizes]
    movzx edx, byte ptr [rdx+rcx]
    cmp [rax+4], dx
    jne .Lbad_expr
    call mathlib_olean_object
    test rax, rax
    jnz .Lexpr_done
.Lbad_expr:
    mov dword ptr [r13+BAD], 1
    xor eax, eax
.Lexpr_done:
    add rsp, 8
    ret

# rdi=serialized goal, rsi=serialized proof, edx=context length.
.Lcheck:
    push rbp
    push rbx
    push r14
    push r15
    sub rsp, 2*SPINE+8
    mov rbp, rdi
    mov rbx, rsi
    mov r14d, edx
.Lcheck_outer:
    sub dword ptr [r13+FUEL], 1
    js .Lunknown
    mov rsi, rbx
    call .Lexpr
    test rax, rax
    jz .Lunknown
    mov r15, rax
    mov rsi, rbp
    call .Lexpr
    test rax, rax
    jz .Lunknown
    cmp byte ptr [r15+7], 6             # lambda introduction
    jne .Lterminal
    cmp byte ptr [rax+7], 7
    jne .Lunknown
    cmp r14d, BINDERS
    jae .Lunknown
    mov rdi, [rax+16]
    cmp rdi, [r15+16]                  # identical domain in same context
    jne .Lunknown
    mov [r13+r14*8], rdi
    inc r14d
    mov rbp, [rax+24]
    mov rbx, [r15+24]
    jmp .Lcheck_outer
.Lterminal:
    cmp byte ptr [r15+7], 11
    je .Lproject_goal
    cmp byte ptr [r15+7], 0            # exact bound hypothesis
    jne .Lapplications
    mov rcx, [r15+8]
    test cl, 1
    jz .Lunknown
    shr rcx, 1
    cmp rcx, r14
    jae .Lunknown
    # Domain was formed before its own binder; lift by index+1.
    lea rdx, [rcx+1]
    mov rsi, r14
    sub rsi, rdx
    mov rsi, [r13+rsi*8]
    mov rdi, rbp
    xor ecx, ecx                       # inner binder cutoff
    call .Lshift_equal
    jmp .Lchecked_return
.Lapplications:
    # A local function applied to a local argument or conjunction projection.
    cmp byte ptr [r15+7], 5
    jne .Lconstant_rule
    mov rsi, [r15+8]
    call .Lexpr
    test rax, rax
    jz .Lunknown
    cmp byte ptr [rax+7], 0
    jne .Lconstant_rule
    mov rsi, [rax+8]
    call .Lhyp_domain
    jnc .Lunknown
    mov [rsp], ecx                   # context depth at function's domain
    call .Lexpr
    test rax, rax
    jz .Lunknown
    cmp byte ptr [rax+7], 7
    jne .Lunknown
    mov rbx, rax                     # function's forall type
    mov rsi, [r15+16]
    mov edx, BINDERS
    call .Llocal_type
    test rax, rax
    jz .Lunknown
    mov rsi, rax                     # actual argument type
    mov rdi, [rbx+16]                # function's domain
    mov edx, [rsp]
    sub edx, ecx
    jnc .Lapplication_domain
    # Compare in the deeper of the two type-formation contexts.
    neg edx
    xchg rdi, rsi
.Lapplication_domain:
    xor ecx, ecx
    call .Lshift_equal
    test eax, eax
    jz .Lunknown
    mov rdi, rbp
    mov rsi, [rbx+24]
    mov edx, r14d
    sub edx, [rsp]
    dec edx
    bts rdx, 63                      # reject dependency on the formal
    xor ecx, ecx
    call .Lshift_equal
    jmp .Lchecked_return
.Lconstant_rule:
    mov rsi, rbx
    lea rdi, [rsp+SPINE]
    call .Lspine
    test eax, eax
    jz .Lunknown
    cmp dword ptr [rsp+SPINE+ARGC], 6
    je .Lsix_args12
    cmp dword ptr [rsp+SPINE+ARGC], 4
    jne .Ltry_projection_or_id
    lea rdi, [rsp+SPINE+NAME]
    lea rsi, [rip+.Lmp]
    call .Lsame_name
    mov ebx, 2                      # mp proves the second proposition
    je .Liff_elim
    lea rdi, [rsp+SPINE+NAME]
    lea rsi, [rip+.Lmpr]
    call .Lsame_name
    jne .Lgoal_spine
    mov ebx, 3                      # mpr proves the first
.Liff_elim:
    cmp qword ptr [rsp+SPINE+UNIV], 1
    jne .Lunknown
    cmp rbp, [rsp+SPINE+rbx*8]
    jne .Lunknown
    mov rsi, [rsp+SPINE+8]         # local biconditional proof
    call .Lexpr
    test rax, rax
    jz .Lunknown
    cmp byte ptr [rax+7], 0
    jne .Lunknown
    mov rsi, [rax+8]
    call .Lhyp_domain
    jnc .Lunknown
    mov r15, r14
    sub r15, rcx                    # raise domain into current context
    mov rdi, rsp
    call .Lspine
    test eax, eax
    jz .Lunknown
    cmp dword ptr [rsp+ARGC], 2
    jne .Lunknown
    cmp qword ptr [rsp+UNIV], 1
    jne .Lunknown
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Liff]
    call .Lsame_name
    jnz .Lunknown
    mov rdi, [rsp+SPINE+24]        # first explicit type argument
    mov rsi, [rsp+8]
    mov rdx, r15
    xor ecx, ecx
    call .Lshift_equal
    test eax, eax
    jz .Lunknown
    mov rdi, [rsp+SPINE+16]
    mov rsi, [rsp]
    mov rdx, r15
    xor ecx, ecx
    call .Lshift_equal
    test eax, eax
    jz .Lunknown
    xor ebx, 1                      # input is the opposite side
    mov rdi, [rsp+SPINE+rbx*8]
    mov rsi, [rsp+SPINE]
    mov edx, r14d
    call .Lcheck
    jmp .Lchecked_return
.Ltry_false_elim:
    cmp dword ptr [rsp+SPINE+ARGC], 2
    jne .Lgoal_spine
    lea rdi, [rsp+SPINE+NAME]
    lea rsi, [rip+.Labsurd]
    call .Lsame_name
    jnz .Lgoal_spine
    # False.elim.{0} goal h, with h a bound proof of False.
    cmp rbp, [rsp+SPINE+8]
    jne .Lunknown
    mov rdi, r12
    mov rsi, [rsp+SPINE+UNIV]
    mov edx, 24
    call mathlib_olean_object
    test rax, rax
    jz .Lunknown
    cmp dword ptr [rax+4], 0x01020018
    jne .Lunknown
    cmp qword ptr [rax+8], 1
    jne .Lunknown
    cmp qword ptr [rax+16], 1
    jne .Lunknown
    mov rsi, [rsp+SPINE]
    call .Lexpr
    test rax, rax
    jz .Lunknown
    cmp byte ptr [rax+7], 0
    jne .Lunknown
    mov rsi, [rax+8]
    call .Lhyp_domain
    jnc .Lunknown
    mov rdi, rsp
    call .Lspine
    test eax, eax
    jz .Lunknown
    cmp dword ptr [rsp+ARGC], 0
    jne .Lunknown
    cmp qword ptr [rsp+UNIV], 1
    jne .Lunknown
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Lfalse]
    call .Lsame_name
    jnz .Lunknown
    jmp .Lverified
.Lgoal_spine:
    mov rsi, rbp
    mov rdi, rsp
    call .Lspine
    test eax, eax
    jz .Lunknown
    # Match both heads, complete arities and universe lists.
    cmp dword ptr [rsp+ARGC], 3
    je .Ltry_propext
    cmp qword ptr [rsp+UNIV], 1
    jne .Lunknown
    cmp dword ptr [rsp+ARGC], 2
    jne .Lknown_mono
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Liff]
    call .Lsame_name
    je .Liff_goal11
.Lknown_mono:
    cmp qword ptr [rsp+SPINE+UNIV], 1
    jne .Lunknown
    cmp dword ptr [rsp+ARGC], 0
    je .Ltruth
    cmp dword ptr [rsp+ARGC], 2
    jne .Lunknown
    cmp dword ptr [rsp+SPINE+ARGC], 4
    je .Lconjunction
    cmp dword ptr [rsp+SPINE+ARGC], 3
    je .Ldisjunction
    jmp .Lunknown
.Ltruth:
    cmp dword ptr [rsp+SPINE+ARGC], 0
    jne .Lunknown
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Ltrue]
    call .Lsame_name
    jnz .Lunknown
    lea rdi, [rsp+SPINE+NAME]
    lea rsi, [rip+.Lintro]
    call .Lsame_name
    jnz .Lunknown
    jmp .Lverified
.Ldisjunction:
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Lor]
    call .Lsame_name
    jnz .Lunknown
    mov rax, [rsp+8]
    cmp rax, [rsp+SPINE+16]
    jne .Lunknown
    mov rax, [rsp]
    cmp rax, [rsp+SPINE+8]
    jne .Lunknown
    lea rdi, [rsp+SPINE+NAME]
    lea rsi, [rip+.Linl]
    call .Lsame_name
    mov rdi, [rsp+8]
    je .Ldisjunct
    lea rdi, [rsp+SPINE+NAME]
    lea rsi, [rip+.Linr]
    call .Lsame_name
    jne .Lunknown
    mov rdi, [rsp]
.Ldisjunct:
    mov rsi, [rsp+SPINE]
    mov edx, r14d
    call .Lcheck
    jmp .Lchecked_return
.Lconjunction:
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Land]
    call .Lsame_name
    jnz .Lunknown
    lea rdi, [rsp+SPINE+NAME]
    lea rsi, [rip+.Lpair]
    call .Lsame_name
    jnz .Lunknown
    mov rdi, [rsp+8]                  # left proposition, then its proof
    cmp rdi, [rsp+SPINE+24]
    jne .Lunknown
    mov rax, [rsp]
    cmp rax, [rsp+SPINE+16]
    jne .Lunknown
    mov rsi, [rsp+SPINE+8]
    mov edx, r14d
    call .Lcheck
    test eax, eax
    jz .Lunknown
    mov rdi, [rsp]
    mov rsi, [rsp+SPINE]
    mov edx, r14d
    call .Lcheck
    jmp .Lchecked_return
.Lequality:
    cmp dword ptr [rsp+SPINE+ARGC], 1
    jbe .Lprop_eq_signature18
    cmp dword ptr [rsp+SPINE+ARGC], 2
    jne .Lunknown
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Leq]
    call .Lsame_name
    jnz .Lunknown
    lea rdi, [rsp+SPINE+NAME]
    lea rsi, [rip+.Leq_refl]
    call .Lsame_name
    jz .Leq_universe
    lea rdi, [rsp+SPINE+NAME]
    lea rsi, [rip+.Lrfl]
    call .Lsame_name
    jnz .Lunknown
.Leq_universe:
    mov rsi, [rsp+UNIV]
    cmp rsi, [rsp+SPINE+UNIV]
    jne .Lunknown
    mov rdi, r12
    mov edx, 24
    call mathlib_olean_object
    test rax, rax
    jz .Lunknown
    cmp dword ptr [rax+4], 0x01020018 # exactly one universe argument
    jne .Lunknown
    cmp qword ptr [rax+16], 1
    jne .Lunknown
    mov rcx, [rax+8]                  # single universe level of Eq
    mov rax, [rsp+16]                 # α
    cmp rax, [rsp+SPINE+8]
    jne .Lunknown
    mov rax, [rsp+SPINE]              # actual reflexivity witness
    cmp rax, [rsp]                    # right endpoint
    jne .Lrefl_left14
    cmp rax, [rsp+8]                  # both endpoints identical
    je .Lverified
    jmp .Lrefl_level14
.Lrefl_left14:
    cmp rax, [rsp+8]
    jne .Lunknown                     # no inferred type for a third term
.Lrefl_level14:
    cmp rcx, 1                        # at Sort 0 both endpoints prove α
    je .Lverified
    # One endpoint is literally the witness. Both endpoints have the
    # required type because the enclosing statement is well formed.
    mov rdi, [rsp+8]
    mov rsi, [rsp]
    call .Ldefeq20
    jmp .Lchecked_return
.Lprop_eq_signature18:
    mov rdi, rsp
    call .Lprop_eq14
    test eax, eax
    jz .Lunknown
    mov rdi, [rsp+8]
    mov rsi, [rsp]
    lea rdx, [rsp+SPINE]
    call .Lprop_eq_init_witness
    jmp .Lchecked_return
.include "replay-rules12-or.inc"
.include "replay-rules11-logic.inc"
.include "replay-prop14.inc"
.include "replay-rules11-eq.inc"
.include "replay-rules11-iff-init.inc"
.include "replay-defeq20.inc"
.Lverified:
    mov eax, 1
    jmp .Lchecked_return
.Lunknown:
    xor eax, eax
.Lchecked_return:
    add rsp, 2*SPINE+8
    pop r15
    pop r14
    pop rbx
    pop rbp
    ret

# Decode a local reference in the current proof context. CF indicates success.
.Lhyp_domain:
    test sil, 1
    jz .Lnot_local
    shr rsi, 1
    cmp rsi, r14
    jae .Lnot_local
    mov ecx, r14d
    sub ecx, esi
    dec ecx
    mov rsi, [r13+rcx*8]
    stc
    ret
.Lnot_local:
    clc
    ret

# Compare goal with a lifted hypothesis domain. Shared open nodes must still
# be traversed. Support bound variables, const/sort, applications and binders.
# rdi=goal, rsi=domain, rdx=lift distance, rcx=inner binder cutoff.
.Lshift_equal:
    push rbx
    push rbp
    push r14
    push r15
    sub rsp, 8
    mov rbp, rdi
    mov r14, rdx
    mov r15, rcx
    sub dword ptr [r13+FUEL], 1
    js .Ldifferent
    call .Lexpr
    test rax, rax
    jz .Ldifferent
    mov rbx, rax
    mov rsi, rbp
    call .Lexpr
    test rax, rax
    jz .Ldifferent
    mov rbp, rax
    movzx eax, byte ptr [rax+7]
    cmp al, [rbx+7]
    jne .Ldifferent
    test eax, eax
    je .Lindex
    cmp eax, 3
    je .Lfirst_field
    cmp eax, 4
    je .Lconstant
    cmp eax, 5
    je .Lapp
    cmp eax, 6
    je .Lbinder
    cmp eax, 7
    jne .Ldifferent
.Lbinder:
    mov rdi, [rbp+16]
    mov rsi, [rbx+16]
    mov rdx, r14
    mov rcx, r15
    call .Lshift_equal
    test eax, eax
    jz .Ldifferent
    mov rdi, [rbp+24]
    mov rsi, [rbx+24]
    inc r15
    jmp .Lchild
.Lapp:
    mov rdi, [rbp+8]
    mov rsi, [rbx+8]
    mov rdx, r14
    mov rcx, r15
    call .Lshift_equal
    test eax, eax
    jz .Ldifferent
    mov rdi, [rbp+16]
    mov rsi, [rbx+16]
.Lchild:
    mov rdx, r14
    mov rcx, r15
    call .Lshift_equal
    jmp .Lequal_return
.Lconstant:
    mov rax, [rbp+16]
    cmp rax, [rbx+16]
    jne .Ldifferent
.Lfirst_field:
    mov rax, [rbp+8]
    cmp rax, [rbx+8]
    sete al
    movzx eax, al
    jmp .Lequal_return
.Lindex:
    mov rax, [rbx+8]
    test al, 1
    jz .Ldifferent
    shr rax, 1
    # With a domain formed under a function's own formal argument, its
    # occurrence at this cutoff must be rejected (nondependent codomain).
    btr r14, 63
    jnc .Lindex_cutoff
    cmp rax, r15
    je .Ldifferent
.Lindex_cutoff:
    cmp rax, r15
    jb .Lcompare_index
    add rax, r14
    jc .Ldifferent
.Lcompare_index:
    mov rcx, [rbp+8]
    test cl, 1
    jz .Ldifferent
    shr rcx, 1
    cmp rax, rcx
    sete al
    movzx eax, al
    jmp .Lequal_return
.Ldifferent:
    xor eax, eax
.Lequal_return:
    add rsp, 8
    pop r15
    pop r14
    pop rbp
    pop rbx
    ret

# Collect at most six arguments and the exact escaped constant name.
.Lspine:
    push rbx
    push rbp
    sub rsp, 8
    mov rbx, rdi
    xor ebp, ebp
.Lpeel:
    call .Lexpr
    test rax, rax
    jz .Lspine_no
    cmp byte ptr [rax+7], 5
    jne .Lhead
    cmp ebp, ARGC/8
    je .Lspine_no
    mov rcx, [rax+16]
    mov [rbx+rbp*8], rcx
    inc ebp
    mov rsi, [rax+8]
    jmp .Lpeel
.Lhead:
    cmp byte ptr [rax+7], 4
    jne .Lspine_no
    mov [rbx+ARGC], ebp
    mov rcx, [rax+16]
    mov [rbx+UNIV], rcx
    mov rsi, [rax+8]
    mov rdi, r12
    lea rdx, [rbx+NAME]
    mov ecx, SPINE-NAME
    call mathlib_olean_name_format
    test eax, eax
    setns al
    movzx eax, al
    jmp .Lspine_return
.Lspine_no:
    xor eax, eax
.Lspine_return:
    add rsp, 8
    pop rbp
    pop rbx
    ret
.Lsame_name:
    lodsb
    scasb
    jne .Lname_done
    test al, al
    jne .Lsame_name
.Lname_done:
    ret
.section .note.GNU-stack,"",@progbits

.section .rodata
.Lclosed_label: .ascii "verified-closed\t"
.equ CLOSED_LEN, .-.Lclosed_label
.Lrelative_label: .ascii "verified-relative\t"
.equ RELATIVE_LEN, .-.Lrelative_label
.Lunknown_label: .ascii "unverified\t"
.equ UNKNOWN_LEN, .-.Lunknown_label
.text
.globl mathlib_replay_classify
.type mathlib_replay_classify,@function
# As for mathlib_replay. Additionally return the TSV prefix (rdx,ecx);
# eax=2 when the statement has itself been checked in the closed fragment.
mathlib_replay_classify:
    xor ecx, ecx                        # file offset zero cannot be a declaration
    jmp .Lclassify_record
.globl mathlib_replay_classify_decl
.type mathlib_replay_classify_decl,@function
# (view, statement offset, proof offset, ConstantInfo record offset).
mathlib_replay_classify_decl:
.Lclassify_record:
    push rdi
    push rsi
    push rcx
    call mathlib_replay
    mov rdi, [rsp+16]
    mov rsi, [rsp+8]
    test eax, eax
    jle .Llabel_unknown
    mov rdx, [rsp]
    test rdx, rdx
    jz .Lold_closed
    call mathlib_replay_closed_decl
    jmp .Lclosed_result
.Lold_closed:
    call mathlib_replay_closed
.Lclosed_result:
    test eax, eax
    jz .Llabel_relative
    lea rdx, [rip+.Lclosed_label]
    mov ecx, CLOSED_LEN
    mov eax, 2
    jmp .Llabel_done
.Llabel_relative:
    lea rdx, [rip+.Lrelative_label]
    mov ecx, RELATIVE_LEN
    mov eax, 1
    jmp .Llabel_done
.Llabel_unknown:
    lea rdx, [rip+.Lunknown_label]
    mov ecx, UNKNOWN_LEN
.Llabel_done:
    add rsp, 24
    ret
.size mathlib_replay_classify_decl,.-mathlib_replay_classify_decl
.size mathlib_replay_classify,.-mathlib_replay_classify

.section .rodata
.Ltaut: .ascii "classical-tautology\t"
.equ TAUT_LEN, .-.Ltaut
.Lundecided: .ascii "not-established\t"
.equ UNDEC_LEN, .-.Lundecided
.text
.globl mathlib_decide_classify
.type mathlib_decide_classify,@function
# Separately decide the proposition. This command does not inspect its proof.
mathlib_decide_classify:
    sub rsp, 8
    call mathlib_decide_prop
    add rsp, 8
    test eax, eax
    jz .Lno_decision
    lea rdx, [rip+.Ltaut]
    mov ecx, TAUT_LEN
    ret
.Lno_decision:
    lea rdx, [rip+.Lundecided]
    mov ecx, UNDEC_LEN
    ret
.size mathlib_decide_classify,.-mathlib_decide_classify
