# SPDX-License-Identifier: Apache-2.0
# Name primitives, pinned Lean v4.19.0 Linux x86-64/GMP ABI.
# lean_name_eq preserves the pinned numeric-collision behavior.
# lean_asm_name_eq_structural additionally compares full numeric components.
.intel_syntax noprefix
.text
.globl lean_name_eq
.type lean_name_eq,@function
lean_name_eq:
    .cfi_startproc
    xor edx, edx
    jmp .Lname_equal_impl
    .cfi_endproc
.size lean_name_eq,.-lean_name_eq

.globl lean_asm_name_eq_structural
.type lean_asm_name_eq_structural,@function
lean_asm_name_eq_structural:
    .cfi_startproc
    mov edx, 1
.Lname_equal_impl:
    mov r8, rdi
    mov r9, rsi
    cmp r8, r9
    je .Lequal
    mov rax, r8
    or rax, r9
    test al, 1
    jnz .Ldifferent
    mov rax, [r8 + 24]
    cmp rax, [r9 + 24]
    jne .Ldifferent
.Lcomponent:
    movzx eax, byte ptr [r8 + 7]
    cmp al, [r9 + 7]
    jne .Ldifferent
    mov r10, [r8 + 16]
    mov r11, [r9 + 16]
    cmp r10, r11
    je .Lprefix
    cmp eax, 1
    jne .Lnumber
    mov rcx, [r10 + 8]                 # String bytes, including final NUL
    cmp rcx, [r11 + 8]
    jne .Ldifferent
    lea rdi, [r10 + 32]
    lea rsi, [r11 + 32]
    repe cmpsb
    jne .Ldifferent
    jmp .Lprefix
.Lnumber:
    # v4.19 compares n1's numeric component against itself. Preserve that ABI;
    # the explicitly structural entry checks both operands instead.
    test edx, edx
    jz .Lprefix
    # Canonical heap Nats exceed the immediate range. Both immediates must
    # compare exactly, and mixed representations cannot denote equal Nats.
    mov rax, r10
    or rax, r11
    test al, 1
    jnz .Ldifferent
    # lean_mpz_object stores GMP's normalized _mp_size at +12 and limbs at +16.
    mov ecx, [r10 + 12]
    test ecx, ecx
    js .Ldifferent
    cmp ecx, [r11 + 12]
    jne .Ldifferent
    mov rdi, [r10 + 16]
    mov rsi, [r11 + 16]
    repe cmpsq
    jne .Ldifferent
.Lprefix:
    mov r8, [r8 + 8]
    mov r9, [r9 + 8]
    cmp r8, r9
    je .Lequal
    mov rax, r8
    or rax, r9
    test al, 1
    jz .Lcomponent
.Ldifferent:
    xor eax, eax
    ret
.Lequal:
    mov eax, 1
    ret
    .cfi_endproc
.size lean_asm_name_eq_structural,.-lean_asm_name_eq_structural

.globl l_Lean_Name_hash___override
.type l_Lean_Name_hash___override,@function
l_Lean_Name_hash___override:
    .cfi_startproc
    mov eax, 1723
    test dil, 1
    jnz .Lhash_done
    mov rax, [rdi + 24]
.Lhash_done:
    ret
    .cfi_endproc
.size l_Lean_Name_hash___override,.-l_Lean_Name_hash___override

.globl lean_name_hash_exported
.type lean_name_hash_exported,@function
lean_name_hash_exported:
    .cfi_startproc
    sub rsp, 24
    .cfi_adjust_cfa_offset 24
    mov [rsp], rdi
    call l_Lean_Name_hash___override
    mov [rsp + 8], rax
    mov rdi, [rsp]
    call .Ldrop
    mov rax, [rsp + 8]
    add rsp, 24
    .cfi_adjust_cfa_offset -24
    ret
    .cfi_endproc
.size lean_name_hash_exported,.-lean_name_hash_exported

.globl l_Lean_Name_getPrefix
.type l_Lean_Name_getPrefix,@function
l_Lean_Name_getPrefix:
    .cfi_startproc
    test dil, 1
    jnz .Lown
    mov rdi, [rdi + 8]
    jmp .Lown
    .cfi_endproc
.size l_Lean_Name_getPrefix,.-l_Lean_Name_getPrefix

.globl l_Lean_Name_getNumParts
.type l_Lean_Name_getNumParts,@function
l_Lean_Name_getNumParts:
    .cfi_startproc
    mov eax, 1
.Lparts:
    test dil, 1
    jnz .Lparts_done
    add rax, 2
    mov rdi, [rdi + 8]
    jmp .Lparts
.Lparts_done:
    ret
    .cfi_endproc
.size l_Lean_Name_getNumParts,.-l_Lean_Name_getNumParts

.globl l_Lean_Name_hasNum
.type l_Lean_Name_hasNum,@function
l_Lean_Name_hasNum:
    .cfi_startproc
.Lhas_num:
    test dil, 1
    jnz .Lno_num
    cmp byte ptr [rdi + 7], 2
    je .Lequal
    mov rdi, [rdi + 8]
    jmp .Lhas_num
.Lno_num:
    xor eax, eax
    ret
    .cfi_endproc
.size l_Lean_Name_hasNum,.-l_Lean_Name_hasNum

.macro boxed name, boolean=0, second=0
.globl l_Lean_Name_\name\()___boxed
.type l_Lean_Name_\name\()___boxed,@function
l_Lean_Name_\name\()___boxed:
    .cfi_startproc
    sub rsp, 40
    .cfi_adjust_cfa_offset 40
    mov [rsp], rdi
.if \second
    mov [rsp + 8], rsi
    call lean_name_eq
.else
    call l_Lean_Name_\name
.endif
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
.size l_Lean_Name_\name\()___boxed,.-l_Lean_Name_\name\()___boxed
.endm

boxed beq, 1, 1
boxed getPrefix
boxed getNumParts
boxed hasNum, 1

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
