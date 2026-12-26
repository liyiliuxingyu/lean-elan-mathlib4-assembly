# SPDX-License-Identifier: Apache-2.0
# Preserve first appearance independently of the eventual local/global split.
# A section alias is registered at the section switch, even if a jump table
# or another function referenced that section before its definition.
.Lea_touch:
    test dword ptr [rax+CN_ROLE],EA_SEEN
    jnz .Lca_ret
    or dword ptr [rax+CN_ROLE],EA_SEEN
    mov ecx,[rip+ea_seen]
    lea rdx,[rip+ea_symbols]
    mov [rdx+rcx*8],rax
    inc dword ptr [rip+ea_seen]
    ret

.Lea_reference:
    test dword ptr [rax+CN_ROLE],EA_JUMP
    jnz .Lca_bad
    cmp dword ptr [rax+CN_LEN],5
    jb 1f
    mov rcx,[rax+CN_PTR]
    cmp dword ptr [rcx],0x65734c2e
    jne 1f
    cmp byte ptr [rcx+4],99
    je .Lca_ret
1:  or dword ptr [rax+CN_ROLE],EA_REF
    jmp .Lea_touch

# RAX name, EDX section offset, ESI width, R8D relocation, RCX addend.
.Lea_fix:
    mov edi,[rip+ca_nrel]
    cmp edi,CA_MAX_REFS
    jae .Lca_full
    imul edi,edi,24
    lea r9,[rip+ca_refs]
    add rdi,r9
    mov [rdi+CF_NAME],rax
    mov [rdi+CF_OFFSET],edx
    mov [rdi+CF_KIND],r8w
    mov [rdi+CF_WIDTH],si
    mov [rdi+CF_ADD],rcx
    inc dword ptr [rip+ca_nrel]
    inc dword ptr [r14+ES_FIXES]
    test r8d,r8d
    jz .Lca_ret
    inc dword ptr [r14+ES_COUNT]
    jmp .Lea_reference

.Lea_finalize:
    lea rsi,[rip+ea_symtab]
    mov edx,7
    call .Lca_intern
    call .Lea_new
    mov dword ptr [r14+ES_KIND],2
    mov dword ptr [r14+ES_ALIGN],8
    mov dword ptr [r14+ES_ENT],24
    lea r14,[rip+ca_sec+3*64]
.Lea_resolve:
    mov ebx,[r14+ES_FIXES]
    test ebx,ebx
    jz .Lea_resolved
    imul eax,[r14+ES_FIRST],24
    lea r12,[rip+ca_refs]
    add r12,rax
    mov eax,[r14+ES_RAW]
    lea r13,[rip+ca_raw]
    add r13,rax
.Lea_fixup:
    mov r8,[r12+CF_NAME]
    mov edx,[r12+CF_OFFSET]
    movzx ecx,word ptr [r12+CF_WIDTH]
    lea edi,[rdx+rcx]
    cmp edi,[r14+ES_SIZE]
    ja .Lca_bad
    cmp word ptr [r12+CF_KIND],0
    jne .Lea_relocation
    # Local control flow uses the actual position, not the label's suffix.
    test dword ptr [r8+CN_ROLE],EA_JUMP
    jz .Lca_bad
    mov esi,[r8+CN_SECTION]
    cmp esi,[r14+ES_ID]
    jne .Lca_bad
    mov esi,[r8+CN_VALUE]
    cmp esi,[r14+ES_SIZE]
    jae .Lca_bad
    sub rsi,rdi
    add rsi,[r12+CF_ADD]
    jo .Lca_bad
    cmp ecx,4
    je 1f
    cmp ecx,1
    jne .Lca_bad
    movsx rax,sil
    cmp rax,rsi
    jne .Lca_bad
    mov [r13+rdx],sil
    jmp .Lea_next_fix
1:  movsxd rax,esi
    cmp rax,rsi
    jne .Lca_bad
    mov [r13+rdx],esi
    jmp .Lea_next_fix

