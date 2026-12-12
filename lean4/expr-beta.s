# SPDX-License-Identifier: Apache-2.0
# Lean 4.19.0 Expr.betaRev, beta, headBeta. The current expression is owned;
# the arguments to betaRev are borrowed throughout the substitution walk.
.intel_syntax noprefix
.text

.globl l_Lean_Expr_betaRev
.type l_Lean_Expr_betaRev,@function
l_Lean_Expr_betaRev:
    .cfi_startproc
    mov rax, rdi
    cmp qword ptr [rsi+8], 0
    je .Luntouched
    push rbx
    .cfi_adjust_cfa_offset 8
    .cfi_offset rbx,-16
    push r12
    .cfi_adjust_cfa_offset 8
    .cfi_offset r12,-24
    push r13
    .cfi_adjust_cfa_offset 8
    .cfi_offset r13,-32
    push r14
    .cfi_adjust_cfa_offset 8
    .cfi_offset r14,-40
    push r15
    .cfi_adjust_cfa_offset 8
    .cfi_offset r15,-48
    mov rbx, rdi
    mov r12, rsi
    mov r13, [rsi+8]                    # arguments still to apply
    movzx r14d, dl                      # useZeta
    movzx r15d, cl                      # preserveMData
.Linspect:
    movzx eax, byte ptr [rbx+7]
    cmp eax, 6
    je .Llambda
    cmp eax, 8
    je .Llet
    cmp eax, 10
    jne .Linstantiate
    test r15b, r15b
    jnz .Linstantiate
    mov rdi, [rbx+16]                   # discard metadata around the function
    call .Lretain
    mov rdi, rbx
    mov rbx, rax
    call .Ldrop
    jmp .Linspect
.Llet:
    test r14b, r14b
    jz .Linstantiate
    # Keep the value and body alive while releasing the let. This also
    # preserves the reference counts observed by the sharing-aware walker.
    sub rsp, 16
    .cfi_adjust_cfa_offset 16
    mov rdi, [rbx+24]
    call .Lretain
    mov [rsp], rax
    mov rdi, [rbx+32]
    call .Lretain
    mov [rsp+8], rax
    mov rdi, rbx
    call .Ldrop
    mov rdi, [rsp+8]
    mov rsi, [rsp]
    call lean_expr_instantiate1
    mov rbx, rax
    mov rdi, [rsp]
    call .Ldrop
    mov rdi, [rsp+8]
    call .Ldrop
    add rsp, 16
    .cfi_adjust_cfa_offset -16
    jmp .Linspect
.Llambda:
    mov rdi, [rbx+24]
    call .Lretain
    mov rdi, rbx
    mov rbx, rax
    call .Ldrop
    dec r13
    jnz .Linspect
    # The last lambda consumes the final argument. No reduction is performed
    # inside the newly instantiated body.
.Linstantiate:
    mov rdi, rbx
    lea rsi, [r13*2+1]                  # tail of revArgs belongs to the lambdas
    mov rdx, [r12+8]
    lea rdx, [rdx*2+1]
    mov rcx, r12
    call lean_expr_instantiate_range
    mov rdi, rbx
    mov rbx, rax
    call .Ldrop
.Lapply:
    test r13, r13
    jz .Lfinish
    dec r13
    mov rdi, [r12+r13*8+24]
    call .Lretain
    mov rsi, rax
    mov rdi, rbx
    call lean_expr_mk_app@PLT
    mov rbx, rax
    jmp .Lapply
.Lfinish:
    mov rax, rbx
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
.Luntouched:
    ret
    .cfi_endproc
.size l_Lean_Expr_betaRev,.-l_Lean_Expr_betaRev

.globl l_Lean_Expr_betaRev___boxed
.type l_Lean_Expr_betaRev___boxed,@function
l_Lean_Expr_betaRev___boxed:
    shr edx, 1
    shr ecx, 1
    jmp .Lconsume_array
.size l_Lean_Expr_betaRev___boxed,.-l_Lean_Expr_betaRev___boxed

