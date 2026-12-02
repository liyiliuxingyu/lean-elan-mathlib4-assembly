# SPDX-License-Identifier: Apache-2.0
# Isolated Level shape, structural-equality ABI, Nat and Option tests.
.intel_syntax noprefix
.macro level label, tag, fields:vararg
.balign 8
\label:
    .long 0
    .word 0
    .if \tag == 2 || \tag == 3
        .byte 2, \tag
    .else
        .byte 1, \tag
    .endif
    .quad \fields
    .quad 0
.endm
.data
.Lname_p: .quad 0, 1
.Lname_q: .quad 0, 3
level .Lp, 4, .Lname_p
level .Lpd, 4, .Lname_p
level .Lq, 4, .Lname_q
level .Lmvar, 5, .Lname_p
level .Lone, 1, 1
level .Ltwo, 1, .Lone
level .Lsucc_p, 1, .Lp
level .Lmax_false, 2, .Lp, .Lmvar
level .Lmax_left, 2, .Lsucc_p, .Lmvar
level .Lmax_right, 2, .Lp, .Lone
level .Limax_false, 3, .Lone, .Lp
level .Limax_zero, 3, .Lone, 1
level .Limax_true, 3, .Lp, .Lone
.Lbig_input: .long 3; .word 0; .byte 0,250
.Lbig_result: .long 1; .word 0; .byte 0,250
.section .data.rel.ro
.Lnever_cases:
    .quad 1,0, .Lp,0, .Lmvar,0, .Lone,1, .Ltwo,1, .Lsucc_p,1
    .quad .Lmax_false,0, .Lmax_left,1, .Lmax_right,1
    .quad .Limax_false,0, .Limax_zero,0, .Limax_true,1
.Lnever_end:
.bss
.balign 8
.Ldeep: .skip 4096*24
.Lsome: .skip 16
.Lheartbeat: .skip 8
.Lcold_inc: .skip 8
.Lcold_dec: .skip 8
.Lbig_add: .skip 8
.Lbig_usize: .skip 8
.Loom: .skip 8
.text
.globl _start
.type _start,@function
_start:
    mov ebp, 1
    cmp qword ptr [rsp], 1
    jne .Loom_control
    lea r12, [rip + .Lnever_cases]
.Lnever_case:
    mov rdi, [r12]
    call l_Lean_Level_isNeverZero
    movzx eax, al
    cmp rax, [r12 + 8]
    jne .Lfail
    mov rdi, [r12]
    call l_Lean_Level_isNeverZero___boxed
    mov rdx, [r12 + 8]
    lea rdx, [rdx*2 + 1]
    cmp rax, rdx
    jne .Lfail
    add r12, 16
    lea rax, [rip + .Lnever_end]
    cmp r12, rax
    jb .Lnever_case

    inc ebp
    lea rdi, [rip + .Lpd]
    lea rsi, [rip + .Lmax_false]
    call l_Lean_Level_occurs
    test al, al
    jz .Lfail
    lea rdi, [rip + .Lq]
    lea rsi, [rip + .Lmax_false]
    call l_Lean_Level_occurs
    test al, al
    jnz .Lfail
    mov edi, 1
    lea rsi, [rip + .Limax_zero]
    call l_Lean_Level_occurs___boxed
    cmp rax, 3
    jne .Lfail

    inc ebp
    lea rdi, [rip + .Ltwo]
    mov esi, 15
    call l_Lean_Level_getOffsetAux
    cmp rax, 19                        # 7 + 2
    jne .Lfail
    lea rdi, [rip + .Lsucc_p]
    call l_Lean_Level_getOffset___boxed
    cmp rax, 3
    jne .Lfail
    lea rdi, [rip + .Ltwo]
    mov rsi, -1
    call l_Lean_Level_getOffsetAux
    cmp rax, 19                        # boundary conversion then modeled big + 1
    jne .Lfail
    cmp qword ptr [rip + .Lbig_usize], 1
    jne .Lfail
    cmp qword ptr [rip + .Lbig_add], 1
    jne .Lfail
    lea rdi, [rip + .Lone]
    lea rsi, [rip + .Lbig_input]
    call l_Lean_Level_getOffsetAux___boxed
    cmp rax, 19
    jne .Lfail
    cmp dword ptr [rip + .Lbig_input], 2
    jne .Lfail

    inc ebp
    mov dword ptr [rip + .Lp], -1
    lea rdi, [rip + .Lsucc_p]
    call l_Lean_Level_getLevelOffset
    lea rdx, [rip + .Lp]
    cmp rax, rdx
    jne .Lfail
    cmp dword ptr [rip + .Lp], -2
    jne .Lfail
    cmp qword ptr [rip + .Lcold_inc], 1
    jne .Lfail
    mov dword ptr [rip + .Lp], 0
    mov dword ptr [rip + .Lsucc_p], 2
    lea rdi, [rip + .Lsucc_p]
    call l_Lean_Level_getLevelOffset___boxed
    lea rdx, [rip + .Lp]
    cmp rax, rdx
    jne .Lfail
    cmp dword ptr [rip + .Lsucc_p], 1
    jne .Lfail
    mov dword ptr [rip + .Lsucc_p], 0

    inc ebp
    mov edi, 1
    call l_Lean_Level_toNat
    cmp word ptr [rax + 6], 0x0101
    jne .Lfail
    cmp word ptr [rax + 4], 16
    jne .Lfail
    cmp qword ptr [rax + 8], 1
    jne .Lfail
    lea rdi, [rip + .Ltwo]
    call l_Lean_Level_toNat___boxed
    cmp qword ptr [rax + 8], 5
    jne .Lfail
    cmp qword ptr [rip + .Lheartbeat], 2
    jne .Lfail
    lea rdi, [rip + .Lsucc_p]
    call l_Lean_Level_toNat
    cmp rax, 1
    jne .Lfail
    cmp qword ptr [rip + .Lheartbeat], 2
    jne .Lfail

    inc ebp
    lea rdi, [rip + .Ldeep]
    lea rdx, [rip + .Lp]
    mov ecx, 4096
