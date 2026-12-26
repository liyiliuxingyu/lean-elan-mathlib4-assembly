# SPDX-License-Identifier: Apache-2.0
# Resolve branches, number externals, compute all offsets, then write COFF.
.Lca_finalize:
    mov eax,[rip+ca_symbols]
    mov [rip+ca_feature],eax
    inc eax
    mov [rip+ca_symbols],eax
    xor ebx,ebx
    lea r15,[rip+ca_external]
1:  cmp ebx,[rip+ca_undef]
    jae 2f
    mov rax,[r15+rbx*8]
    inc ebx
    cmp dword ptr [rax+CN_ROLE],1
    jne 1b
    # Missing local aliases must never turn into undefined external symbols.
    mov rdx,[rax+CN_PTR]
    mov ecx,[rax+CN_LEN]
    cmp ecx,5
    jb 4f
    cmp dword ptr [rdx],0x65734c2e
    jne 3f
    cmp byte ptr [rdx+4],99
    je .Lca_bad
3:  cmp ecx,8
    jb 4f
    movabs rcx,0x68636e6172624c2e
    cmp [rdx],rcx
    je .Lca_bad
4:  call .Lca_long_name
    mov ecx,[rip+ca_symbols]
    inc ecx
    mov [rax+CN_SYM],ecx
    mov [rip+ca_symbols],ecx
    jmp 1b
2:  add dword ptr [rip+ca_symbols],2 # .file and one auxiliary entry
    # The final .llvm_addrsig section consists of ULEB128 symbol indices.
    xor ebx,ebx
    lea r15,[rip+ca_sig]
    lea rdi,[rip+ca_raw]
    mov ecx,[rip+ca_raw_used]
    add rdi,rcx
3:  cmp ebx,[rip+ca_nsig]
    jae 6f
    mov rax,[r15+rbx*8]
    mov eax,[rax+CN_SYM]
    sub eax,1
    jb .Lca_bad
4:  cmp dword ptr [rip+ca_raw_used],CA_MAX_RAW
    jae .Lca_full
    mov edx,eax
    and dl,127
    shr eax,7
    jz 5f
    or dl,128
5:  mov [rdi],dl
    inc rdi
    inc dword ptr [rip+ca_raw_used]
    inc dword ptr [r14+CS_SIZE]
    test eax,eax
    jnz 4b
    inc ebx
    jmp 3b

6:  mov eax,[rip+ca_sections]
    imul eax,eax,40
    add eax,20
    mov [rip+ca_symbols_at],eax
    lea r14,[rip+ca_sec]
    mov ebp,[rip+ca_sections]
.Lca_plan_section:
    mov eax,[r14+CS_ID]
    test eax,eax
    jz .Lca_bad
    cmp eax,[rip+ca_sections]
    ja .Lca_bad
    cmp eax,3
    jbe 1f
    cmp byte ptr [r14+CS_READY],2
    jne .Lca_bad
1:  mov rdx,[r14+CS_KEY]
    test rdx,rdx
    jz 2f
    cmp dword ptr [rdx+CN_ROLE],2
    jne .Lca_bad
    cmp eax,[rdx+CN_SECTION]
    jne .Lca_bad
2:  mov rdx,[r14+CS_PARENT]
    test rdx,rdx
    jz 3f
    cmp dword ptr [rdx+CN_ROLE],2
    jne .Lca_bad
3:  call .Lca_resolve
    test dword ptr [r14+CS_FLAGS],0x80
    jnz 4f
    mov eax,[r14+CS_SIZE]
    add [rip+ca_symbols_at],eax
4:  mov eax,[r14+CS_RELOCS]
    cmp eax,65535
    ja .Lca_full
    imul eax,eax,10
    add [rip+ca_symbols_at],eax
    add r14,64
    dec ebp
    jnz .Lca_plan_section

    mov rdi,[rip+ca_dest]
    mov eax,[rip+ca_symbols_at]
    add rax,rdi
    mov [rip+ca_table],rax
    mov ecx,[rip+ca_symbols]
    imul rcx,rcx,18
    add rcx,rax
    mov [rip+ca_strings],rcx
    sub rcx,rdi
    add rcx,4
    cmp rcx,[rip+ca_capacity]
    ja .Lca_full
    xor eax,eax
    rep stosb
    call .Lca_write_strings
    call .Lca_crc_init
    mov rdi,[rip+ca_dest]
    mov word ptr [rdi],0x8664
    mov eax,[rip+ca_sections]
    mov [rdi+2],ax
    imul eax,eax,40
    lea r15,[rdi+rax+20]
    mov eax,[rip+ca_symbols_at]
    mov [rdi+8],eax
    mov eax,[rip+ca_symbols]
    mov [rdi+12],eax
    lea r14,[rip+ca_sec]
    mov ebp,[rip+ca_sections]
