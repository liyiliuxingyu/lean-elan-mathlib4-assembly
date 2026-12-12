# SPDX-License-Identifier: Apache-2.0
# Init 6caaee842e9495688c1567e78c0e68dbb96942aa, Prelude.lean (And, id)
# and Core.lean (Iff). All logical constants below take no universe arguments
# except @id.{0} (P : Prop) (h : P), checked at exactly universe zero.
.pushsection .rodata
.Land_left11: .asciz "And.left"
.Land_right11: .asciz "And.right"
.Liff_intro11: .asciz "Iff.intro"
.Liff_symm18: .asciz "Iff.symm"
.Lid11: .asciz "id"
.Lpropext11: .asciz "propext"
.popsection

.Ltry_projection_or_id:
    cmp dword ptr [rsp+SPINE+ARGC], 3
    je .Ltry_named_proj
    cmp dword ptr [rsp+SPINE+ARGC], 2
    jne .Lgoal_spine
    lea rdi, [rsp+SPINE+NAME]
    lea rsi, [rip+.Lid11]
    call .Lsame_name
    jne .Ltry_of_true14
    cmp rbp, [rsp+SPINE+8]
    jne .Lunknown
    mov rsi, [rsp+SPINE+UNIV]
    mov rdi, r12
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
    mov rdi, rbp
    mov edx, r14d
    call .Lcheck
    jmp .Lchecked_return
.Ltry_named_proj:
    lea rdi, [rsp+SPINE+NAME]
    lea rsi, [rip+.Land_left11]
    call .Lsame_name
    je .Lproject_goal
    lea rdi, [rsp+SPINE+NAME]
    lea rsi, [rip+.Land_right11]
    call .Lsame_name
    jne .Lgoal_spine
.Lproject_goal:
    mov rsi, r15
    sub rsi, [r12+VIEW_MAPPING]
    add rsi, [r12+VIEW_BASE]
    mov edx, 128
    call .Llocal_type
    test rax, rax
    jz .Lunknown
    mov edx, r14d
    sub edx, ecx
    mov rdi, rbp
    mov rsi, rax
    xor ecx, ecx
    call .Lshift_equal
    jmp .Lchecked_return

# @propext (A B : Prop) : (A ↔ B) → A = B, Init/Core.lean.
# Both sides are propositions because the well-formed equality is required
# to be Eq.{1} (Sort 0) A B. The propext axiom is monomorphic.
.Ltry_propext:
    cmp dword ptr [rsp+SPINE+ARGC], 2
    je .Ltry_eq_true14
    cmp dword ptr [rsp+SPINE+ARGC], 3
    jne .Lstage11_equality
    lea rdi, [rsp+SPINE+NAME]
    lea rsi, [rip+.Lpropext11]
    call .Lsame_name
    jne .Lunknown
    cmp qword ptr [rsp+SPINE+UNIV], 1
    jne .Lunknown
    mov rdi, rsp
    call .Lprop_eq14
    test eax, eax
    jz .Lunknown
    mov rdi, [rsp+8]
    cmp rdi, [rsp+SPINE+16]
    jne .Lunknown
    mov rsi, [rsp]
    cmp rsi, [rsp+SPINE+8]
    jne .Lunknown
    mov rdx, [rsp+SPINE]
    jmp .Liff_witness_call
.Liff_goal11:
    mov rdi, [rsp+8]
    mov rsi, [rsp]
    # Iff.mp/mpr have an earlier elimination dispatch; use mapped pointer
    # saved before any proof-head discriminator for universal correctness.
    mov rdx, r15
    sub rdx, [r12+VIEW_MAPPING]
    add rdx, [r12+VIEW_BASE]
.Liff_witness_call:
    call .Liff_witness
    jmp .Lchecked_return

# Check a proof of A ↔ B under Γ. Consumes the actual serialized proof and
# independently compares each endpoint (after lifting when it is a local).
.Liff_witness:
    push rbx
    push rbp
    push r15
    sub rsp, (SPINE+15) & -16
    mov rbx, rdi                        # A
    mov rbp, rsi                        # B
    mov r15, rdx
.Liff_witness_again:
    mov rsi, r15
    mov edx, BINDERS
    call .Llocal_type
    test rax, rax
    jz .Liff_witness_const
    mov r15d, r14d
    sub r15d, ecx
    mov rsi, rax
    mov rdi, rsp
    call .Lspine
    test eax, eax
    jz .Liff_fail
    cmp dword ptr [rsp+ARGC], 2
    jne .Liff_fail
    cmp qword ptr [rsp+UNIV], 1
    jne .Liff_fail
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Liff]
    call .Lsame_name
    jne .Liff_fail
    mov rdi, rbx
    mov rsi, [rsp+8]
    mov edx, r15d
    xor ecx, ecx
    call .Lshift_equal
    test eax, eax
    jz .Liff_fail
    mov rdi, rbp
    mov rsi, [rsp]
    mov edx, r15d
    xor ecx, ecx
    call .Lshift_equal
    jmp .Liff_done
