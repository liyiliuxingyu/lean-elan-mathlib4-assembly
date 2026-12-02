# SPDX-License-Identifier: Apache-2.0
# Structural Level traversals, Lean v4.19.0 Linux x86-64 SysV ABI.
.intel_syntax noprefix
.text

.globl l_Lean_Level_isNeverZero
.type l_Lean_Level_isNeverZero,@function
l_Lean_Level_isNeverZero:
    .cfi_startproc
.Lnever:
    test dil, 1
    jnz .Lfalse
    movzx ecx, byte ptr [rdi + 7]
    cmp ecx, 1
    je .Ltrue
    cmp ecx, 3
    je .Lnever_right
    cmp ecx, 2
    jne .Lfalse
    push qword ptr [rdi + 16]
    .cfi_adjust_cfa_offset 8
    mov rdi, [rdi + 8]
    call l_Lean_Level_isNeverZero
    pop rdi
    .cfi_adjust_cfa_offset -8
    test al, al
    jnz .Ltrue
    jmp .Lnever
.Lnever_right:
    mov rdi, [rdi + 16]
    jmp .Lnever
    .cfi_endproc
.size l_Lean_Level_isNeverZero,.-l_Lean_Level_isNeverZero
.Ltrue:
    mov eax, 1
    ret
.Lfalse:
    xor eax, eax
    ret

.globl l_Lean_Level_occurs
.type l_Lean_Level_occurs,@function
l_Lean_Level_occurs:
    .cfi_startproc
    push r12
    .cfi_adjust_cfa_offset 8
    .cfi_offset r12,-16
    push r13
    .cfi_adjust_cfa_offset 8
    .cfi_offset r13,-24
    sub rsp, 8
    .cfi_adjust_cfa_offset 8
    mov r12, rdi                       # borrowed needle
    mov r13, rsi                       # borrowed haystack
.Loccurs:
    mov rdi, r12
    mov rsi, r13
    call lean_level_eq@PLT
    test al, al
    jnz .Loccurs_true
    test r13b, 1
    jnz .Loccurs_done
    movzx ecx, byte ptr [r13 + 7]
    cmp ecx, 1
    je .Loccurs_succ
    and ecx, -2                        # max (2) or imax (3)
    cmp ecx, 2
    jne .Loccurs_done
    mov rdi, r12
    mov rsi, [r13 + 8]
    call l_Lean_Level_occurs
    test al, al
    jnz .Loccurs_true
    mov r13, [r13 + 16]
    jmp .Loccurs
.Loccurs_succ:
    mov r13, [r13 + 8]
    jmp .Loccurs
.Loccurs_true:
    mov eax, 1
.Loccurs_done:
    add rsp, 8
    .cfi_adjust_cfa_offset -8
    pop r13
    .cfi_restore r13
    .cfi_adjust_cfa_offset -8
    pop r12
    .cfi_restore r12
    .cfi_adjust_cfa_offset -8
    ret
    .cfi_endproc
.size l_Lean_Level_occurs,.-l_Lean_Level_occurs

.globl l_Lean_Level_getLevelOffset
.type l_Lean_Level_getLevelOffset,@function
l_Lean_Level_getLevelOffset:
    .cfi_startproc
.Lstrip:
    test dil, 1
    jnz .Lown
    cmp byte ptr [rdi + 7], 1
    jne .Lown
    mov rdi, [rdi + 8]
    jmp .Lstrip
    .cfi_endproc
.size l_Lean_Level_getLevelOffset,.-l_Lean_Level_getLevelOffset

.globl l_Lean_Level_getOffset
.type l_Lean_Level_getOffset,@function
l_Lean_Level_getOffset:
    mov esi, 1
    jmp l_Lean_Level_getOffsetAux
.size l_Lean_Level_getOffset,.-l_Lean_Level_getOffset

