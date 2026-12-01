# SPDX-License-Identifier: Apache-2.0
# Binder/metadata traversals from Lean/Expr.lean, v4.19.0.
# Linux x86-64 System V ABI and the official mimalloc runtime.
.intel_syntax noprefix
.text

.macro traverse name, constructor, body_offset
.globl l_Lean_Expr_\name
.type l_Lean_Expr_\name, @function
l_Lean_Expr_\name:
    .cfi_startproc
.Lwalk_\@:
    cmp byte ptr [rdi + 7], \constructor
    jne .Lown
    mov rdi, [rdi + \body_offset]
    jmp .Lwalk_\@
    .cfi_endproc
.size l_Lean_Expr_\name, . - l_Lean_Expr_\name
.endm

traverse consumeMData, 10, 16
traverse getForallBody, 7, 24

.globl l_Lean_Expr_getNumHeadForalls
.type l_Lean_Expr_getNumHeadForalls, @function
l_Lean_Expr_getNumHeadForalls:
    .cfi_startproc
    mov eax, 1                         # lean_box(0)
.Lcount:
    movzx ecx, byte ptr [rdi + 7]
    cmp ecx, 10
    je .Lcount_metadata
    cmp ecx, 7
    jne .Lcount_done
    add rax, 2
    mov rdi, [rdi + 24]
    jmp .Lcount
.Lcount_metadata:
    mov rdi, [rdi + 16]
    jmp .Lcount
.Lcount_done:
    ret
    .cfi_endproc
.size l_Lean_Expr_getNumHeadForalls, . - l_Lean_Expr_getNumHeadForalls

.globl l_Lean_Expr_getForallBodyMaxDepth
.type l_Lean_Expr_getForallBodyMaxDepth, @function
l_Lean_Expr_getForallBodyMaxDepth:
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
    mov r12, rdi                       # owned Nat
    mov r13, rsi                       # borrowed Expr
.Lbounded:
    test r12b, 1
    jz .Lcheck_big_zero
    cmp r12, 1
    je .Lbounded_done
    jmp .Lcheck_forall
.Lcheck_big_zero:
    mov rdi, r12
    mov esi, 1
    call lean_nat_big_eq@PLT
    test al, al
    jnz .Lbounded_done
.Lcheck_forall:
    cmp byte ptr [r13 + 7], 7
    jne .Lbounded_done
    mov r13, [r13 + 24]
    test r12b, 1
    jz .Lsubtract_big
    sub r12, 2
    jmp .Lbounded
.Lsubtract_big:
    mov rdi, r12
    mov esi, 3
    call lean_nat_big_sub@PLT
    mov rbx, rax
    mov rdi, r12
    call .Ldrop
    mov r12, rbx
    jmp .Lbounded
.Lbounded_done:
    mov rdi, r12
    call .Ldrop
    mov rdi, r13
    call .Lown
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
.size l_Lean_Expr_getForallBodyMaxDepth, . - l_Lean_Expr_getForallBodyMaxDepth

.globl l_Lean_Expr_getForallBinderNames
.type l_Lean_Expr_getForallBinderNames, @function
l_Lean_Expr_getForallBinderNames:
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
    mov r12, rdi                       # borrowed current expression
    mov r13d, 1                        # owned list head, initially nil
    xor r14d, r14d                     # borrowed tail cell
.Lnames:
    cmp byte ptr [r12 + 7], 7
    jne .Lnames_done
    mov rdi, [r12 + 8]
    call .Lown
    mov r15, rax
    call lean_inc_heartbeat@PLT
    mov edi, 24
    call mi_malloc_small@PLT
    test rax, rax
    jz .Loom
    movabs rcx, 0x0102001800000001      # rc=1, size=24, two fields, cons tag=1
    mov [rax], rcx
    mov [rax + 8], r15
    mov qword ptr [rax + 16], 1
    test r14, r14
    jz .Lfirst_name
    mov [r14 + 16], rax                # move the new cell into the old tail
    jmp .Lname_linked
.Lfirst_name:
    mov r13, rax
.Lname_linked:
    mov r14, rax
    mov r12, [r12 + 24]
    jmp .Lnames
.Lnames_done:
    mov rax, r13
    .cfi_remember_state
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
.Loom:
    .cfi_restore_state
    call lean_internal_panic_out_of_memory@PLT
    ud2
    .cfi_endproc
.size l_Lean_Expr_getForallBinderNames, . - l_Lean_Expr_getForallBinderNames

.macro boxed name, expr
.globl l_Lean_Expr_\name\()___boxed
.type l_Lean_Expr_\name\()___boxed, @function
l_Lean_Expr_\name\()___boxed:
    .cfi_startproc
    sub rsp, 24
    .cfi_adjust_cfa_offset 24
    mov [rsp], \expr
    call l_Lean_Expr_\name
    mov [rsp + 8], rax
    mov rdi, [rsp]
    call .Ldrop
    mov rax, [rsp + 8]
    add rsp, 24
    .cfi_adjust_cfa_offset -24
    ret
    .cfi_endproc
.size l_Lean_Expr_\name\()___boxed, . - l_Lean_Expr_\name\()___boxed
.endm

boxed consumeMData, rdi
boxed getForallBody, rdi
boxed getForallBodyMaxDepth, rsi
boxed getForallBinderNames, rdi
boxed getNumHeadForalls, rdi

# Acquire an owned reference without changing persistent or scalar values.
.Lown:
    .cfi_startproc
    mov rax, rdi
    test dil, 1
    jnz .Lown_done
    cmp dword ptr [rdi], 0
    je .Lown_done
    jl .Lown_atomic
    inc dword ptr [rdi]
.Lown_done:
    ret
.Lown_atomic:
    push rdi
    .cfi_adjust_cfa_offset 8
    call lean_inc_ref_cold@PLT
    pop rax
    .cfi_adjust_cfa_offset -8
    ret
    .cfi_endproc

.Ldrop:
    .cfi_startproc
    test dil, 1
    jnz .Ldrop_done
    mov ecx, [rdi]
    cmp ecx, 1
    jg .Ldrop_shared
    test ecx, ecx
    jne lean_dec_ref_cold@PLT
.Ldrop_done:
    ret
.Ldrop_shared:
    dec dword ptr [rdi]
    ret
    .cfi_endproc

.section .note.GNU-stack,"",@progbits
