# SPDX-License-Identifier: Apache-2.0
# Fixed Init.SimpLemmas signatures. The of_eq_true branches read the actual
# stored witness and match both its universe list and its instantiated type.
.pushsection .rodata
.Lof_true14: .asciz "of_eq_true"
.Leq_true14: .asciz "eq_true"
.Leq_self14: .asciz "eq_self"
.Liff_self14: .asciz "iff_self"
.popsection

# rdi points to a three-argument goal spine. It must be Eq.{1} (Sort 0) P Q.
.Lprop_eq14:
    push rbx
    mov rbx, rdi
    lea rdi, [rbx+NAME]
    lea rsi, [rip+.Leq]
    call .Lsame_name
    jne .Lnot_prop_eq14
    mov rsi, [rbx+UNIV]
    mov rdi, r12
    mov edx, 24
    call mathlib_olean_object
    test rax, rax
    jz .Lnot_prop_eq14
    cmp dword ptr [rax+4], 0x01020018
    jne .Lnot_prop_eq14
    cmp qword ptr [rax+16], 1
    jne .Lnot_prop_eq14
    mov rsi, [rax+8]
    mov rdi, r12
    mov edx, 24
    call mathlib_olean_object
    test rax, rax
    jz .Lnot_prop_eq14
    cmp dword ptr [rax+4], 0x01010018  # Level.succ
    jne .Lnot_prop_eq14
    cmp qword ptr [rax+8], 1
    jne .Lnot_prop_eq14
    mov rsi, [rbx+16]
    call .Lexpr
    test rax, rax
    jz .Lnot_prop_eq14
    cmp byte ptr [rax+7], 3            # Expr.sort
    jne .Lnot_prop_eq14
    cmp qword ptr [rax+8], 1
    jne .Lnot_prop_eq14
    mov eax, 1
    pop rbx
    ret
.Lnot_prop_eq14:
    xor eax, eax
    pop rbx
    ret

# @eq_true P h : P = True. A well-formed equality at this carrier entails
# that P is a proposition. Recheck h at P in the same local context.
.Ltry_eq_true14:
    lea rdi, [rsp+SPINE+NAME]
    lea rsi, [rip+.Leq_true14]
    call .Lsame_name
    jne .Lstage11_equality
    cmp qword ptr [rsp+SPINE+UNIV], 1
    jne .Lunknown
    mov rdi, rsp
    call .Lprop_eq14
    test eax, eax
    jz .Lunknown
    mov rbx, [rsp+8]
    cmp rbx, [rsp+SPINE+8]
    jne .Lunknown
    mov rdi, rsp
    mov esi, 1
    call .Lcheck_truth21
    test eax, eax
    jnz .Lverified
    mov rsi, [rsp]                    # right endpoint must be exactly True
    mov rdi, rsp
    call .Lspine
    test eax, eax
    jz .Lunknown
    cmp dword ptr [rsp+ARGC], 0
    jne .Lunknown
    cmp qword ptr [rsp+UNIV], 1
    jne .Lunknown
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Ltrue]
    call .Lsame_name
    jne .Lunknown
    mov rdi, rbx
    mov rsi, [rsp+SPINE]
    mov edx, r14d
    call .Lcheck
    jmp .Lchecked_return

# @of_eq_true P h : P. Recognize h = @eq_self.{u} α a or @iff_self A.
# Every witness operand is anchored in the already well-formed target P.
.Ltry_of_true14:
    lea rdi, [rsp+SPINE+NAME]
    lea rsi, [rip+.Lof_true14]
    call .Lsame_name
    jne .Ltry_false_elim
    cmp qword ptr [rsp+SPINE+UNIV], 1
    jne .Lunknown
    cmp rbp, [rsp+SPINE+8]
    jne .Lunknown
    mov rsi, [rsp+SPINE]
    lea rdi, [rsp+SPINE]
    call .Lspine
    test eax, eax
    jz .Lunknown
    mov rsi, rbp
    mov rdi, rsp
    call .Lspine
    test eax, eax
    jz .Lunknown
    cmp dword ptr [rsp+SPINE+ARGC], 1
    je .Lof_iff_self14
    cmp dword ptr [rsp+SPINE+ARGC], 2
    jne .Lunknown
    lea rdi, [rsp+SPINE+NAME]
    lea rsi, [rip+.Leq_self14]
    call .Lsame_name
    jne .Lunknown
    cmp dword ptr [rsp+ARGC], 3
    jne .Lunknown
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Leq]
    call .Lsame_name
    jne .Lunknown
    mov rax, [rsp]
    cmp rax, [rsp+8]
    jne .Lunknown                     # eq_self concludes literal a = a
    jmp .Leq_universe                 # also check u, α and witness argument a
.Lof_iff_self14:
    lea rdi, [rsp+SPINE+NAME]
    lea rsi, [rip+.Liff_self14]
    call .Lsame_name
    jne .Lunknown
    cmp qword ptr [rsp+SPINE+UNIV], 1
    jne .Lunknown
    cmp dword ptr [rsp+ARGC], 2
    jne .Lunknown
    cmp qword ptr [rsp+UNIV], 1
    jne .Lunknown
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Liff]
    call .Lsame_name
    jne .Lunknown
    mov rax, [rsp+SPINE]
    cmp rax, [rsp]
    jne .Lunknown
    cmp rax, [rsp+8]
    jne .Lunknown
    jmp .Lverified