.globl l_Lean_Level_getOffsetAux
.type l_Lean_Level_getOffsetAux,@function
l_Lean_Level_getOffsetAux:
    .cfi_startproc
    push rbx
    .cfi_adjust_cfa_offset 8
    .cfi_offset rbx,-16
    push r12
    .cfi_adjust_cfa_offset 8
    .cfi_offset r12,-24
    push r13
    .cfi_adjust_cfa_offset 8
    .cfi_offset r13,-32
    mov r12, rdi                       # borrowed Level
    mov r13, rsi                       # owned Nat accumulator
.Loffset:
    test r12b, 1
    jnz .Loffset_done
    cmp byte ptr [r12 + 7], 1
    jne .Loffset_done
    mov r12, [r12 + 8]
    test r13b, 1
    jz .Loffset_big
    cmp r13, -1                        # largest immediate Nat
    je .Loffset_overflow
    add r13, 2
    jmp .Loffset
.Loffset_overflow:
    movabs rdi, 0x8000000000000000
    call lean_big_usize_to_nat@PLT
    mov r13, rax
    jmp .Loffset
.Loffset_big:
    mov rdi, r13
    mov esi, 3
    call lean_nat_big_add@PLT
    mov rbx, rax
    mov rdi, r13
    call .Ldrop
    mov r13, rbx
    jmp .Loffset
.Loffset_done:
    mov rax, r13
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
.size l_Lean_Level_getOffsetAux,.-l_Lean_Level_getOffsetAux

.globl l_Lean_Level_toNat
.type l_Lean_Level_toNat,@function
l_Lean_Level_toNat:
    .cfi_startproc
    push r12
    .cfi_adjust_cfa_offset 8
    .cfi_offset r12,-16
    mov r12d, 1                        # encoded successor count
.Lnat:
    test dil, 1
    jnz .Lnat_base
    movzx ecx, byte ptr [rdi + 7]
    cmp ecx, 1
    jne .Lnat_zero
    add r12, 2
    mov rdi, [rdi + 8]
    jmp .Lnat
.Lnat_base:
    mov rcx, rdi
    shr rcx, 1
.Lnat_zero:
    test ecx, ecx
    jnz .Lnone
    call lean_inc_heartbeat@PLT
    mov edi, 16
    call mi_malloc_small@PLT
    test rax, rax
    jz .Loom
    movabs rcx, 0x0101001000000001      # Option.some Nat
    mov [rax], rcx
    mov [rax + 8], r12
    jmp .Lnat_done
.Lnone:
    mov eax, 1
.Lnat_done:
    .cfi_remember_state
    pop r12
    .cfi_restore r12
    .cfi_adjust_cfa_offset -8
    ret
.Loom:
    .cfi_restore_state
    call lean_internal_panic_out_of_memory@PLT
    ud2
    .cfi_endproc
.size l_Lean_Level_toNat,.-l_Lean_Level_toNat

.macro boxed name, boolean=0, second=0
.globl l_Lean_Level_\name\()___boxed
.type l_Lean_Level_\name\()___boxed,@function
l_Lean_Level_\name\()___boxed:
    .cfi_startproc
    sub rsp, 40
    .cfi_adjust_cfa_offset 40
    mov [rsp], rdi
.if \second
    mov [rsp + 8], rsi
.endif
    call l_Lean_Level_\name
.if \boolean
    movzx eax, al
    lea rax, [rax*2 + 1]
.endif
    mov [rsp + 16], rax
.if \second
    mov rdi, [rsp + 8]
    call .Ldrop
.endif
    mov rdi, [rsp]
    call .Ldrop
    mov rax, [rsp + 16]
    add rsp, 40
    .cfi_adjust_cfa_offset -40
    ret
    .cfi_endproc
.size l_Lean_Level_\name\()___boxed,.-l_Lean_Level_\name\()___boxed
.endm

boxed isNeverZero, 1
boxed occurs, 1, 1
boxed getOffsetAux
boxed getOffset
boxed getLevelOffset
boxed toNat

.Lown:
    .cfi_startproc
    mov rax, rdi
    test dil, 1
    jnz .Lown_done
    cmp dword ptr [rdi], 0
    je .Lown_done
    jl .Lown_cold
    inc dword ptr [rdi]
.Lown_done:
    ret
.Lown_cold:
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
