# SPDX-License-Identifier: Apache-2.0
# Free-variable replacement in Lean 4.19.0. Abstraction preserves the exact
# array order and every pre-existing loose variable, then instantiation lifts
# the replacement expressions as it enters nested binders.
.intel_syntax noprefix
.text

.globl l_Lean_Expr_replaceFVarId
.type l_Lean_Expr_replaceFVarId,@function
# (borrowed expression, owned FVarId, borrowed replacement)
l_Lean_Expr_replaceFVarId:
    .cfi_startproc
    sub rsp, 24
    .cfi_adjust_cfa_offset 24
    mov [rsp], rdi
    mov [rsp+8], rdx
    mov rdi, rsi
    call lean_expr_mk_fvar@PLT
    mov rsi, rax
    mov rdi, [rsp]
    mov rdx, [rsp+8]
    add rsp, 24
    .cfi_adjust_cfa_offset -24
    jmp l_Lean_Expr_replaceFVar
    .cfi_endproc
.size l_Lean_Expr_replaceFVarId,.-l_Lean_Expr_replaceFVarId

.macro replace entry, single
.globl l_Lean_Expr_\entry
.type l_Lean_Expr_\entry,@function
l_Lean_Expr_\entry:
    .cfi_startproc
    sub rsp, 24
    .cfi_adjust_cfa_offset 24
    mov [rsp+16], rdx
.if \single
    # The generated single-key entry owns argument 2. Reproduce the compiler's
    # singleton List.cons and Array conversion, including the allocation cost.
    mov [rsp], rdi
    mov [rsp+8], rsi
    call lean_inc_heartbeat@PLT
    mov edi, 24
    call lean_alloc_object@PLT
    movabs rcx, 0x0102001800000001    # List.cons, 2 pointers, 24 bytes, RC 1
    mov [rax], rcx
    mov rcx, [rsp+8]
    mov [rax+8], rcx
    mov qword ptr [rax+16], 1         # List.nil
    mov rdi, rax
    call lean_array_mk@PLT
    mov [rsp+8], rax
    mov rsi, rax
    mov rdi, [rsp]
.endif
    call lean_expr_abstract
    mov [rsp], rax
.if \single
    mov rdi, [rsp+8]
    call .Ldrop
.endif
    mov rdi, [rsp]
    mov rsi, [rsp+16]
.if \single
    call lean_expr_instantiate1
.else
    call lean_expr_instantiate_rev
.endif
    mov rdi, [rsp]
    mov [rsp], rax
    call .Ldrop
    mov rax, [rsp]
    add rsp, 24
    .cfi_adjust_cfa_offset -24
    ret
    .cfi_endproc
.size l_Lean_Expr_\entry,.-l_Lean_Expr_\entry
.endm
replace replaceFVar, 1
replace replaceFVars, 0

.macro boxed entry, borrow_keys=0
.globl l_Lean_Expr_\entry\()___boxed
.type l_Lean_Expr_\entry\()___boxed,@function
l_Lean_Expr_\entry\()___boxed:
    .cfi_startproc
    sub rsp, 24
    .cfi_adjust_cfa_offset 24
    mov [rsp], rdi
.if \borrow_keys
    mov [rsp+8], rsi
.endif
    mov [rsp+16], rdx
    call l_Lean_Expr_\entry
    mov rdi, [rsp+16]
    mov [rsp+16], rax
    call .Ldrop
.if \borrow_keys
    mov rdi, [rsp+8]
    call .Ldrop
.endif
    mov rdi, [rsp]
    call .Ldrop
    mov rax, [rsp+16]
    add rsp, 24
    .cfi_adjust_cfa_offset -24
    ret
    .cfi_endproc
.size l_Lean_Expr_\entry\()___boxed,.-l_Lean_Expr_\entry\()___boxed
.endm
boxed replaceFVar
boxed replaceFVarId
boxed replaceFVars, 1

.Ldrop:
    mov eax, [rdi]
    cmp eax, 1
    jg .Lshared
    test eax, eax
    jne lean_dec_ref_cold@PLT
    ret
.Lshared:
    dec dword ptr [rdi]
    ret
.section .note.GNU-stack,"",@progbits