.Liff_witness_const:
    mov rsi, r15
    mov rdi, rsp
    call .Lspine
    test eax, eax
    jz .Liff_fail
    cmp qword ptr [rsp+UNIV], 1
    jne .Liff_init_rule
    cmp dword ptr [rsp+ARGC], 4
    jne .Liff_witness_refl
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Liff_intro11]
    call .Lsame_name
    jne .Liff_init_rule
    # @Iff.intro A B : (A → B) → (B → A) → (A ↔ B).
    cmp rbx, [rsp+24]
    jne .Liff_fail
    cmp rbp, [rsp+16]
    jne .Liff_fail
    mov rdi, rbx
    mov rsi, rbp
    mov rdx, [rsp+8]
    call .Lcheck_arrow
    test eax, eax
    jz .Liff_fail
    mov rdi, rbp
    mov rsi, rbx
    mov rdx, [rsp]
    call .Lcheck_arrow
    jmp .Liff_done
.Liff_witness_refl:
    cmp dword ptr [rsp+ARGC], 3
    jne .Liff_test_refl
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Liff_symm18]
    call .Lsame_name
    jne .Liff_init_rule
    # @Iff.symm A B h proves B ↔ A only when h proves A ↔ B.
    cmp rbp, [rsp+16]
    jne .Liff_fail
    cmp rbx, [rsp+8]
    jne .Liff_fail
    sub dword ptr [r13+FUEL], 1
    js .Liff_fail
    xchg rbx, rbp
    mov r15, [rsp]
    jmp .Liff_witness_again
.Liff_test_refl:
    cmp dword ptr [rsp+ARGC], 1
    jne .Liff_init_rule
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Liff_refl]
    call .Lsame_name
    je .Liff_witness_same
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Liff_rfl]
    call .Lsame_name
    jne .Liff_init_rule
.Liff_witness_same:
    cmp rbx, rbp
    jne .Liff_compare20
    cmp rbx, [rsp]
    sete al
    movzx eax, al
    jmp .Liff_done
.Liff_compare20:
    cmp rbx, [rsp]
    je .Liff_endpoints20
    cmp rbp, [rsp]
    jne .Liff_fail
.Liff_endpoints20:
    mov rdi, rbx
    mov rsi, rbp
    call .Ldefeq20
    jmp .Liff_done
.Liff_init_rule:
    mov rdi, rbx
    mov rsi, rbp
    mov rdx, rsp
    call .Liff_init_witness
    jmp .Liff_done
.Liff_fail:
    xor eax, eax
.Liff_done:
    add rsp, (SPINE+15) & -16
    pop r15
    pop rbp
    pop rbx
    ret

# Infer types for bvars and nested conjunction projections. Return serialized
# type and its lexical depth (rax, ecx); inference never trusts a claimed
# implicit argument without checking it against the source hypothesis.
.Llocal_type:
    test edx, edx
    jz .Llocal_none
    sub dword ptr [r13+FUEL], 1
    js .Llocal_none
    push rbp
    push rbx
    push r15
    sub rsp, SPINE+24                  # padded to a multiple of 16
    mov rbp, rsi
    mov ebx, edx
    call .Lexpr
    test rax, rax
    jz .Llocal_return
    movzx edx, byte ptr [rax+7]
    test edx, edx
    jne .Llocal_projection
    mov rsi, [rax+8]
    call .Lhyp_domain
    mov rax, rsi
    jc .Llocal_return
    jmp .Llocal_fail
.Llocal_projection:
    mov qword ptr [rsp+SPINE], 0        # zero for kernel Expr.proj
    cmp edx, 11
    jne .Llocal_application
    mov r15, [rax+16]                  # Nat field index, boxed 0 or 1
    cmp r15, 1
    je .Lraw_index
    cmp r15, 3
    jne .Llocal_fail
.Lraw_index:
    shr r15, 1                         # 0 selects left, 1 right
    mov rbp, [rax+24]
    mov rsi, [rax+8]                   # actual structure Name must be And
    mov rdi, r12
    lea rdx, [rsp+NAME]
    mov ecx, SPINE-NAME
    call mathlib_olean_name_format
    test eax, eax
    js .Llocal_fail
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Land]
    call .Lsame_name
    jne .Llocal_fail
    jmp .Llocal_owner
