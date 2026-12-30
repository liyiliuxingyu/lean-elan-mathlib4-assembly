# SPDX-License-Identifier: Apache-2.0
# Resolve S + A or S + A - P. Check the entire target range inside the
# original input section, including every byte of an absolute 64-bit field.
.text
.Lle_relocate:
    push r13
    mov r13d, 1
.Lle_next_table:
    mov ebx, r13d
    shl ebx, 6
    add rbx, [r12+F_SEC]
    cmp dword ptr [rbx+4], 4
    jne .Lle_skip_table
    mov eax, [rbx+40]
    cmp eax, [r12+F_SYMNO]
    jne .Lle_invalid_rela
    mov r14, [rbx+24]
    add r14, [r12+F_BUF]
    mov r15, [rbx+32]
    add r15, r14
    call .Lle_section_name
    lea rbp, [rsi+5]
    mov eax, [rbx+44]
    cmp eax, [r12+F_COUNT]
    jae .Lle_invalid_rela
    cmp eax, [r12+F_MERGE_NO]
    je .Lle_invalid_rela
    mov ebx, eax
    shl ebx, 6
    add rbx, [r12+F_SEC]
    mov edx, eax
    shl edx, 4
    add rdx, [r12+F_MAP]
    mov eax, [rdx+M_GROUP]
    cmp eax, CODE
    jb .Lle_invalid_rela
    cmp eax, TLSZERO
    je .Lle_invalid_rela
    cmp eax, ZERO
    jae .Lle_invalid_rela
    lea rdi, [rip+.Lle_groups]
    shl eax, 5
    add rdi, rax
    mov r8d, [rdx+M_OFF]
    mov r9d, r8d
    add r8d, [rdi+G_FILE]
    add r9d, [rdi+G_VMA]
    mov r10, [rbx+32]
    mov r11, [r12+F_VALS]
    call .Lle_section_name
    mov rdi, rbp
    call .Lle_equal
    jne .Lle_invalid_rela
.Lle_fix:
    cmp r14, r15
    jae .Lle_skip_table
    mov eax, [r14+12]
    cmp eax, [r12+F_NSYM]
    jae .Lle_invalid_rela
    test eax, eax
    jz .Lle_invalid_rela
    cmp eax, [r12+F_GOT]
    je .Lle_invalid_rela
    imul ebp, eax, 24
    add rbp, [r12+F_SYMS]
    cmp byte ptr [rbp+4], 6
    sete cl
    cmp dword ptr [r14+8], 23
    sete dl
    cmp cl, dl
    jne .Lle_invalid_rela
    mov rax, [r11+rax*8]
    cmp byte ptr [rbp+4], 3
    jne 3f
    test rax, rax
    jz .Lle_invalid_rela
3:  add rax, [r14+16]
    jo .Lle_invalid_rela
    mov edx, [r14+8]
    mov ecx, 4
    cmp edx, 1
    jne 1f
    mov ecx, 8
1:  mov rdi, [r14]
    mov rsi, r10
    sub rsi, rdi
    jc .Lle_invalid_rela
    cmp rsi, rcx
    jb .Lle_invalid_rela
    mov esi, [rbx+4]
    cmp esi, 1
    jne .Lle_invalid_rela
    mov ebp, r13d
    shl ebp, 6
    add rbp, [r12+F_SEC]
    mov ebp, [rbp+44]
    shl ebp, 4
    add rbp, [r12+F_MAP]
    cmp dword ptr [rbp+M_GROUP], FRAME
    jne 2f
    cmp edx, 2
    jne .Lle_invalid_rela
    mov esi, [rbp+M_OFF]
    add esi, edi
    test esi, 3
    jnz .Lle_invalid_rela
    cmp esi, LF_MAX
    jae .Lle_invalid_rela
    shr esi, 2
    lea rbp, [rip+.Lle_fde]
    cmp byte ptr [rbp+rsi], 1
    jne .Lle_invalid_rela
    mov byte ptr [rbp+rsi], 0
    dec dword ptr [rip+.Lle_to_fix]
2:  cmp edx, 1
    je .Lle_apply
    cmp edx, 10
    je .Lle_unsigned
    cmp edx, 11
    je .Lle_signed
    cmp edx, 23
    je .Lle_signed
    cmp edx, 2
    je .Lle_relative
    cmp edx, 4
    jne .Lle_invalid_rela
.Lle_relative:
    lea rsi, [r9+rdi]
    sub rax, rsi
    jo .Lle_invalid_rela
.Lle_signed:
    movsxd rsi, eax
    cmp rax, rsi
    jne .Lle_invalid_rela
    jmp .Lle_apply
.Lle_unsigned:
    mov esi, eax
    cmp rax, rsi
    jne .Lle_invalid_rela
.Lle_apply:
    add edi, r8d
    lea rsi, [rip+.Lle_mark]
    mov edx, ecx
1:  lea ebp, [rdi+rdx-1]
    bts dword ptr [rsi], ebp
    jc .Lle_invalid_rela
    dec edx
    jnz 1b
    lea rsi, [rip+.Lle_image]
    cmp ecx, 4
    je 2f
    mov [rsi+rdi], rax
    jmp 3f
2:  mov [rsi+rdi], eax
3:  add r14, 24
    jmp .Lle_fix
.Lle_skip_table:
    inc r13d
    cmp r13d, [r12+F_COUNT]
    jb .Lle_next_table
    pop r13
    ret