.Lca_emit_section:
    call .Lca_write_section
    add r14,64
    dec ebp
    jnz .Lca_emit_section
    cmp r15,[rip+ca_table]
    jne .Lca_bad
    call .Lca_tail
    mov rdx,[rip+ca_strings]
    mov eax,[rdx]
    add rax,rdx
    sub rax,[rip+ca_dest]
    ret

# Local jumps are fixed here and do not reach the COFF relocation table.
# References to other symbols retain an implicit REL32, ADDR32NB or ADDR64
# addend in the section contents. Derive offsets from actual label positions.
.Lca_resolve:
    mov ebx,[r14+CS_REFS]
    test ebx,ebx
    jz .Lca_ret
    mov eax,[r14+CS_FIRST]
    imul eax,eax,24
    lea r12,[rip+ca_refs]
    add r12,rax
    mov eax,[r14+CS_RAW]
    lea r13,[rip+ca_raw]
    add r13,rax
.Lca_patch:
    mov r8,[r12+CF_NAME]
    mov edx,[r12+CF_OFFSET]
    movzx ecx,word ptr [r12+CF_WIDTH]
    lea edi,[rdx+rcx]
    cmp edi,[r14+CS_SIZE]
    ja .Lca_bad
    mov rax,[r12+CF_ADD]
    cmp word ptr [r12+CF_KIND],0
    jne .Lca_external_fix
    cmp dword ptr [r8+CN_ROLE],3
    jne .Lca_bad
    mov esi,[r8+CN_SECTION]
    cmp esi,[r14+CS_ID]
    jne .Lca_bad
    mov esi,[r8+CN_VALUE]
    cmp esi,[r14+CS_SIZE]
    jae .Lca_bad
    sub rsi,rdi
    add rax,rsi
    jo .Lca_bad
    cmp ecx,4
    je .Lca_patch_dword
    cmp ecx,1
    jne .Lca_bad
    movsx rsi,al
    cmp rsi,rax
    jne .Lca_bad
    mov [r13+rdx],al
    jmp .Lca_patch_next
.Lca_external_fix:
    cmp dword ptr [r8+CN_SYM],0
    je .Lca_bad
    inc dword ptr [r14+CS_RELOCS]
    cmp ecx,4
    je .Lca_patch_dword
    cmp ecx,8
    jne .Lca_bad
    mov [r13+rdx],rax
    jmp .Lca_patch_next
.Lca_patch_dword:
    movsxd rsi,eax
    cmp rsi,rax
    jne .Lca_bad
    mov [r13+rdx],eax
.Lca_patch_next:
    add r12,24
    dec ebx
    jnz .Lca_patch
    ret

# Section auxiliary CRC-32 uses zero as both seed and final XOR.
.Lca_crc_init:
    cmp dword ptr [rip+ca_crc_ready],0
    jne .Lca_ret
    lea r8,[rip+ca_crc]
    xor ecx,ecx
1:  mov eax,ecx
    mov edx,8
2:  shr eax,1
    jnc 3f
    xor eax,0xedb88320
3:  dec edx
    jnz 2b
    mov [r8+rcx*4],eax
    inc ecx
    cmp ecx,256
    jb 1b
    mov dword ptr [rip+ca_crc_ready],1
    ret

# RAX = interned identifier, RDI = zero-filled 8-byte name field.
.Lca_symbol_name:
    mov ecx,[rax+CN_LEN]
    cmp ecx,8
    ja 1f
    mov rsi,[rax+CN_PTR]
    rep movsb
    ret
1:  mov edx,[rax+CN_STR]
    cmp edx,4
    jb .Lca_bad
    mov [rdi+4],edx
    ret
.Lca_header_name:
    cmp dword ptr [rax+CN_LEN],8
    jbe .Lca_symbol_name
    mov eax,[rax+CN_STR]
    cmp eax,9999999
    ja .Lca_full
    mov byte ptr [rdi],47
    inc rdi
    sub rsp,16
    lea rsi,[rsp+16]
    mov ecx,10