# Reverse the consuming arguments of Expr.beta. Copy once for a shared
# multi-element array. Swapping owned slots requires no element RC changes.
.globl l_Array_reverse___rarg
.type l_Array_reverse___rarg,@function
l_Array_reverse___rarg:
    .cfi_startproc
    mov rax, rdi
    cmp qword ptr [rdi+8], 2
    jb .Lreversed
    cmp dword ptr [rdi], 1
    je .Lexclusive
    sub rsp, 8
    .cfi_adjust_cfa_offset 8
    xor esi, esi
    call lean_copy_expand_array@PLT
    add rsp, 8
    .cfi_adjust_cfa_offset -8
.Lexclusive:
    mov rcx, [rax+8]
    lea rdi, [rax+24]
    lea rsi, [rax+rcx*8+16]
.Lswap:
    mov rdx, [rdi]
    mov rcx, [rsi]
    mov [rdi], rcx
    mov [rsi], rdx
    add rdi, 8
    sub rsi, 8
    cmp rdi, rsi
    jb .Lswap
.Lreversed:
    ret
    .cfi_endproc
.size l_Array_reverse___rarg,.-l_Array_reverse___rarg

.globl l_Lean_Expr_beta
.type l_Lean_Expr_beta,@function
l_Lean_Expr_beta:
    .cfi_startproc
    push rdi
    .cfi_adjust_cfa_offset 8
    mov rdi, rsi
    call l_Array_reverse___rarg
    mov rsi, rax
    pop rdi
    .cfi_adjust_cfa_offset -8
    jmp .Ldefault_flags
    .cfi_endproc
.size l_Lean_Expr_beta,.-l_Lean_Expr_beta

.globl l_Lean_Expr_headBeta
.type l_Lean_Expr_headBeta,@function
l_Lean_Expr_headBeta:
    .cfi_startproc
    push rbx
    .cfi_adjust_cfa_offset 8
    .cfi_offset rbx,-16
    mov rbx, rdi
    sub rsp, 16
    .cfi_adjust_cfa_offset 16
    call l_Lean_Expr_getAppFn
    mov [rsp], rax
    mov rsi, rax
    xor edi, edi
    call l_Lean_Expr_isHeadBetaTargetFn
    test al, al
    jz .Lno_target
    mov rdi, rbx
    call l_Lean_Expr_getAppRevArgs
    mov rsi, rax
    mov rdi, [rsp]
    .cfi_remember_state
    add rsp, 16
    .cfi_adjust_cfa_offset -16
    pop rbx
    .cfi_restore rbx
    .cfi_adjust_cfa_offset -8
    jmp .Ldefault_flags
.Lno_target:
    .cfi_restore_state
    mov rdi, [rsp]
    call .Ldrop
    mov rax, rbx
    add rsp, 16
    .cfi_adjust_cfa_offset -16
    pop rbx
    .cfi_restore rbx
    .cfi_adjust_cfa_offset -8
    ret
    .cfi_endproc
.size l_Lean_Expr_headBeta,.-l_Lean_Expr_headBeta

.Ldefault_flags:
    xor edx, edx
    xor ecx, ecx
.Lconsume_array:
    .cfi_startproc
    push rsi
    .cfi_adjust_cfa_offset 8
    call l_Lean_Expr_betaRev
    mov rdi, [rsp]
    mov [rsp], rax
    call .Ldrop
    pop rax
    .cfi_adjust_cfa_offset -8
    ret
    .cfi_endproc

.Lretain:
    .cfi_startproc
    mov rax, rdi
    cmp dword ptr [rdi], 0
    je .Lretained
    jl .Latomic
    inc dword ptr [rdi]
.Lretained:
    ret
.Latomic:
    push rdi
    .cfi_adjust_cfa_offset 8
    call lean_inc_ref_cold@PLT
    pop rax
    .cfi_adjust_cfa_offset -8
    ret
    .cfi_endproc
.Ldrop:
    cmp dword ptr [rdi], 1
    jg .Lshared
    cmp dword ptr [rdi], 0
    jne lean_dec_ref_cold@PLT
    ret
.Lshared:
    dec dword ptr [rdi]
    ret
.section .note.GNU-stack,"",@progbits
