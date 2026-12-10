# SPDX-License-Identifier: Apache-2.0
# Based on Lean v4.19.0 src/kernel/level.cpp and src/Lean/Level.lean.
# Level.zero is the immediate 1; all five other constructors are heap objects.
.intel_syntax noprefix
.text

# Give the consuming, heartbeat-accounted metadata projections an owned copy.
.macro project fn, level
    mov rdi, \level
    call .Lretain
    call lean_level_\fn@PLT
.endm

.globl lean_level_eq
.type lean_level_eq,@function
lean_level_eq:
    .cfi_startproc
    push rbx
    .cfi_adjust_cfa_offset 8
    .cfi_offset rbx,-16
    push rbp
    .cfi_adjust_cfa_offset 8
    .cfi_offset rbp,-24
    push r12
    .cfi_adjust_cfa_offset 8
    .cfi_offset r12,-32
    mov rbx, rdi
    mov rbp, rsi
.Lcompare:
    test bl, 1
    jnz .Lzero
    test bpl, 1
    jnz .Lunequal
    movzx eax, byte ptr [rbx + 7]
    cmp al, [rbp + 7]
    jne .Lunequal
    # Upstream compares hashes before pointer identity. Keep the heartbeat effect.
    project hash, rbx
    mov r12d, eax
    project hash, rbp
    cmp eax, r12d
    jne .Lunequal
    cmp rbx, rbp
    je .Lequal
    cmp byte ptr [rbx + 7], 4          # param, mvar
    jae .Lnames
    project depth, rbx
    mov r12d, eax
    project depth, rbp
    cmp eax, r12d
    jne .Lunequal
    cmp byte ptr [rbx + 7], 1
    je .Lsucc
    mov rdi, [rbx + 8]                 # max/imax: left subtrees first
    mov rsi, [rbp + 8]
    call lean_level_eq
    test al, al
    jz .Ldone
    mov rbx, [rbx + 16]
    mov rbp, [rbp + 16]
    jmp .Lcompare
.Lsucc:
    mov rbx, [rbx + 8]
    mov rbp, [rbp + 8]
    jmp .Lcompare
.Lnames:
    mov rdi, [rbx + 8]
    mov rsi, [rbp + 8]
    call lean_name_eq@PLT
    jmp .Ldone
.Lzero:
    cmp rbx, rbp
    sete al
    movzx eax, al
    jmp .Ldone
.Lequal:
    mov eax, 1
    jmp .Ldone
.Lunequal:
    xor eax, eax
.Ldone:
    pop r12
    .cfi_restore r12
    .cfi_adjust_cfa_offset -8
    pop rbp
    .cfi_restore rbp
    .cfi_adjust_cfa_offset -8
    pop rbx
    .cfi_restore rbx
    .cfi_adjust_cfa_offset -8
    ret
    .cfi_endproc
.size lean_level_eq,.-lean_level_eq

.macro tag
    xor eax, eax
    test dil, 1
    jnz .Ltag_ready_\@
    movzx eax, byte ptr [rdi + 7]
.Ltag_ready_\@:
.endm

.macro predicate name, expected, pair=0
.globl l_Lean_Level_\name
.type l_Lean_Level_\name,@function
l_Lean_Level_\name:
    .cfi_startproc
    tag
.if \pair
    and eax, -2                       # max and imax have adjacent tags 2,3
.endif
    cmp eax, \expected
    sete al
    ret
    .cfi_endproc
.size l_Lean_Level_\name,.-l_Lean_Level_\name
.endm
predicate isZero, 0
predicate isSucc, 1
predicate isMax, 2
predicate isIMax, 3
predicate isMaxIMax, 2, 1
predicate isParam, 4
predicate isMVar, 5

.globl l_Lean_Level_ctorToNat
.type l_Lean_Level_ctorToNat,@function
l_Lean_Level_ctorToNat:
    .cfi_startproc
    tag
    lea rcx, [rip + .Lctor_rank]
    movzx eax, byte ptr [rcx + rax]
    ret
    .cfi_endproc
.size l_Lean_Level_ctorToNat,.-l_Lean_Level_ctorToNat

.globl l_Lean_Level_isExplicit
.type l_Lean_Level_isExplicit,@function
l_Lean_Level_isExplicit:
    .cfi_startproc
    push rbx
    .cfi_adjust_cfa_offset 8
    .cfi_offset rbx,-16
    mov rbx, rdi
.Lexplicit:
    mov eax, 1
    test bl, 1
    jnz .Lexplicit_done
    cmp byte ptr [rbx + 7], 1
    jne .Lnot_explicit
    mov rbx, [rbx + 8]
    project has_mvar, rbx
    test al, al
    jnz .Lnot_explicit
    project has_param, rbx
    test al, al
    jz .Lexplicit
.Lnot_explicit:
    xor eax, eax
.Lexplicit_done:
    pop rbx
    .cfi_adjust_cfa_offset -8
    .cfi_restore rbx
    ret
    .cfi_endproc
.size l_Lean_Level_isExplicit,.-l_Lean_Level_isExplicit

# Boxed calls consume their inputs, including two references for equal pointers.
.macro wrapper name, target, binary=0, nat=0
.globl l_Lean_Level_\name\()___boxed
.type l_Lean_Level_\name\()___boxed,@function
l_Lean_Level_\name\()___boxed:
    .cfi_startproc
    sub rsp, 24
    .cfi_adjust_cfa_offset 24
    mov [rsp], rdi
.if \binary
    mov [rsp + 8], rsi
.endif
    call \target
.if !\nat
    movzx eax, al
    lea rax, [rax*2 + 1]               # boxed Bool
.endif
    mov [rsp + 16], rax
.if \binary
    mov rdi, [rsp + 8]
    call .Ldrop
.endif
    mov rdi, [rsp]
    call .Ldrop
    mov rax, [rsp + 16]
    add rsp, 24
    .cfi_adjust_cfa_offset -24
    ret
    .cfi_endproc
.size l_Lean_Level_\name\()___boxed,.-l_Lean_Level_\name\()___boxed
.endm
wrapper beq, lean_level_eq, 1
.irp name,isZero,isSucc,isMax,isIMax,isMaxIMax,isParam,isMVar,isExplicit
wrapper \name, l_Lean_Level_\name
.endr
wrapper ctorToNat, l_Lean_Level_ctorToNat, 0, 1

.Lretain:
    .cfi_startproc
    test dil, 1
    jnz .Lretained
    cmp dword ptr [rdi], 0
    je .Lretained
    jl .Latomic_retain
    inc dword ptr [rdi]
.Lretained:
    ret
.Latomic_retain:
    push rdi
    .cfi_adjust_cfa_offset 8
    call lean_inc_ref_cold@PLT
    pop rdi
    .cfi_adjust_cfa_offset -8
    ret
    .cfi_endproc

.Ldrop:
    .cfi_startproc
    test dil, 1
    jnz .Ldropped
    mov ecx, [rdi]
    cmp ecx, 1
    jg .Lshared
    test ecx, ecx
    jne lean_dec_ref_cold@PLT
.Ldropped:
    ret
.Lshared:
    dec dword ptr [rdi]
    ret
    .cfi_endproc

.section .rodata
.Lctor_rank: .byte 1, 7, 9, 11, 3, 5   # tagged Nat for zero,succ,max,imax,param,mvar
.section .note.GNU-stack,"",@progbits
