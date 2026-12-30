# SPDX-License-Identifier: Apache-2.0
# ELF64, EM_X86_64, little endian, ET_REL. Accept only sections with
# 32-bit file offsets inside the bounded input. Ignore local functions.
.Lelf:
    lea rax, [rip+elf_label]
    mov [rip+format], rax
    lea rax, [rip+elf_text]
    mov [rip+sect_prefix], rax
    cmp dword ptr [r12+4], 0x00010102
    jne .Lbad
    cmp dword ptr [r12+16], 0x003e0001
    jne .Lbad
    cmp dword ptr [r12+20], 1
    jne .Lbad
    cmp qword ptr [r12+24], 0
    jne .Lbad
    cmp qword ptr [r12+32], 0
    jne .Lbad
    cmp dword ptr [r12+52], 64
    jne .Lbad
    cmp dword ptr [r12+56], 0x00400000
    jne .Lbad
    movzx ecx, word ptr [r12+60]
    cmp ecx, 3
    jb .Lbad
    mov [rip+sect_count], ecx
    mov rax, [r12+40]
    cmp rax, FILE_MAX
    ja .Lbad
    cmp eax, 64
    jb .Lbad
    add rax, r12
    mov [rip+sect_base], rax
    mov [rip+raw_limit], rax
    shl ecx, 6
    add rcx, rax
    cmp rcx, r13
    jne .Lbad
    movzx eax, word ptr [r12+62]
    call .Lef_strings
    mov [rip+sect_names], rsi
    mov [rip+sect_end], rdx

    # First locate the single symbol table. All sections may refer to it.
    mov ebx, 1
    mov rdi, [rip+sect_base]
.Lef_table:
    add rdi, 64
    cmp dword ptr [rdi+4], 2
    jne .Lef_tnext
    cmp dword ptr [rip+symtab_index], 0
    jne .Lbad
    mov [rip+symtab_index], ebx
    call .Lef_records
    mov [rip+sym_count], eax
    mov [rip+sym_base], rsi
    mov eax, [rdi+40]
    push rdi
    call .Lef_strings
    pop rdi
    mov [rip+str_base], rsi
    mov [rip+str_end], rdx
.Lef_tnext:
    inc ebx
    cmp ebx, [rip+sect_count]
    jb .Lef_table
    cmp dword ptr [rip+symtab_index], 0
    je .Lbad

    # Relocation counts belong to sh_info, not the next section.
    mov ebx, 1
    mov rdi, [rip+sect_base]
.Lef_relocation:
    add rdi, 64
    cmp dword ptr [rdi+4], 9
    je .Lbad
    cmp dword ptr [rdi+4], 4
    jne .Lef_rnext
    mov eax, [rdi+40]
    cmp eax, [rip+symtab_index]
    jne .Lbad
    call .Lef_records
    mov ecx, [rdi+44]
    test ecx, ecx
    jz .Lbad
    cmp ecx, [rip+sect_count]
    jae .Lbad
    lea rdx, [rip+rela_counts]
    cmp dword ptr [rdx+rcx*4], 0
    jne .Lbad
    mov [rdx+rcx*4], eax
.Lef_rnext:
    inc ebx
    cmp ebx, [rip+sect_count]
    jb .Lef_relocation
    xor ebx, ebx
    mov rbp, [rip+sym_base]
.Lef_symbol:
    cmp ebx, [rip+sym_count]
    je .Lcomplete
    cmp byte ptr [rbp+4], 0x12
    jne .Lef_skip
    movzx eax, word ptr [rbp+6]
    test eax, eax
    jz .Lef_skip
    cmp eax, [rip+sect_count]
    jae .Lbad
    mov [rip+sect_id], eax
    lea rdx, [rip+rela_counts]
    mov ecx, [rdx+rax*4]
    mov [rip+nreloc], ecx
    shl eax, 6
    mov rdi, [rip+sect_base]
    add rdi, rax
    cmp dword ptr [rdi+4], 1
    jne .Lbad
    cmp qword ptr [rdi+8], 6
    jne .Lbad
    cmp qword ptr [rbp+8], 0
    jne .Lbad
    mov rax, [rbp+16]
    cmp rax, [rdi+32]
    jne .Lbad
    call .Lef_payload
    mov eax, [rdi+24]
    mov [rip+file_offset], eax
    mov eax, [rdi+32]
    mov [rip+func_size], eax
    mov eax, [rdi]
    add rax, [rip+sect_names]
    cmp rax, [rip+sect_end]
    jae .Lbad
    mov [rip+text_name], rax
    mov eax, [rbp]
    add rax, [rip+str_base]
    mov rdx, [rip+str_end]
    cmp rax, rdx
    jae .Lbad
    mov [rip+name_base], rax
    mov [rip+name_limit], rdx
    call .Lemit
.Lef_skip:
    inc ebx
    add rbp, 24
    jmp .Lef_symbol

.Lef_records:
    cmp qword ptr [rdi+56], 24
    jne .Lbad
    call .Lef_payload
    mov eax, [rdi+32]
    xor edx, edx
    mov ecx, 24
    div ecx
    test edx, edx
    jnz .Lbad
    test eax, eax
    jz .Lbad
    ret
.Lef_strings:
    cmp eax, [rip+sect_count]
    jae .Lbad
    test eax, eax
    jz .Lbad
    shl eax, 6
    mov rdi, [rip+sect_base]
    add rdi, rax
    cmp dword ptr [rdi+4], 3
    jne .Lbad
    call .Lef_payload
    cmp rsi, rdx
    jae .Lbad
    cmp byte ptr [rsi], 0
    jne .Lbad
    cmp byte ptr [rdx-1], 0
    jne .Lbad
    ret
.Lef_payload:
    mov rsi, [rdi+24]
    cmp rsi, 64
    jb .Lbad
    cmp rsi, FILE_MAX
    ja .Lbad
    add rsi, r12
    mov rdx, [rdi+32]
    cmp rdx, FILE_MAX
    ja .Lbad
    add rdx, rsi
    cmp rdx, [rip+raw_limit]
    ja .Lbad
    ret
