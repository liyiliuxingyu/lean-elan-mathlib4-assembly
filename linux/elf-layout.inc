# SPDX-License-Identifier: Apache-2.0
# Physical order is code/data, symbols, RELA tables, address significance,
# the shared string table, then the 8-byte-aligned section headers.
.Lea_layout:
    mov ebx,64
    lea r14,[rip+ca_sec+2*64]
.Lea_regular:
    mov eax,[r14+ES_KIND]
    cmp eax,EA_ADDSIG
    je .Lea_plan_tables
    cmp eax,4
    je 2f
    mov ecx,[r14+ES_ALIGN]
    lea ebx,[rbx+rcx-1]
    neg ecx
    and ebx,ecx
    mov [r14+ES_OFFS],ebx
    cmp eax,8
    je 2f
    add ebx,[r14+ES_SIZE]
2:  add r14,64
    jmp .Lea_regular
.Lea_plan_tables:
    add ebx,7
    and ebx,-8
    mov [r14+64+ES_OFFS],ebx
    mov rax,[rip+ca_dest]
    add rax,rbx
    mov [rip+ca_table],rax
    imul eax,[rip+ca_symbols],24
    mov [r14+64+ES_SIZE],eax
    add ebx,eax
    lea r14,[rip+ca_sec+3*64]
1:  cmp dword ptr [r14+ES_KIND],EA_ADDSIG
    je 3f
    cmp dword ptr [r14+ES_KIND],4
    jne 2f
    mov [r14+ES_OFFS],ebx
    add ebx,[r14+ES_SIZE]
2:  add r14,64
    jmp 1b
3:  mov [r14+ES_OFFS],ebx
    add ebx,[r14+ES_SIZE]
    mov [rip+ca_sec+64+ES_OFFS],ebx
    mov rdi,[rip+ca_dest]
    lea rax,[rdi+rbx]
    mov [rip+ca_strings],rax
    lea ecx,[rbx+1]
    cmp rcx,[rip+ca_capacity]
    ja .Lca_full
    xor eax,eax
    rep stosb
    call .Lca_write_strings
    mov [rip+ca_sec+64+ES_SIZE],eax
    mov rdi,[rip+ca_strings]
    add rdi,rax
    mov rdx,rdi
    sub rdx,[rip+ca_dest]
    lea rax,[rdx+7]
    and rax,-8
    mov [rip+ea_headers],rax
    mov ecx,[rip+ca_sections]
    shl rcx,6
    add rcx,rax
    cmp rcx,[rip+ca_capacity]
    ja .Lca_full
    mov [rip+ea_result],rcx
    sub rcx,rdx
    xor eax,eax
    rep stosb

    mov rdi,[rip+ca_dest]
    mov rax,[rip+ea_ident]
    mov [rdi],rax
    mov dword ptr [rdi+16],0x003e0001
    mov dword ptr [rdi+20],1
    mov r12,[rip+ea_headers]
    mov [rdi+40],r12
    mov word ptr [rdi+52],64
    mov word ptr [rdi+58],64
    mov eax,[rip+ca_sections]
    mov [rdi+60],ax
    mov word ptr [rdi+62],1
    lea r12,[rdi+r12+64]
    lea r14,[rip+ca_sec+64]
    mov ebp,[rip+ca_sections]
    dec ebp                            # last section is .symtab
.Lea_emit_header:
    mov rax,[r14+ES_NAME]
    mov eax,[rax+CN_STR]
    mov [r12],eax
    mov eax,[r14+ES_KIND]
    mov [r12+4],eax
    mov ecx,[r14+ES_FLAGS]
    mov [r12+8],ecx
    mov edi,[r14+ES_OFFS]
    mov [r12+24],edi
    add rdi,[rip+ca_dest]
    mov ecx,[r14+ES_SIZE]
    mov [r12+32],ecx
    mov edx,[r14+ES_ALIGN]
    mov [r12+48],edx
    mov edx,[r14+ES_ENT]
    mov [r12+56],edx
    cmp eax,4
    je .Lea_emit_rela
    cmp eax,2
    je .Lea_emit_symbols
    cmp eax,EA_ADDSIG
    jne 1f
    mov [r12+40],ebp
    jmp 2f
1:  cmp eax,1
    jne .Lea_next_header
2:  mov esi,[r14+ES_RAW]
    lea rdx,[rip+ca_raw]
    add rsi,rdx
    rep movsb
.Lea_next_header:
    add r12,64
    add r14,64
    jmp .Lea_emit_header

.Lea_emit_rela:
    mov [r12+40],ebp
    mov eax,[r14-64+ES_ID]
    mov [r12+44],eax
    mov ebx,[r14-64+ES_FIXES]
    imul eax,[r14-64+ES_FIRST],24
    lea r13,[rip+ca_refs]
    add r13,rax
1:  movzx edx,word ptr [r13+CF_KIND]
    test edx,edx
    jz 2f
    mov eax,[r13+CF_OFFSET]
    mov [rdi],eax
    mov [rdi+8],edx
    mov rax,[r13+CF_NAME]
    mov eax,[rax+CN_SYM]
    test eax,eax
    jz .Lca_bad
    mov [rdi+12],eax
    mov rax,[r13+CF_ADD]
    mov [rdi+16],rax
    add rdi,24
2:  add r13,24
    dec ebx
    jnz 1b
    jmp .Lea_next_header

.Lea_emit_symbols:
    mov dword ptr [r12+40],1
    mov eax,[rip+ea_locals]
    mov [r12+44],eax
    mov rax,[rip+ca_file]
    mov eax,[rax+CN_STR]
    mov [rdi+24],eax
    mov byte ptr [rdi+28],4
    mov word ptr [rdi+30],0xfff1
    xor ebx,ebx
    lea r15,[rip+ea_symbols]
.Lea_emit_symbol:
    cmp ebx,[rip+ea_seen]
    jae .Lea_complete
    mov r8,[r15+rbx*8]
    inc ebx
    mov eax,[r8+CN_SYM]
    test eax,eax
    jz .Lea_emit_symbol
    imul eax,eax,24
    mov rdi,[rip+ca_table]
    add rdi,rax
    mov eax,[r8+CN_ROLE]
    mov [rdi+4],al
    mov ecx,[r8+CN_SECTION]
    mov [rdi+6],cx
    test eax,EA_SECTION
    jnz .Lea_emit_symbol
    mov edx,[r8+CN_STR]
    mov [rdi],edx
    mov edx,[r8+CN_VALUE]
    mov [rdi+8],edx
    test eax,EA_SIZED
    jz .Lea_emit_symbol
    lea rdx,[rip+ca_name]
    sub r8,rdx
    shr r8,3
    lea rax,[rip+ea_sizes]
    mov eax,[rax+r8]
    mov [rdi+16],eax
    jmp .Lea_emit_symbol
.Lea_complete:
    mov rax,[rip+ea_result]
    ret
