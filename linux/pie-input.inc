# SPDX-License-Identifier: Apache-2.0
# The input and layout have already matched their SHA-256 profiles.
# R12 advances through the plan. R14D is 1 for a GNU archive.
.Lpie_member:
    lea rax,[r12+24]
    cmp rax,[rip+pie_end]
    ja .Lpie_bad
    mov [rip+pie_member],r12
    inc dword ptr [rip+pie_members]
    mov eax,[r12]
    mov edx,[r12+4]
    mov [rip+pie_objlen],rdx
    cmp edx,64
    jb .Lpie_bad
    lea rcx,[rax+rdx]
    cmp rcx,[rip+pie_filesize]
    ja .Lpie_bad
    mov rdi,[rip+pie_input]
    add rdi,rax
    mov [rip+pie_object],rdi
    test r14d,r14d
    jnz .Lpie_ar
    test eax,eax
    jnz .Lpie_bad
    cmp rdx,[rip+pie_filesize]
    jne .Lpie_bad
    jmp .Lpie_elf
.Lpie_ar:
    cmp eax,68
    jb .Lpie_bad
    test al,1
    jnz .Lpie_bad
    cmp word ptr [rdi-2],0x0a60
    jne .Lpie_bad
    lea rsi,[rdi-12]
    lea r8,[rdi-2]
    xor eax,eax
1:  movzx ecx,byte ptr [rsi]
    cmp cl,32
    je 2f
    sub ecx,48
    cmp ecx,9
    ja .Lpie_bad
    imul rax,rax,10
    add rax,rcx
    inc rsi
    cmp rsi,r8
    jb 1b
2:  cmp rax,rdx
    jne .Lpie_bad
.Lpie_elf:
    cmp dword ptr [rdi],0x464c457f
    jne .Lpie_bad
    cmp word ptr [rdi+4],0x0102
    jne .Lpie_bad
    cmp dword ptr [rdi+16],0x003e0001
    jne .Lpie_bad
    cmp word ptr [rdi+58],64
    jne .Lpie_bad
    mov rsi,[rdi+40]
    mov rax,rdx
    sub rax,64
    cmp rsi,rax
    ja .Lpie_bad
    lea r8,[rdi+rsi]
    mov [rip+pie_shdr],r8
    movzx eax,word ptr [rdi+60]
    test eax,eax
    jnz 1f
    mov rax,[r8+32]
1:  mov ecx,[r12+12]
    cmp rax,rcx
    jne .Lpie_bad
    shl rax,6
    add rax,rsi
    cmp rax,rdx
    ja .Lpie_bad
    mov eax,[r12+16]
    cmp eax,ecx
    jae .Lpie_bad
    shl rax,6
    add rax,r8
    cmp dword ptr [rax+4],2            # SHT_SYMTAB
    jne .Lpie_bad
    cmp qword ptr [rax+56],24
    jne .Lpie_bad
    mov ecx,[r12+20]
    imul rdx,rcx,24
    cmp rdx,[rax+32]
    jne .Lpie_bad
    add rdx,[rax+24]
    jc .Lpie_bad
    cmp rdx,[rip+pie_objlen]
    ja .Lpie_bad
    lea rsi,[r12+24]
    mov [rip+pie_sym],rsi
    mov eax,[r12+8]
    mov [rip+pie_pending],eax
    lea r12,[rsi+rcx*8]
    imul rax,rax,12
    add rax,r12
    cmp rax,[rip+pie_end]
    ja .Lpie_bad
    cmp dword ptr [rip+pie_pending],0
    je .Lpie_bad
.Lpie_section_loop:
    mov rdx,[rip+pie_member]
    mov eax,[r12]
    cmp eax,[rdx+12]
    jae .Lpie_bad
    shl rax,6
    add rax,[rip+pie_shdr]
    cmp dword ptr [rax+4],1            # SHT_PROGBITS
    jne .Lpie_bad
    test byte ptr [rax+8],4            # SHF_EXECINSTR
    jz .Lpie_bad
    mov rsi,[rax+24]
    mov rcx,[rax+32]
    mov [rip+pie_code_size],rcx
    lea r8,[rsi+rcx]
    cmp r8,rsi
    jb .Lpie_bad
    cmp r8,[rip+pie_objlen]
    ja .Lpie_bad
    add rsi,[rip+pie_object]
    mov edi,[r12+8]
    cmp edi,[rip+pie_text]
    jb .Lpie_bad
    lea r8,[rdi+rcx]
    mov eax,[rip+pie_limit]
    cmp r8,rax
    ja .Lpie_bad
    mov eax,[rip+pie_delta]
    add rax,rdi
    mov [rip+pie_vaddr],rax
    add rdi,[rip+pie_output]
    mov [rip+pie_code],rdi
    rep movsb
    inc dword ptr [rip+pie_sections]
    mov eax,[r12+4]
    test eax,eax
    jz .Lpie_section_next
    cmp eax,[rdx+12]
    jae .Lpie_bad
    shl rax,6
    add rax,[rip+pie_shdr]
    cmp dword ptr [rax+4],4            # SHT_RELA
    jne .Lpie_bad
    cmp qword ptr [rax+56],24
    jne .Lpie_bad
    mov ecx,[rdx+16]
    cmp [rax+40],ecx
    jne .Lpie_bad
    mov ecx,[r12]
    cmp [rax+44],ecx
    jne .Lpie_bad
    mov rsi,[rax+24]
    mov r10,[rax+32]
    add r10,rsi
    jc .Lpie_bad
    cmp r10,[rip+pie_objlen]
    ja .Lpie_bad
    add rsi,[rip+pie_object]
    add r10,[rip+pie_object]
    mov r8,[rip+pie_sym]
    mov r9d,[rdx+20]
    mov rdi,[rip+pie_code]
    mov r11,[rip+pie_code_size]
    call .Lpie_relocate
.Lpie_section_next:
    add r12,12
    dec dword ptr [rip+pie_pending]
    jnz .Lpie_section_loop
    ret