# Non-mergeable local definitions use STT_SECTION plus an addend. References
# to global definitions, external names and mergeable literals keep names.
.Lea_relocation:
    mov eax,[r8+CN_ROLE]
    test eax,EA_SEEN
    jz .Lca_bad
    test eax,EA_SECTION
    jnz .Lea_need_section
    test eax,EA_DEF
    jz .Lea_next_fix
    test al,16
    jnz .Lea_next_fix
    mov esi,[r8+CN_SECTION]
    ea_by_id r9,rsi
    test dword ptr [r9+ES_FLAGS],0x10
    jnz .Lea_next_fix
    mov eax,[r8+CN_VALUE]
    add [r12+CF_ADD],rax
    jo .Lca_bad
    mov r8,[r9+ES_START]
    test r8,r8
    jz .Lca_bad
    mov [r12+CF_NAME],r8
.Lea_need_section:
    or dword ptr [r8+CN_ROLE],EA_NEEDED
.Lea_next_fix:
    add r12,24
    dec ebx
    jnz .Lea_fixup
.Lea_resolved:
    mov eax,[r14+ES_ID]
    inc eax
    add r14,64
    cmp eax,[rip+ca_sections]
    jb .Lea_resolve

    # Symbol zero is null and the STT_FILE symbol follows it.
    mov dword ptr [rip+ca_symbols],2
    xor ebp,ebp
    lea r15,[rip+ea_symbols]
.Lea_number_pass:
    xor ebx,ebx
.Lea_number:
    cmp ebx,[rip+ea_seen]
    jae .Lea_pass_end
    mov r8,[r15+rbx*8]
    inc ebx
    mov eax,[r8+CN_ROLE]
    test eax,EA_SECTION
    jz 1f
    test eax,EA_NEEDED
    jz .Lea_number
    jmp .Lea_assign
1:  test ebp,ebp
    jnz .Lea_assign
    test eax,EA_DEF
    jnz 2f
    test eax,EA_TYPED|16
    jnz .Lca_bad
    test eax,EA_REF
    jz .Lca_bad
    or dword ptr [r8+CN_ROLE],16
    jmp .Lea_assign
2:  test eax,EA_TYPED
    jz .Lea_assign
    test eax,EA_SIZED
    jz .Lca_bad
    lea rdi,[rip+ca_name]
    mov rdx,r8
    sub rdx,rdi
    shr rdx,3
    lea rdi,[rip+ea_sizes]
    mov edx,[rdi+rdx]
    add edx,[r8+CN_VALUE]
    mov ecx,[r8+CN_SECTION]
    ea_by_id r9,rcx
    cmp edx,[r9+ES_SIZE]
    ja .Lca_bad
    test dword ptr [r9+ES_FLAGS],0x10
    jnz .Lea_assign
    cmp edx,[r9+ES_SIZE]
    jne .Lca_bad
.Lea_assign:
    mov eax,[r8+CN_ROLE]
    and eax,16
    cmp eax,ebp
    jne .Lea_number
    mov eax,[rip+ca_symbols]
    mov [r8+CN_SYM],eax
    inc dword ptr [rip+ca_symbols]
    test dword ptr [r8+CN_ROLE],EA_SECTION
    jnz .Lea_number
    mov rax,r8
    call .Lea_string
    jmp .Lea_number
.Lea_pass_end:
    test ebp,ebp
    jnz .Lea_signature
    mov eax,[rip+ca_symbols]
    mov [rip+ea_locals],eax
    mov ebp,16
    jmp .Lea_number_pass

# The address-significance table contains ULEB128 symbol indices.
.Lea_signature:
    mov eax,[rip+ca_sections]
    sub eax,2
    ea_by_id r14,rax
    mov ecx,[rip+ca_raw_used]
    lea rdi,[rip+ca_raw]
    add rdi,rcx
    lea r15,[rip+ca_sig]
    xor ebx,ebx
1:  cmp ebx,[rip+ca_nsig]
    jae .Lea_layout
    mov rax,[r15+rbx*8]
    mov eax,[rax+CN_SYM]
    test eax,eax
    jz .Lca_bad
2:  cmp dword ptr [rip+ca_raw_used],CA_MAX_RAW
    jae .Lca_full
    mov edx,eax
    and dl,127
    shr eax,7
    jz 3f
    or dl,128
3:  mov [rdi],dl
    inc rdi
    inc dword ptr [rip+ca_raw_used]
    inc dword ptr [r14+ES_SIZE]
    test eax,eax
    jnz 2b
    inc ebx
    jmp 1b
