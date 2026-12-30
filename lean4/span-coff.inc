# SPDX-License-Identifier: Apache-2.0
# Little-endian AMD64 COFF. For these Clang exports a public function
# starts at zero in a dedicated code COMDAT. Its section has the exact
# stored length, with alignment gaps outside the raw data span.
.Lcoff:
    lea rax, [rip+coff_label]
    mov [rip+format], rax
    lea rax, [rip+coff_text]
    mov [rip+sect_prefix], rax
    cmp dword ptr [r12+16], 0
    jne .Lbad
    movzx eax, word ptr [r12+2]
    test eax, eax
    jz .Lbad
    cmp eax, 32767
    ja .Llarge
    mov [rip+sect_count], eax
    imul eax, eax, 40
    lea rdi, [r12+rax+20]
    mov [rip+raw_start], rdi
    mov edx, [r12+8]
    add rdx, r12
    cmp rdx, rdi
    jb .Lbad
    mov [rip+sym_base], rdx
    mov [rip+raw_limit], rdx
    mov eax, [r12+12]
    mov [rip+sym_count], eax
    imul rax, rax, 18
    add rax, rdx
    lea rcx, [rax+4]
    cmp rcx, r13
    ja .Lbad
    mov ecx, [rax]
    add rcx, rax
    cmp rcx, r13
    jne .Lbad
    mov [rip+str_base], rax
    mov [rip+sect_names], rax
    mov [rip+str_end], r13
    mov [rip+sect_end], r13
    xor ebx, ebx
.Lco_symbol:
    cmp ebx, [rip+sym_count]
    je .Lcomplete
    ja .Lbad
    imul ebp, ebx, 18
    add rbp, [rip+sym_base]
    cmp byte ptr [rbp+16], 2
    jne .Lco_next
    cmp word ptr [rbp+14], 32
    jne .Lco_next
    movzx ecx, word ptr [rbp+12]
    test ecx, ecx
    jz .Lco_next
    cmp ecx, [rip+sect_count]
    ja .Lbad
    mov [rip+sect_id], ecx
    cmp dword ptr [rbp+8], 0
    jne .Lbad
    cmp byte ptr [rbp+17], 0
    jne .Lbad
    cmp dword ptr [rbp], 0
    je .Lco_long
    lea rdx, [rbp+8]
    mov [rip+name_limit], rdx
    mov [rip+name_base], rbp
    jmp .Lco_section
.Lco_long:
    mov edx, [rbp+4]
    cmp edx, 4
    jb .Lbad
    add rdx, [rip+str_base]
    cmp rdx, r13
    jae .Lbad
    mov [rip+name_base], rdx
    mov [rip+name_limit], r13
.Lco_section:
    dec ecx
    imul ecx, ecx, 40
    lea rdi, [r12+rcx+20]
    cmp dword ptr [rdi+36], 0x60501020
    jne .Lbad
    cmp qword ptr [rdi+8], 0
    jne .Lbad
    mov eax, [rdi+20]
    mov [rip+file_offset], eax
    add rax, r12
    cmp rax, [rip+raw_start]
    jb .Lbad
    mov ecx, [rdi+16]
    mov [rip+func_size], ecx
    add rax, rcx
    cmp rax, [rip+raw_limit]
    ja .Lbad
    movzx ecx, word ptr [rdi+32]
    mov [rip+nreloc], ecx
    test ecx, ecx
    jz 1f
    mov edx, [rdi+24]
    add rdx, r12
    cmp rdx, rax
    jb .Lbad
    imul ecx, ecx, 10
    add rdx, rcx
    cmp rdx, [rip+raw_limit]
    ja .Lbad
1:  cmp byte ptr [rdi], 47
    jne .Lbad
    xor edx, edx
    mov ecx, 1
.Lco_digit:
    movzx eax, byte ptr [rdi+rcx]
    test al, al
    jz .Lco_lookup
    sub eax, 48
    cmp eax, 9
    ja .Lbad
    imul edx, edx, 10
    add edx, eax
    inc ecx
    cmp ecx, 8
    jb .Lco_digit
.Lco_lookup:
    cmp edx, 4
    jb .Lbad
    add rdx, [rip+sect_names]
    cmp rdx, r13
    jae .Lbad
    mov [rip+text_name], rdx
    call .Lemit
.Lco_next:
    movzx eax, byte ptr [rbp+17]
    lea ebx, [rbx+rax+1]
    jmp .Lco_symbol
