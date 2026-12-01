# SPDX-License-Identifier: Apache-2.0
# Name-sensitive recognizers from Lean v4.19.0 Lean/Expr.lean.
# Linux x86-64 System V ABI; borrowed Expr/Name, owned Nat arity.
.intel_syntax noprefix
.text

.macro tag object, result
    mov \result, \object
    test \object, 1
    jnz .Lscalar_\@
    movzx \result, byte ptr [\object + 7]
    jmp .Ltag_\@
.Lscalar_\@:
    shr \result, 1
.Ltag_\@:
.endm

.macro named_leaf name, expected
.globl l_Lean_Expr_\name
.type l_Lean_Expr_\name, @function
l_Lean_Expr_\name:
    .cfi_startproc
    tag rdi, rcx
    cmp ecx, \expected
    jne .Lfalse
    mov rdi, [rdi + 8]
    jmp lean_name_eq@PLT
    .cfi_endproc
.size l_Lean_Expr_\name, . - l_Lean_Expr_\name
.endm

named_leaf isConstOf, 4
named_leaf isFVarOf, 1

.globl l_Lean_Expr_isAppOf
.type l_Lean_Expr_isAppOf, @function
l_Lean_Expr_isAppOf:
    .cfi_startproc
.Lspine:
    tag rdi, rcx
    cmp ecx, 5
    jne .Lhead
    mov rdi, [rdi + 8]
    jmp .Lspine
.Lhead:
    cmp ecx, 4
    jne .Lfalse
    mov rdi, [rdi + 8]
    jmp lean_name_eq@PLT
    .cfi_endproc
.size l_Lean_Expr_isAppOf, . - l_Lean_Expr_isAppOf

.Lfalse:
    xor eax, eax
    ret

.globl l_Lean_Expr_isAppOfArity
.type l_Lean_Expr_isAppOfArity, @function
l_Lean_Expr_isAppOfArity:
    xor ecx, ecx
    jmp .Larity
.size l_Lean_Expr_isAppOfArity, . - l_Lean_Expr_isAppOfArity

.globl l_Lean_Expr_isAppOfArity_x27
.type l_Lean_Expr_isAppOfArity_x27, @function
l_Lean_Expr_isAppOfArity_x27:
    mov ecx, 1
    jmp .Larity
.size l_Lean_Expr_isAppOfArity_x27, . - l_Lean_Expr_isAppOfArity_x27

.Larity:
    .cfi_startproc
    push rbx
    .cfi_adjust_cfa_offset 8
    .cfi_offset rbx, -16
    push r12
    .cfi_adjust_cfa_offset 8
    .cfi_offset r12, -24
    push r13
    .cfi_adjust_cfa_offset 8
    .cfi_offset r13, -32
    push r14
    .cfi_adjust_cfa_offset 8
    .cfi_offset r14, -40
    push r15
    .cfi_adjust_cfa_offset 8
    .cfi_offset r15, -48
    mov r12, rdi                      # borrowed current Expr
    mov r13, rsi                      # borrowed target Name
    mov r14, rdx                      # owned remaining Nat
    mov r15d, ecx                     # whether to pass through metadata
.Lnext:
    tag r12, rcx
    test r15d, r15d
    jz .Lcheck_app
    cmp ecx, 10
    jne .Lcheck_app
    mov r12, [r12 + 16]
    jmp .Lnext
.Lcheck_app:
    cmp ecx, 5
    jne .Lcheck_const
    mov r12, [r12 + 8]
    test r14b, 1
    jz .Lbig_count
    cmp r14, 1
    je .Larity_false
    sub r14, 2
    jmp .Lnext

.Lbig_count:
    mov rdi, r14
    mov esi, 1                        # lean_box(0)
    call lean_nat_big_eq@PLT
    test al, al
    jnz .Larity_false
    mov rdi, r14
    mov esi, 3                        # lean_box(1)
    call lean_nat_big_sub@PLT
    mov rbx, rax
    mov rdi, r14
    call .Ldrop
    mov r14, rbx
    jmp .Lnext

.Lcheck_const:
    cmp ecx, 4
    jne .Larity_false
    test r14b, 1
    jz .Lbig_zero
    cmp r14, 1
    jne .Larity_false
    jmp .Lname_matches
.Lbig_zero:
    mov rdi, r14
    mov esi, 1
    call lean_nat_big_eq@PLT
    test al, al
    jz .Larity_false
.Lname_matches:
    mov rdi, [r12 + 8]
    mov rsi, r13
    call lean_name_eq@PLT
    movzx ebx, al
    jmp .Larity_release
.Larity_false:
    xor ebx, ebx
.Larity_release:
    mov rdi, r14
    call .Ldrop
    mov eax, ebx
    pop r15
    .cfi_restore r15
    .cfi_adjust_cfa_offset -8
    pop r14
    .cfi_restore r14
    .cfi_adjust_cfa_offset -8
    pop r13
    .cfi_restore r13
    .cfi_adjust_cfa_offset -8
    pop r12
    .cfi_restore r12
    .cfi_adjust_cfa_offset -8
    pop rbx
    .cfi_restore rbx
    .cfi_adjust_cfa_offset -8
    ret
    .cfi_endproc

.macro boxed name
.globl l_Lean_Expr_\name\()___boxed
.type l_Lean_Expr_\name\()___boxed, @function
l_Lean_Expr_\name\()___boxed:
    .cfi_startproc
    sub rsp, 40
    .cfi_adjust_cfa_offset 40
    mov [rsp], rdi
    mov [rsp + 8], rsi
    call l_Lean_Expr_\name
    movzx eax, al
    lea rax, [rax*2 + 1]
    mov [rsp + 16], rax
    mov rdi, [rsp + 8]                 # Name before Expr, like the compiler
    call .Ldrop
    mov rdi, [rsp]
    call .Ldrop
    mov rax, [rsp + 16]
    add rsp, 40
    .cfi_adjust_cfa_offset -40
    ret
    .cfi_endproc
.size l_Lean_Expr_\name\()___boxed, . - l_Lean_Expr_\name\()___boxed
.endm

boxed isConstOf
boxed isFVarOf
boxed isAppOf
boxed isAppOfArity
boxed isAppOfArity_x27

.Ldrop:
    .cfi_startproc
    test dil, 1
    jnz .Ldrop_done
    mov ecx, [rdi]
    cmp ecx, 1
    jg .Ldec
    test ecx, ecx
    jne lean_dec_ref_cold@PLT
.Ldrop_done:
    ret
.Ldec:
    dec dword ptr [rdi]
    ret
    .cfi_endproc

.section .note.GNU-stack,"",@progbits
