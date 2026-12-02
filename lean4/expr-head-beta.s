# SPDX-License-Identifier: Apache-2.0
# Lean.Expr.isHeadBetaTargetFn and isHeadBetaTarget, v4.19.0 Linux x86-64.
.intel_syntax noprefix
.text

# edi = unboxed useZeta; rsi = borrowed Expr. Metadata has body field 1,
# letE has body field 3, and lambda is a target regardless of its body.
.globl l_Lean_Expr_isHeadBetaTargetFn
.type l_Lean_Expr_isHeadBetaTargetFn,@function
l_Lean_Expr_isHeadBetaTargetFn:
.Lfunction:
    movzx eax, byte ptr [rsi+7]
    cmp eax, 10
    je .Lmetadata
    cmp eax, 8
    jne .Lclassify
    test dil, dil
    jz .Lfalse
    mov rsi, [rsi+32]
    jmp .Lfunction
.Lmetadata:
    mov rsi, [rsi+16]
    jmp .Lfunction
.Lclassify:
    cmp eax, 6
    sete al
    movzx eax, al
    ret
.Lfalse:
    xor eax, eax
    ret
.size l_Lean_Expr_isHeadBetaTargetFn,.-l_Lean_Expr_isHeadBetaTargetFn

# rdi = borrowed Expr; sil = unboxed useZeta. Only an application is a
# target. Inspect its left spine, without considering its arguments.
.globl l_Lean_Expr_isHeadBetaTarget
.type l_Lean_Expr_isHeadBetaTarget,@function
l_Lean_Expr_isHeadBetaTarget:
    cmp byte ptr [rdi+7], 5
    jne .Lfalse
    movzx ecx, sil
.Lspine:
    mov rdi, [rdi+8]
    cmp byte ptr [rdi+7], 5
    je .Lspine
    mov rsi, rdi
    mov edi, ecx
    jmp .Lfunction
.size l_Lean_Expr_isHeadBetaTarget,.-l_Lean_Expr_isHeadBetaTarget

# Both boxed wrappers take ownership of their arguments. A well-typed Bool
# is immediate; an Expr is a heap object. Preserve the answer across release.
.macro boxed name, flag_first
.globl l_Lean_Expr_\name\()___boxed
.type l_Lean_Expr_\name\()___boxed,@function
l_Lean_Expr_\name\()___boxed:
    .cfi_startproc
    push rbx
    .cfi_adjust_cfa_offset 8
    .cfi_offset rbx,-16
.if \flag_first
    mov rbx, rsi
    shr edi, 1
.else
    mov rbx, rdi
    shr esi, 1
.endif
    call l_Lean_Expr_\name
    mov rdi, rbx
    lea ebx, [rax+rax+1]
    mov edx, [rdi]
    cmp edx, 1
    jg 1f
    test edx, edx
    jz 2f
    call lean_dec_ref_cold@PLT
    jmp 2f
1:  dec dword ptr [rdi]
2:  mov eax, ebx
    pop rbx
    .cfi_adjust_cfa_offset -8
    .cfi_restore rbx
    ret
    .cfi_endproc
.size l_Lean_Expr_\name\()___boxed,.-l_Lean_Expr_\name\()___boxed
.endm
boxed isHeadBetaTargetFn, 1
boxed isHeadBetaTarget, 0

.section .note.GNU-stack,"",@progbits