.Llocal_application:
    cmp edx, 5
    jne .Llocal_fail
    mov rdi, rsp
    mov rsi, rbp
    call .Lspine
    test eax, eax
    jz .Llocal_fail
    cmp dword ptr [rsp+ARGC], 3
    jne .Llocal_fail
    cmp qword ptr [rsp+UNIV], 1
    jne .Llocal_fail
    xor r15d, r15d
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Land_left11]
    call .Lsame_name
    je .Llocal_operands
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Land_right11]
    call .Lsame_name
    jne .Llocal_fail
    inc r15d
.Llocal_operands:
    mov rax, [rsp+16]
    mov [rsp+SPINE], rax               # explicit left type
    mov rax, [rsp+8]
    mov [rsp+SPINE+8], rax             # explicit right type
    mov rbp, [rsp]
.Llocal_owner:
    lea edx, [rbx-1]
    mov rsi, rbp
    call .Llocal_type
    test rax, rax
    jz .Llocal_fail
    mov ebx, ecx                       # type formation depth
    mov rsi, rax
    mov rdi, rsp
    call .Lspine
    test eax, eax
    jz .Llocal_fail
    cmp dword ptr [rsp+ARGC], 2
    jne .Llocal_fail
    cmp qword ptr [rsp+UNIV], 1
    jne .Llocal_fail
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Land]
    call .Lsame_name
    jne .Llocal_fail
    cmp qword ptr [rsp+SPINE], 0
    je .Llocal_pick
    mov rdi, [rsp+SPINE]
    mov rsi, [rsp+8]
    mov edx, r14d
    sub edx, ebx
    xor ecx, ecx
    call .Lshift_equal
    test eax, eax
    jz .Llocal_fail
    mov rdi, [rsp+SPINE+8]
    mov rsi, [rsp]
    mov edx, r14d
    sub edx, ebx
    xor ecx, ecx
    call .Lshift_equal
    test eax, eax
    jz .Llocal_fail
.Llocal_pick:
    xor r15d, 1
    mov rax, [rsp+r15*8]
    mov ecx, ebx
    jmp .Llocal_return
.Llocal_fail:
    xor eax, eax
.Llocal_return:
    add rsp, SPINE+24
    pop r15
    pop rbx
    pop rbp
    ret
.Llocal_none:
    xor eax, eax
    ret

# Check proof rdx against the nondependent A → B without synthesizing a
# serialized forall. A and B are expressed in the current lexical context.
.Lcheck_arrow:
    push rbx
    push rbp
    push r14
    push r15
    sub rsp, 8
    mov rbx, rdi                       # A
    mov rbp, rsi                       # B
    mov r15, rdx
    mov rsi, r15
    call .Lexpr
    test rax, rax
    jz .Larrow_done
    cmp byte ptr [rax+7], 6
    jne .Larrow_local
    cmp r14d, BINDERS
    jae .Larrow_fail
    cmp rbx, [rax+16]                  # exact domain of lambda under Γ
    jne .Larrow_fail
    mov r15, [rax+24]
    mov [r13+r14*8], rbx
    inc r14
    mov rsi, r15
    mov edx, 128
    call .Llocal_type
    test rax, rax
    jz .Larrow_closed
    # B is formed before the argument, and the inferred type of a local
    # projection is formed no later than the argument's own domain.
    lea edx, [r14-1]
    sub edx, ecx
    mov rdi, rbp
    mov rsi, rax
    xor ecx, ecx
    call .Lshift_equal
    jmp .Larrow_done
.Larrow_closed:
    # If B is invariant under lifting (has no loose bvars), the same
    # physical node represents the target beneath the new lambda.
    mov rdi, rbp
    mov rsi, rbp
    mov edx, 1
    xor ecx, ecx
    call .Lshift_equal
    test eax, eax
    jz .Larrow_fail
    mov rdi, rbp
    mov rsi, r15
    mov edx, r14d
    call .Lcheck
    jmp .Larrow_done
.Larrow_local:
    mov rsi, r15
    mov edx, 128
    call .Llocal_type
    test rax, rax
    jz .Larrow_fail
    mov edx, r14d
    sub edx, ecx
    mov [rsp], edx                     # d = current depth - formation depth
    mov rsi, rax
    call .Lexpr
    test rax, rax
    jz .Larrow_fail
    cmp byte ptr [rax+7], 7
    jne .Larrow_fail
    mov r15, rax
    mov rdi, rbx
    mov rsi, [r15+16]
    mov edx, [rsp]
    xor ecx, ecx
    call .Lshift_equal
    test eax, eax
    jz .Larrow_fail
    mov rdi, rbp
    mov rsi, [r15+24]
    mov edx, [rsp]
    dec edx                            # account for the unused formal binder
    bts rdx, 63                        # forbid it at the recursive cutoff
    xor ecx, ecx
    call .Lshift_equal
    jmp .Larrow_done
.Larrow_fail:
    xor eax, eax
.Larrow_done:
    add rsp, 8
    pop r15
    pop r14
    pop rbp
    pop rbx
    ret
