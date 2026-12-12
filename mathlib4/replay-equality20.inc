# SPDX-License-Identifier: Apache-2.0
# Lean 4.19 Init. These rules run only at a known, well-formed equality.
# In particular they cannot use the untyped middle term of an Eq.trans.
.pushsection .rodata
.Leq_false20: .asciz "eq_false"
.Lsucc_ne20:  .asciz "Nat.succ_ne_zero"
.Lone_ne20:   .asciz "Nat.one_ne_zero"
.Lnat20:      .asciz "Nat"
.Lsucc20:     .asciz "Nat.succ"
.Lofnat20:    .asciz "OfNat.ofNat"
.Linst20:     .asciz "instOfNatNat"
.popsection

# @Eq.symm.{1} Prop A B h : B = A. Match the complete outer application
# before checking h at the reversed goal. For other witnesses the original
# recursive equality checker rebuilds its spine from the mapped root r15.
.Ltry_prop_symm20:
    mov rdi, rsp
    call .Lprop_eq14
    test eax, eax
    jz .Loriginal_eq20
    mov rax, [rsp+UNIV]
    cmp rax, [rsp+SPINE+UNIV]
    jne .Lunknown
    mov rax, [rsp+16]
    cmp rax, [rsp+SPINE+24]
    jne .Lunknown
    mov rax, [rsp]
    cmp rax, [rsp+SPINE+16]
    jne .Lunknown
    mov rax, [rsp+8]
    cmp rax, [rsp+SPINE+8]
    jne .Lunknown
    mov rsi, [rsp+SPINE]
    lea rdi, [rsp+SPINE]
    call .Lspine
    test eax, eax
    jz .Loriginal_eq20
    cmp dword ptr [rsp+SPINE+ARGC], 3
    jne .Loriginal_eq20
    mov rax, [rsp]
    mov rdx, [rsp+8]
    mov [rsp], rdx
    mov [rsp+8], rax
    jmp .Ltry_propext                   # monomorphic propext

# Decode a monomorphic constant with a fixed number of arguments.
.macro mono20 slot, label, arity, fail=.Lunknown
    lea rdi, [rsp+\slot]
    call .Lspine
    test eax, eax
    jz \fail
    cmp dword ptr [rsp+\slot+ARGC], \arity
    jne \fail
    cmp qword ptr [rsp+\slot+UNIV], 1
    jne \fail
    lea rdi, [rsp+\slot+NAME]
    lea rsi, [rip+\label]
    call .Lsame_name
    jne \fail
.endm

# @eq_false P h : P = False where P is a Nat equality to zero.
.Ltry_eq_false20:
    lea rdi, [rsp+SPINE+NAME]
    lea rsi, [rip+.Leq_false20]
    call .Lsame_name
    jne .Lequality
    cmp qword ptr [rsp+SPINE+UNIV], 1
    jne .Lunknown
    mov rdi, rsp
    call .Lprop_eq14
    test eax, eax
    jz .Lunknown
    mov rbp, [rsp+UNIV]                  # [Level.succ 0]
    mov rbx, [rsp+8]
    cmp rbx, [rsp+SPINE+8]
    jne .Lunknown
    mov rdi, rsp
    mov esi, 0
    call .Lcheck_truth21
    test eax, eax
    jnz .Lverified
    mov rsi, [rsp]
    mono20 0, .Lfalse, 0
    mov rsi, rbx
    mov rdi, rsp
    call .Lspine
    test eax, eax
    jz .Lunknown
    cmp dword ptr [rsp+ARGC], 3
    jne .Lunknown
    cmp [rsp+UNIV], rbp
    jne .Lunknown
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Leq]
    call .Lsame_name
    jne .Lunknown
    mov rbx, [rsp+SPINE]                # actual negative witness
    mov rsi, [rsp+16]
    mono20 SPINE, .Lnat20, 0
    mov rdi, [rsp+16]
    mov rsi, [rsp]
    mov edx, 1
    call .Lofnat_literal20
    test eax, eax
    jz .Lunknown
    mov rsi, rbx
    lea rdi, [rsp+SPINE]
    call .Lspine
    test eax, eax
    jz .Lunknown
    cmp qword ptr [rsp+SPINE+UNIV], 1
    jne .Lunknown
    lea rdi, [rsp+SPINE+NAME]
    cmp dword ptr [rsp+SPINE+ARGC], 0
    je .Lone_ne_zero20
    cmp dword ptr [rsp+SPINE+ARGC], 1
    jne .Lunknown
    lea rsi, [rip+.Lsucc_ne20]
    call .Lsame_name
    jne .Lunknown
    mov rsi, [rsp+8]
    mono20 0, .Lsucc20, 1
    mov rax, [rsp]
    cmp rax, [rsp+SPINE]
    je .Lverified
    jmp .Lunknown
.Lone_ne_zero20:
    lea rsi, [rip+.Lone_ne20]
    call .Lsame_name
    jne .Lunknown
    mov rdi, [rsp+16]
    mov rsi, [rsp+8]
    mov edx, 3
    call .Lofnat_literal20
    jmp .Lchecked_return

# rdi=Nat, rsi=OfNat.ofNat.{0} Nat n (instOfNatNat n), edx=boxed n.
# Only the pinned canonical dictionary is accepted. Inspect the raw literal
# and its repeated occurrence in the instance, ignoring cached hash fields.
.Lofnat_literal20:
    push rbx
    push rbp
    push r15
    sub rsp, (SPINE+15) & -16
    mov rbx, rdi
    mov ebp, edx
    mov rdi, rsp
    call .Lspine
    test eax, eax
    jz .Lliteral_bad20
    cmp dword ptr [rsp+ARGC], 3
    jne .Lliteral_bad20
    cmp [rsp+16], rbx
    jne .Lliteral_bad20
    lea rdi, [rsp+NAME]
    lea rsi, [rip+.Lofnat20]
    call .Lsame_name
    jne .Lliteral_bad20
    mov rdi, r12
    mov rsi, [rsp+UNIV]
    mov edx, 24
    call mathlib_olean_object
    test rax, rax
    jz .Lliteral_bad20
    cmp dword ptr [rax+4], 0x01020018
    jne .Lliteral_bad20
    cmp qword ptr [rax+8], 1
    jne .Lliteral_bad20
    cmp qword ptr [rax+16], 1
    jne .Lliteral_bad20
    mov r15, [rsp+8]
    mov rsi, r15
    call .Lexpr
    test rax, rax
    jz .Lliteral_bad20
    cmp byte ptr [rax+7], 9
    jne .Lliteral_bad20
    mov rdi, r12
    mov rsi, [rax+8]
    mov edx, 16
    call mathlib_olean_object
    test rax, rax
    jz .Lliteral_bad20
    cmp dword ptr [rax+4], 0x00010010
    jne .Lliteral_bad20
    cmp [rax+8], rbp
    jne .Lliteral_bad20
    mov rsi, [rsp]
    mono20 0, .Linst20, 1, .Lliteral_bad20
    cmp [rsp], r15
    sete al
    movzx eax, al
    jmp .Lliteral_end20
.Lliteral_bad20:
    xor eax, eax
.Lliteral_end20:
    add rsp, (SPINE+15) & -16
    pop r15
    pop rbp
    pop rbx
    ret
.purgem mono20
