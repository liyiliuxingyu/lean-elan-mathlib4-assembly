# SPDX-License-Identifier: Apache-2.0
# @Or.elim (A B C : Prop) (h : Or A B) (left : A → C) (right : B → C).
# The well-typed disjunction comes from the local context. This establishes
# that the explicit A and B are propositions before either branch is checked.
.pushsection .rodata
.Lor_elim12: .asciz "Or.elim"
.popsection

.Lsix_args12:
    lea rdi, [rsp+SPINE+NAME]
    lea rsi, [rip+.Lor_elim12]
    call .Lsame_name
    jne .Lgoal_spine                   # other six-argument heads e.g. Eq.trans
    cmp qword ptr [rsp+SPINE+UNIV], 1
    jne .Lunknown
    cmp rbp, [rsp+SPINE+24]             # explicit C equals the goal
    jne .Lunknown
    mov rsi, [rsp+SPINE+16]             # h
    mov edx, BINDERS
    call .Llocal_type
    test rax, rax
    jz .Lunknown
    mov ebx, r14d
    sub ebx, ecx                        # lift the inferred type into Γ
    mov rdi, rsp
    mov rsi, rax
    call .Lspine
    test eax, eax
    jz .Lunknown
    cmp dword ptr [rsp+ARGC], 2
    jne .Lunknown
    cmp qword ptr [rsp+UNIV], 1
    jne .Lunknown
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Lor]
    call .Lsame_name
    jne .Lunknown
    mov rdi, [rsp+SPINE+40]             # A
    mov rsi, [rsp+8]
    mov edx, ebx
    xor ecx, ecx
    call .Lshift_equal
    test eax, eax
    jz .Lunknown
    mov rdi, [rsp+SPINE+32]             # B
    mov rsi, [rsp]
    mov edx, ebx
    xor ecx, ecx
    call .Lshift_equal
    test eax, eax
    jz .Lunknown
    mov rdi, [rsp+SPINE+40]
    mov rsi, rbp
    mov rdx, [rsp+SPINE+8]              # A → C
    call .Lcheck_arrow
    test eax, eax
    jz .Lunknown
    mov rdi, [rsp+SPINE+32]
    mov rsi, rbp
    mov rdx, [rsp+SPINE]                # B → C
    call .Lcheck_arrow
    jmp .Lchecked_return
