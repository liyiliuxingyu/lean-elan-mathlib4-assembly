# SPDX-License-Identifier: Apache-2.0
# Handle the zR unwind records emitted by GAS for the standalone tools.
# Keep one CIE, redirect each FDE back to it and trim only DW_CFA_nop
# padding at the end of a contribution. Other CIE formats are rejected.
.equ LF_MAX, 2097152
.bss
.balign 8
.Lle_unwind_data: .skip LF_MAX
.Lle_fde: .skip LF_MAX/4
.Lle_to_fix: .long 0
.balign 8
.Lle_last_fde: .quad 0
.section .rodata
.Lle_cie:
    .long 20,0
    .byte 1,122,82,0,1,120,16,1,27,12,7,8,144,1,0,0
.text
.Lle_add_frame:
    bts dword ptr [r12+F_MASK], FRAME
    jc .Lle_bad
    cmp qword ptr [rbx+48], 8
    jne .Lle_bad
    cmp qword ptr [rbx+32], 44
    jb .Lle_bad
    mov dword ptr [r14+M_GROUP], FRAME
    lea r8, [rip+.Lle_groups+FRAME*G_BYTES]
    mov dword ptr [r8+G_ALIGN], 8
    mov rsi, [r14+M_HOST]
    mov r9, rsi
    mov r10, [rbx+32]
    add r10, rsi
    lea rdi, [rip+.Lle_cie]
    mov ecx, 24
    repe cmpsb
    jne .Lle_bad
    mov edx, [r8+G_SIZE]
    lea r11, [rip+.Lle_unwind_data]
    test edx, edx
    jz 2f
    # Extend the previous final FDE by four DW_CFA_nop bytes only if
    # the next contribution requires it for eight-byte alignment.
    test edx, 4
    jz 1f
    mov rax, [rip+.Lle_last_fde]
    add dword ptr [rax], 4
    add edx, 4
    jmp 1f
2:  lea rdi, [r11]
    mov rsi, r9
    mov ecx, 24
    rep movsb
    mov edx, 24
1:  sub edx, 24
    mov [r14+M_OFF], edx
    add r11, rdx
    add rdx, [rbx+32]
    cmp rdx, LF_MAX
    ja .Lle_limit
    push r12
    push r13
    push r14
    push r15
    mov r12, rsi
.Lle_fde_next:
    mov rax, r10
    sub rax, r12
    cmp rax, 20
    jb .Lle_bad
    mov eax, [r12]
    cmp eax, 16
    jb .Lle_bad
    test eax, 3
    jnz .Lle_bad
    lea r13, [r12+rax+4]
    cmp r13, r10
    ja .Lle_bad
    mov r14, r12
    sub r14, r9
    lea rax, [r14+4]
    cmp [r12+4], eax
    jne .Lle_bad
    cmp byte ptr [r12+16], 0
    jne .Lle_bad
    lea rsi, [r12+17]
    mov r15, rsi
.Lle_opcode:
    cmp rsi, r13
    je .Lle_fde_finish
    ja .Lle_bad
    lodsb
    test al, al
    jz .Lle_opcode
    cmp al, 0xc0
    jae .Lle_cfa_done
    cmp al, 0x80
    jae .Lle_one_leb
    cmp al, 0x40
    jae .Lle_cfa_done
    cmp al, 10
    je .Lle_cfa_done
    cmp al, 11
    je .Lle_cfa_done
    cmp al, 12
    je .Lle_two_leb
    cmp al, 13
    je .Lle_one_leb
    cmp al, 14
    je .Lle_one_leb
    sub al, 2
    cmp al, 2
    ja .Lle_bad
    mov cl, al
    mov eax, 1
    shl eax, cl
    add rsi, rax
    jmp .Lle_cfa_done
.Lle_two_leb:
    call .Lle_leb
.Lle_one_leb:
    call .Lle_leb
.Lle_cfa_done:
    mov r15, rsi
    jmp .Lle_opcode
.Lle_leb:
    mov ecx, 10
1:  cmp rsi, r13
    jae .Lle_bad
    lodsb
    test al, al
    jns 2f
    dec ecx
    jnz 1b
    jmp .Lle_bad
2:  ret
.Lle_fde_finish:
    sub r15, r12
    add r15, 3
    and r15, -4
    lea rax, [r12+r15]
    cmp rax, r13
    je 1f
    cmp r13, r10
    jne .Lle_bad
1:  lea rdi, [r11+r14]
    mov rsi, r12
    mov rcx, r15
    rep movsb
    lea rdi, [r11+r14]
    lea eax, [r15-4]
    mov [rdi], eax
    mov [rip+.Lle_last_fde], rdi
    lea rax, [rip+.Lle_unwind_data]
    mov rcx, rdi
    sub rcx, rax
    lea eax, [rcx+4]
    mov [rdi+4], eax
    lea eax, [rcx+8]
    shr eax, 2
    lea rdx, [rip+.Lle_fde]
    mov byte ptr [rdx+rax], 1
    inc dword ptr [rip+.Lle_to_fix]
    add ecx, r15d
    mov [r8+G_SIZE], ecx
    mov r12, r13
    cmp r12, r10
    jb .Lle_fde_next
    pop r15
    pop r14
    pop r13
    pop r12
    jmp .Lle_next_section