1:  xor edx,edx
    div ecx
    add dl,48
    dec rsi
    mov [rsi],dl
    test eax,eax
    jnz 1b
    lea rcx,[rsp+16]
    sub rcx,rsi
    rep movsb
    add rsp,16
    ret

# R14 points to the logical section, R15 to the next physical data byte.
.Lca_write_section:
    mov eax,[r14+CS_ID]
    imul eax,eax,40
    add rax,[rip+ca_dest]
    lea r13,[rax-20]
    mov rdi,r13
    mov rax,[r14+CS_NAME]
    call .Lca_header_name
    mov eax,[r14+CS_SYM]
    imul eax,eax,18
    add rax,[rip+ca_table]
    mov r12,rax
    mov rdi,rax
    mov rax,[r14+CS_NAME]
    call .Lca_symbol_name
    mov eax,[r14+CS_ID]
    mov [r12+12],ax
    mov word ptr [r12+16],0x0103
    mov rdx,[r14+CS_PARENT]
    test rdx,rdx
    jz 1f
    mov eax,[rdx+CN_SECTION]
1:  mov [r12+30],ax
    mov al,[r14+CS_SELECT]
    mov [r12+32],al
    mov ecx,[r14+CS_SIZE]
    mov [r13+16],ecx
    mov [r12+18],ecx
    mov eax,[r14+CS_RELOCS]
    mov [r13+32],ax
    mov [r12+22],ax
    mov eax,[r14+CS_FLAGS]
    mov [r13+36],eax
    test eax,0x80
    jnz .Lca_key_symbol
    mov rax,r15
    sub rax,[rip+ca_dest]
    mov [r13+20],eax
    mov eax,[r14+CS_RAW]
    lea rsi,[rip+ca_raw]
    add rsi,rax
    mov rdi,r15
    rep movsb
    xor eax,eax
    lea r8,[rip+ca_crc]
2:  cmp r15,rdi
    jae 3f
    xor al,[r15]
    movzx edx,al
    shr eax,8
    xor eax,[r8+rdx*4]
    inc r15
    jmp 2b
3:  mov [r12+26],eax
    cmp dword ptr [r14+CS_RELOCS],0
    je .Lca_key_symbol
    mov rax,r15
    sub rax,[rip+ca_dest]
    mov [r13+24],eax
    mov eax,[r14+CS_FIRST]
    imul eax,eax,24
    lea r8,[rip+ca_refs]
    add r8,rax
    mov ebx,[r14+CS_REFS]
4:  cmp word ptr [r8+CF_KIND],0
    je 5f
    mov eax,[r8+CF_OFFSET]
    mov [r15],eax
    mov rax,[r8+CF_NAME]
    mov eax,[rax+CN_SYM]
    dec eax
    mov [r15+4],eax
    mov ax,[r8+CF_KIND]
    mov [r15+8],ax
    add r15,10
5:  add r8,24
    dec ebx
    jnz 4b
.Lca_key_symbol:
    mov rax,[r14+CS_KEY]
    test rax,rax
    jz .Lca_ret
    add r12,36
    mov rdi,r12
    call .Lca_symbol_name
    mov eax,[r14+CS_ID]
    mov [r12+12],ax
    mov ax,[r14+CS_TYPE]
    mov [r12+14],ax
    mov al,[r14+CS_STORAGE]
    mov [r12+16],al
    ret

.Lca_tail:
    mov eax,[rip+ca_feature]
    imul eax,eax,18
    add rax,[rip+ca_table]
    mov r12,rax
    movabs rax,0x30302e7461656640
    mov [r12],rax
    mov word ptr [r12+12],-1
    mov byte ptr [r12+16],3
    add r12,18
    lea r14,[rip+ca_external]
    xor ebx,ebx
1:  cmp ebx,[rip+ca_undef]
    jae 2f
    mov rax,[r14+rbx*8]
    inc ebx
    cmp dword ptr [rax+CN_ROLE],1
    jne 1b
    mov rdi,r12
    call .Lca_symbol_name
    mov byte ptr [r12+16],2
    add r12,18
    jmp 1b
2:  mov dword ptr [r12],0x6c69662e
    mov byte ptr [r12+4],101
    mov word ptr [r12+12],-2
    mov word ptr [r12+16],0x0167
    lea rdi,[r12+18]
    mov rsi,[rip+ca_file]
    mov ecx,[rip+ca_file_len]
    rep movsb
    ret
