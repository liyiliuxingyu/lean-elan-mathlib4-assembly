# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2018 Microsoft Corporation. Original author: Leonardo de Moura.
# Shape predicates from Lean/Expr.lean at Lean v4.19.0.
# Linux x86-64, System V ABI. The unboxed functions borrow their Expr.
.intel_syntax noprefix
.text

# Decode lean_obj_tag without consuming the argument.
.macro read_tag object, result
    mov \result, \object
    test \object, 1
    jnz .Lscalar_tag_\@
    movzx \result, byte ptr [\object + 7]
    jmp .Ltag_ready_\@
.Lscalar_tag_\@:
    shr \result, 1
.Ltag_ready_\@:
.endm

.macro tag_predicate name, tag
.globl l_Lean_Expr_\name
.type l_Lean_Expr_\name, @function
l_Lean_Expr_\name:
    .cfi_startproc
    read_tag rdi, rcx
    xor eax, eax
    cmp ecx, \tag
    sete al
    ret
    .cfi_endproc
.size l_Lean_Expr_\name, . - l_Lean_Expr_\name
.endm

tag_predicate isSort,   3
tag_predicate isBVar,   0
tag_predicate isMVar,   2
tag_predicate isFVar,   1
tag_predicate isApp,    5
tag_predicate isProj,  11
tag_predicate isConst,  4
tag_predicate isForall, 7
tag_predicate isLambda, 6
tag_predicate isLet,    8
tag_predicate isMData, 10
tag_predicate isLit,    9

.globl l_Lean_Expr_isBinding
.type l_Lean_Expr_isBinding, @function
l_Lean_Expr_isBinding:
    .cfi_startproc
    read_tag rdi, rcx
    and ecx, -2                         # lam and forallE have tags 6 and 7
    xor eax, eax
    cmp ecx, 6
    sete al
    ret
    .cfi_endproc
.size l_Lean_Expr_isBinding, . - l_Lean_Expr_isBinding

.macro nested_predicate name, parent_tag, child_tag, invert
.globl l_Lean_Expr_\name
.type l_Lean_Expr_\name, @function
l_Lean_Expr_\name:
    .cfi_startproc
    read_tag rdi, rcx
    xor eax, eax
    cmp ecx, \parent_tag
    jne .Lnested_done_\@
    mov rdx, [rdi + 8]
    read_tag rdx, rcx
    cmp ecx, \child_tag
.if \invert
    setne al
.else
    sete al
.endif
.Lnested_done_\@:
    ret
    .cfi_endproc
.size l_Lean_Expr_\name, . - l_Lean_Expr_\name
.endm

nested_predicate isType,      3, 1, 0
nested_predicate isProp,      3, 0, 0
nested_predicate isRawNatLit, 9, 0, 0
nested_predicate isStringLit, 9, 0, 1

.globl l_Lean_Expr_isType0
.type l_Lean_Expr_isType0, @function
l_Lean_Expr_isType0:
    .cfi_startproc
    read_tag rdi, rcx
    xor eax, eax
    cmp ecx, 3
    jne .Ltype0_done
    mov rdx, [rdi + 8]
    read_tag rdx, rcx
    cmp ecx, 1
    jne .Ltype0_done
    mov rdx, [rdx + 8]
    read_tag rdx, rcx
    test ecx, ecx
    sete al
.Ltype0_done:
    ret
    .cfi_endproc
.size l_Lean_Expr_isType0, . - l_Lean_Expr_isType0

# Closure entry points consume their Expr and return lean_box(Bool).
# Read the predicate before releasing a last owner or an atomic reference.
.macro boxed_predicate name
.globl l_Lean_Expr_\name\()___boxed
.type l_Lean_Expr_\name\()___boxed, @function
l_Lean_Expr_\name\()___boxed:
    .cfi_startproc
    sub rsp, 24
    .cfi_adjust_cfa_offset 24
    mov [rsp], rdi
    call l_Lean_Expr_\name
    movzx eax, al
    lea rax, [rax*2 + 1]
    mov [rsp + 8], rax
    mov rdi, [rsp]
    test dil, 1
    jnz .Lboxed_done_\@
    mov ecx, [rdi]
    cmp ecx, 1
    jg .Lboxed_shared_\@
    test ecx, ecx
    je .Lboxed_done_\@
    call lean_dec_ref_cold@PLT
    jmp .Lboxed_done_\@
.Lboxed_shared_\@:
    dec dword ptr [rdi]
.Lboxed_done_\@:
    mov rax, [rsp + 8]
    add rsp, 24
    .cfi_adjust_cfa_offset -24
    ret
    .cfi_endproc
.size l_Lean_Expr_\name\()___boxed, . - l_Lean_Expr_\name\()___boxed
.endm

boxed_predicate isSort
boxed_predicate isType
boxed_predicate isType0
boxed_predicate isProp
boxed_predicate isBVar
boxed_predicate isMVar
boxed_predicate isFVar
boxed_predicate isApp
boxed_predicate isProj
boxed_predicate isConst
boxed_predicate isForall
boxed_predicate isLambda
boxed_predicate isBinding
boxed_predicate isLet
boxed_predicate isMData
boxed_predicate isLit
boxed_predicate isRawNatLit
boxed_predicate isStringLit

.section .note.GNU-stack,"",@progbits
