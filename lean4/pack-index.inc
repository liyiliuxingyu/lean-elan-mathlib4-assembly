# SPDX-License-Identifier: Apache-2.0
# GNU archive writer for short member names from either manifest.
# Accumulate big-endian member offsets and NUL-terminated export names
# ahead of the body. Once their sizes are known, move the index into place.
.ifdef LEANASM_COFF
.section .rdata,"dr"
.else
.section .rodata
.endif
pk_magic: .ascii "!<arch>\n"
pk_member_header:
    .ascii "                0           0     0     644               \140\n"
.if (.-pk_member_header)!=60
.error "member header size"
.endif
pk_index_header:
    .ascii "/               0           0     0     0                 \140\n"
.if (.-pk_index_header)!=60
.error "symbol header size"
.endif

.text
.ifndef PACK_FIXED
# Walk the completed assembler's own symbol records in symbol-table order.
# A name is added only for a defined external. Driver objects stay separate.
.Lpk_exports:
    mov dword ptr [rip+pk_found_init],0
.ifdef LEANASM_COFF
    lea r14,[rip+ca_sec]
    mov ebp,[rip+ca_sections]
1:  cmp byte ptr [r14+CS_STORAGE],2
    jne 2f
    mov r8,[r14+CS_KEY]
    test r8,r8
    jz .Lpk_bad
    call .Lpk_export
2:  add r14,64
    dec ebp
    jnz 1b
.else
    lea r14,[rip+ea_symbols]
    mov ebp,[rip+ea_seen]
1:  test ebp,ebp
    jz 3f
    mov r8,[r14]
    mov eax,[r8+CN_ROLE]
    and eax,EA_DEF|16
    cmp eax,EA_DEF|16
    jne 2f
    call .Lpk_export
2:  add r14,8
    dec ebp
    jmp 1b
3:
.endif
    ret

.Lpk_export:
    mov ecx,[r8+CN_LEN]
    cmp ecx,[rip+pk_length+4*4]
    jne 1f
    mov rsi,[r8+CN_PTR]
    mov rdi,[rip+pk_col+4*8]
    repe cmpsb
    jne 1f
    inc dword ptr [rip+pk_found_init]
1:  cmp dword ptr [rip+pk_program],-1
    jne .Lca_ret
    mov ecx,[r8+CN_LEN]
    mov rsi,[r8+CN_PTR]
.endif
# RSI name, ECX length. Image mode reads the finished object symbol table.
.Lpk_add_name:
.ifdef PACK_FIXED
    cmp dword ptr [rip+rp_mode],0
    jne 2f
    cmp ecx,[rip+pk_length+4*4]
    jne 1f
    push rsi
    push rcx
    mov rdi,[rip+pk_col+4*8]
    repe cmpsb
    pop rcx
    pop rsi
    jne 1f
    inc dword ptr [rip+pk_found_init]
1:  cmp dword ptr [rip+pk_program],-1
    jne .Lca_ret
2:
.endif
    test ecx,ecx
    jz .Lpk_bad
    mov r9,[rip+pk_base]
    mov edx,[rip+pk_symbols]
    cmp edx,PK_OFFSETS/4
    jae .Lpk_full
    mov eax,[rip+pk_body]
    mov [r9+rdx*4],eax
    inc dword ptr [rip+pk_symbols]
    mov eax,[rip+pk_names]
    lea edx,[rax+rcx+1]
    cmp edx,PK_PREFIX-PK_OFFSETS-4096
    ja .Lpk_full
    mov [rip+pk_names],edx
    lea rdi,[r9+rax+PK_OFFSETS]
    rep movsb
    mov byte ptr [rdi],0
    ret

.Lpk_append:
    mov ebx,[rip+pk_body]
    mov esi,[rip+pk_object_size]
    add esi,61
    and esi,-2
    lea eax,[rsi+rbx]
    cmp eax,PK_LIMIT
    ja .Lpk_full
    mov [rip+pk_body],eax
    mov r12,[rip+pk_base]
    lea r12,[r12+rbx+PK_PREFIX]
    mov rdi,r12
    sub rsp,8
    call .Lpk_commit
    add rsp,8
    mov rdi,r12
    lea rsi,[rip+pk_member_header]
    mov ecx,60
    rep movsb
    mov rdi,r12
    mov rsi,[rip+pk_col+3*8]
    mov ecx,[rip+pk_length+3*4]
    cmp ecx,15
    ja .Lpk_row
    rep movsb
    mov byte ptr [rdi],47
    lea rdi,[r12+48]
    mov eax,[rip+pk_object_size]
    call .Lpk_decimal
    lea rdi,[r12+60]
    lea rsi,[rip+pk_object]
    mov ecx,[rip+pk_object_size]
    rep movsb
    test byte ptr [rip+pk_object_size],1
    jz 1f
    mov byte ptr [rdi],10
1:  inc dword ptr [rip+pk_members]
    ret

# EAX positive 32-bit decimal, left aligned within a 10-byte field.
.Lpk_decimal:
    mov r8d,10
    xor ecx,ecx
1:  xor edx,edx
    div r8d
    add dl,48
    push rdx
    inc ecx
    test eax,eax
    jnz 1b
2:  pop rdx
    mov [rdi],dl
    inc rdi
    dec ecx
    jnz 2b
    ret

.Lpk_index:
    mov r12,[rip+pk_base]
    mov ebx,[rip+pk_symbols]
    test ebx,ebx
    jz .Lpk_bad
    mov ecx,[rip+pk_names]
    lea ebp,[rcx+rbx*4+5]
    and ebp,-2                        # size includes an optional NUL pad
    lea r13d,[rbp+68]                 # signature + symbol directory + payload
    cmp r13d,PK_PREFIX
    ja .Lpk_full
    lea r14,[r12+PK_PREFIX]
    sub r14,r13
    mov [rip+pk_archive],r14
    mov eax,[rip+pk_body]
    add rax,r13
    mov [rip+pk_bytes],rax
    # Both moves can overlap. The destination starts above the source.
    lea rdi,[r12+PK_PREFIX-1]
    test ecx,1
    jz 1f
    mov byte ptr [rdi],0
    dec rdi
1:  lea rsi,[r12+rcx+PK_OFFSETS-1]
    std
    rep movsb
    cld
    mov ecx,ebx
2:  dec ecx
    mov eax,[r12+rcx*4]
    add eax,r13d
    bswap eax
    mov [r14+rcx*4+72],eax
    test ecx,ecx
    jnz 2b
    bswap ebx
    mov [r14+68],ebx
    mov rdi,r14
    mov rax,[rip+pk_magic]
    stosq
    lea rsi,[rip+pk_index_header]
    mov ecx,60
    rep movsb
    lea rdi,[r14+56]
    mov eax,ebp
    jmp .Lpk_decimal