.Llink:
    mov byte ptr [rdi + 6], 1
    mov byte ptr [rdi + 7], 1
    mov [rdi + 8], rdx
    mov rdx, rdi
    add rdi, 24
    dec ecx
    jnz .Llink
    mov r12, rdx
    mov rdi, r12
    call l_Lean_Level_getOffset
    cmp rax, 8193
    jne .Lfail
    mov rdi, r12
    call l_Lean_Level_getLevelOffset
    lea rdx, [rip + .Lp]
    cmp rax, rdx
    jne .Lfail
    mov rdi, r12
    call l_Lean_Level_toNat
    cmp rax, 1
    jne .Lfail
    mov qword ptr [rip + .Ldeep + 8], 1
    mov rdi, r12
    call l_Lean_Level_toNat
    cmp qword ptr [rax + 8], 8193
    jne .Lfail
    xor edi, edi
    jmp .Lexit
.Loom_control:
    mov qword ptr [rip + .Loom], 1
    mov edi, 1
    call l_Lean_Level_toNat
    ud2
.Lfail:
    mov edi, ebp
.Lexit:
    mov eax, 60
    syscall
.size _start,.-_start

.globl lean_level_eq
lean_level_eq:
    mov rax, rsp
    and eax, 15
    cmp eax, 8
    jne .Lfail
    cmp rdi, rsi
    je .Leq_true
    test dil, 1
    jnz .Leq_false
    test sil, 1
    jnz .Leq_false
    movzx eax, byte ptr [rdi + 7]
    cmp al, [rsi + 7]
    jne .Leq_false
    cmp eax, 4
    jne .Leq_false
    mov rax, [rdi + 8]
    cmp rax, [rsi + 8]
    jne .Leq_false
.Leq_true:
    mov eax, 1
    jmp .Leq_return
.Leq_false:
    xor eax, eax
.Leq_return:
    xor edi, edi
    xor esi, esi
    ret
.globl lean_inc_ref_cold
lean_inc_ref_cold:
    inc qword ptr [rip + .Lcold_inc]
    dec dword ptr [rdi]
    mov eax, 0xdeadbeef
    xor edi, edi
    ret
.globl lean_dec_ref_cold
lean_dec_ref_cold:
    inc qword ptr [rip + .Lcold_dec]
    mov eax, 0xdeadbeef
    xor edi, edi
    ret
.globl lean_big_usize_to_nat
lean_big_usize_to_nat:
    movabs rax, 0x8000000000000000
    cmp rdi, rax
    jne .Lfail
    inc qword ptr [rip + .Lbig_usize]
    lea rax, [rip + .Lbig_result]
    ret
.globl lean_nat_big_add
lean_nat_big_add:
    cmp rsi, 3
    jne .Lfail
    inc qword ptr [rip + .Lbig_add]
    mov eax, 19
    ret
.globl lean_inc_heartbeat
lean_inc_heartbeat:
    inc qword ptr [rip + .Lheartbeat]
    mov eax, 0xdeadbeef
    xor edi, edi
    ret
.globl mi_malloc_small
mi_malloc_small:
    cmp rdi, 16
    jne .Lfail
    mov rax, rsp
    and eax, 15
    cmp eax, 8
    jne .Lfail
    cmp qword ptr [rip + .Loom], 0
    jne .Lzero
    lea rax, [rip + .Lsome]
    ret
.Lzero:
    xor eax, eax
    ret
.globl lean_internal_panic_out_of_memory
lean_internal_panic_out_of_memory:
    cmp qword ptr [rip + .Loom], 1
    jne .Lfail
    cmp qword ptr [rip + .Lheartbeat], 1
    jne .Lfail
    mov edi, 73
    jmp .Lexit
.section .note.GNU-stack,"",@progbits