.pushsection .rodata
.Lnot_exists14: .asciz "not_exists"
.Lnot_forall14: .asciz "Classical.not_forall"
.popsection

# Recognize Not p with exactly one argument and no universes.
# rsi is the expression; return the serialized argument or zero.
.Lnot_arg14:
    sub rsp, SPINE
    mov rdi, rsp
    call .Lspine
    test eax, eax
    jz .Lnot_arg_done14
    cmp dword ptr [rsp+ARGC], 1
    jne .Lnot_arg_bad14
    cmp qword ptr [rsp+UNIV], 1
    jne .Lnot_arg_bad14
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Lif_not]
    call .Lsame_name
    jne .Lnot_arg_bad14
    mov rax, [rsp]
    jmp .Lnot_arg_done14
.Lnot_arg_bad14:
    xor eax, eax
.Lnot_arg_done14:
    add rsp, SPINE
    ret

# Both signatures have the form (Not X) ↔ Y. One side contains a forall
# and the other Exists.{u} α (fun x : α => ...). The positive body must
# be f↑ x and the negative body Not (f↑ x), under the very same domain.
# rdi = left proposition, rsi = right proposition, rdx = witness spine.
.Lquant_iff14:
    cmp dword ptr [rdx+ARGC], 2
    jne .Lquant_no_frame14
    push rbp
    push rbx
    push r14
    push r15
    sub rsp, SPINE
    mov rbp, rdi                      # left side, and later positive body
    mov r15, rsi                      # right side, and later forall body
    mov rbx, rdx
    xor r14d, r14d                    # not_exists has Exists on the left
    lea rdi, [rbx+NAME]
    lea rsi, [rip+.Lnot_exists14]
    call .Lsame_name
    je .Lquant_rule14
    lea rdi, [rbx+NAME]
    lea rsi, [rip+.Lnot_forall14]
    call .Lsame_name
    jne .Lquant_bad14
    inc r14d                          # Classical.not_forall has forall there
.Lquant_rule14:
    mov rdi, r12
    mov rsi, [rbx+UNIV]
    mov edx, 24
    call mathlib_olean_object
    test rax, rax
    jz .Lquant_bad14
    cmp dword ptr [rax+4], 0x01020018 # one universe, shared with Exists
    jne .Lquant_bad14
    cmp qword ptr [rax+16], 1
    jne .Lquant_bad14
    mov rsi, rbp
    call .Lnot_arg14
    test rax, rax
    jz .Lquant_bad14
    mov rbp, rax
    test r14d, r14d
    jz .Lquant_roles14
    xchg r15, rbp
.Lquant_roles14:
    mov rsi, r15                     # inspect the forall side
    call .Lexpr
    test rax, rax
    jz .Lquant_bad14
    cmp byte ptr [rax+7], 7
    jne .Lquant_bad14
    mov rcx, [rbx+8]                 # witness α
    cmp [rax+16], rcx
    jne .Lquant_bad14
    mov r15, [rax+24]                # one binder in scope
    mov rsi, rbp
    mov rdi, rsp
    call .Lspine
    test eax, eax
    jz .Lquant_bad14
    cmp dword ptr [rsp+ARGC], 2
    jne .Lquant_bad14
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Lif_exists]
    call .Lsame_name
    jne .Lquant_bad14
    mov rax, [rsp+UNIV]
    cmp rax, [rbx+UNIV]
    jne .Lquant_bad14
    mov rax, [rsp+8]
    cmp rax, [rbx+8]
    jne .Lquant_bad14
    mov rsi, [rsp]
    call .Lexpr
    test rax, rax
    jz .Lquant_bad14
    cmp byte ptr [rax+7], 6
    jne .Lquant_bad14
    mov rcx, [rbx+8]
    cmp [rax+16], rcx                # both binder domains equal witness α
    jne .Lquant_bad14
    mov rbp, [rax+24]                # Exists lambda body
    test r14d, r14d
    jz .Lquant_bodies14
    xchg rbp, r15
.Lquant_bodies14:
    mov rsi, r15
    call .Lnot_arg14
    cmp rax, rbp                     # positive body and argument of Not
    jne .Lquant_bad14
    mov rsi, rbp
    call .Lexpr
    test rax, rax
    jz .Lquant_bad14
    cmp byte ptr [rax+7], 5
    jne .Lquant_bad14
    mov r15, [rax+8]
    mov rsi, [rax+16]
    call .Lexpr
    test rax, rax
    jz .Lquant_bad14
    cmp byte ptr [rax+7], 0
    jne .Lquant_bad14
    cmp qword ptr [rax+8], 1         # the application uses the bound x
    jne .Lquant_bad14
    mov rdi, r15
    mov rsi, [rbx]                   # actual witness predicate f
    mov edx, 1
    xor ecx, ecx
    call .Lshift_equal               # lift free variables of f by one
    jmp .Lquant_done14
.Lquant_bad14:
    xor eax, eax
.Lquant_done14:
    add rsp, SPINE
    pop r15
    pop r14
    pop rbx
    pop rbp
    ret
.Lquant_no_frame14:
    xor eax, eax
    ret
