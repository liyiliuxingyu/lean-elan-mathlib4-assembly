# SPDX-License-Identifier: Apache-2.0
# Canonical COFF assembly tokens. R12 is the current byte, R13 the exclusive
# end of the line, R14 the active section. No access requires a trailing NUL.
.Lca_prefix:
    mov rdi,r12
1:  lodsb
    test al,al
    jz 2f
    cmp rdi,r13
    jae 3f
    cmp al,[rdi]
    jne .Lca_ret
    inc rdi
    jmp 1b
2:  mov r12,rdi
    ret
3:  test al,al
.Lca_ret:
    ret

# Parse a nonempty identifier. Everything except the filename is an assembler
# symbol or section name. The LLVM producer uses only the characters below.
.Lca_token:
    mov rsi,r12
1:  cmp r12,r13
    jae 3f
    movzx eax,byte ptr [r12]
    cmp al,46
    je 2f
    cmp al,95
    je 2f
    cmp al,36
    je 2f
    cmp al,48
    jb 3f
    cmp al,57
    jbe 2f
    or al,32
    cmp al,97
    jb 3f
    cmp al,122
    ja 3f
2:  inc r12
    jmp 1b
3:  mov rdx,r12
    sub rdx,rsi

# RSI = text, RDX = length. Hash collisions always require a byte comparison.
# Returns the unique record pointer in RAX. Table load stays below one half.
.Lca_intern:
    test rdx,rdx
    jz .Lca_bad
    cmp rdx,65536
    ja .Lca_bad
    mov r8,rsi
    xor ecx,ecx
    mov eax,2166136261
1:  xor al,[rsi+rcx]
    imul eax,eax,16777619
    inc ecx
    cmp ecx,edx
    jb 1b
    mov r9d,eax
    shr eax,16
    xor r9d,eax
    lea r10,[rip+ca_hash]
    lea r11,[rip+ca_name]
2:  and r9d,CA_MAX_NAMES*2-1
    mov eax,[r10+r9*4]
    test eax,eax
    jz .Lca_new_name
    dec eax
    shl eax,5
    add rax,r11
    cmp edx,[rax+CN_LEN]
    jne 3f
    mov rsi,r8
    mov rdi,[rax+CN_PTR]
    mov ecx,edx
    repe cmpsb
    je .Lca_ret
3:  inc r9d
    jmp 2b
.Lca_new_name:
    mov eax,[rip+ca_names]
    cmp eax,CA_MAX_NAMES
    jae .Lca_full
    lea ecx,[rax+1]
    mov [rip+ca_names],ecx
    mov [r10+r9*4],ecx
    shl eax,5
    add rax,r11
    mov [rax+CN_PTR],r8
    mov [rax+CN_LEN],edx
    mov dword ptr [rax+CN_STR],0
    mov qword ptr [rax+CN_SYM],0
    mov qword ptr [rax+CN_SECTION],0
    ret

# Queue a long name only once. Local jump and section aliases are never
# inserted into the actual COFF string table.
.Lca_long_name:
    cmp dword ptr [rax+CN_LEN],8
    jbe .Lca_ret
    cmp dword ptr [rax+CN_STR],0
    jne .Lca_ret
    mov dword ptr [rax+CN_STR],-1
    mov ecx,[rip+ca_long]
    lea rdx,[rip+ca_order]
    mov [rdx+rcx*8],rax
    inc dword ptr [rip+ca_long]
    ret

# References are kept in first-use order. Later definitions remove an
# entry from the undefined-symbol list without changing that order.
.Lca_reference:
    cmp dword ptr [rax+CN_ROLE],0
    jne .Lca_ret
    mov dword ptr [rax+CN_ROLE],1
    mov ecx,[rip+ca_undef]
    lea rdx,[rip+ca_external]
    mov [rdx+rcx*8],rax
    inc dword ptr [rip+ca_undef]
    ret

# RAX name, EDX section offset, ESI width, R8D kind, RCX signed addend.
.Lca_fixup:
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
    inc dword ptr [r14+CS_REFS]
    ret

# Unsigned decimal with a signed bound for difference expressions.
.Lca_number:
    xor r8d,r8d
    jmp .Lca_decimal
.Lca_delta:
    xor eax,eax
    cmp r12,r13
    jae .Lca_ret
    xor r8d,r8d
    cmp byte ptr [r12],43
    je 1f
    cmp byte ptr [r12],45
    jne .Lca_ret
    inc r8d
1:  inc r12
.Lca_decimal:
    xor eax,eax
    mov r9d,10
    mov r10,r12
1:  cmp r12,r13
    jae 2f
    movzx ecx,byte ptr [r12]
    sub ecx,48
    cmp ecx,9
    ja 2f
    mul r9
    test rdx,rdx
    jnz .Lca_bad
    add rax,rcx
    jc .Lca_bad
    inc r12
    jmp 1b
2:  cmp r12,r10
    je .Lca_bad
    movabs rdx,0x7fffffffffffffff
    add rdx,r8
    cmp rax,rdx
    ja .Lca_bad
    test r8d,r8d
    jz .Lca_ret
    neg rax
    ret

# Stable descending order by reversed bytes permits LLVM-style suffix
# sharing. Neither pointer is decremented beyond the start of the name.
# Returns CF set if R8 sorts after R9, comparing a common suffix first.
.Lca_compare:
    mov eax,[r8+CN_LEN]
    mov edx,[r9+CN_LEN]
    mov ecx,eax
    cmp ecx,edx
    cmova ecx,edx
    mov rsi,[r8+CN_PTR]
    mov rdi,[r9+CN_PTR]
    lea rsi,[rsi+rax-1]
    lea rdi,[rdi+rdx-1]
    std
    repe cmpsb
    cld
    jne .Lca_ret
    cmp eax,edx
    ret

# Iterative merge sort. R14 returns the base of the final pointer array.
.Lca_sort:
    lea r14,[rip+ca_order]
    lea r15,[rip+ca_merge]
    mov ebp,1
.Lca_merge_pass:
    cmp ebp,[rip+ca_long]
    jae .Lca_ret
    xor ebx,ebx
.Lca_merge_block:
    mov r10d,ebx
    lea r11d,[rbx+rbp]
    cmp r11d,[rip+ca_long]
    cmova r11d,[rip+ca_long]
    mov r12d,r11d
    lea r13d,[r11+rbp]
    cmp r13d,[rip+ca_long]
    cmova r13d,[rip+ca_long]
.Lca_merge_next:
    cmp r10d,r12d
    jae .Lca_only_right
    mov r8,[r14+r10*8]
    cmp r11d,r13d
    jae .Lca_from_left
    mov r9,[r14+r11*8]
    call .Lca_compare
    jb .Lca_from_right
.Lca_from_left:
    inc r10d
    mov [r15+rbx*8],r8
    inc ebx
    jmp .Lca_merge_next
.Lca_only_right:
    cmp r11d,r13d
    jae .Lca_merged
    mov r9,[r14+r11*8]
.Lca_from_right:
    inc r11d
    mov [r15+rbx*8],r9
    inc ebx
    jmp .Lca_merge_next
.Lca_merged:
    cmp ebx,[rip+ca_long]
    jb .Lca_merge_block
    xchg r14,r15
    add ebp,ebp
    jmp .Lca_merge_pass

# The table begins with its total size. Reuse suffixes in the most recently
# written string so long section and symbol names share the same storage.
.Lca_write_strings:
    call .Lca_sort
    mov r12,[rip+ca_strings]
    mov r13,[rip+ca_dest]
    add r13,[rip+ca_capacity]
    lea r15,[r12+4]
    xor ebx,ebx
    xor ebp,ebp
1:  cmp ebx,[rip+ca_long]
    jae 4f
    mov r8,[r14+rbx*8]
    mov ecx,[r8+CN_LEN]
    cmp ebp,ecx
    jb 2f
    mov rsi,[r8+CN_PTR]
    lea rdi,[r15-1]
    sub rdi,rcx
    repe cmpsb
    je 3f
2:  mov ebp,[r8+CN_LEN]
    lea rax,[r15+rbp+1]
    cmp rax,r13
    ja .Lca_full
    mov rsi,[r8+CN_PTR]
    mov rdi,r15
    mov ecx,ebp
    rep movsb
    mov byte ptr [rdi],0
    mov r15,rax
3:  mov rax,r15
    sub rax,r12
    dec eax
    sub eax,[r8+CN_LEN]
    mov [r8+CN_STR],eax
    inc ebx
    jmp 1b
4:  mov rax,r15
    sub rax,r12
    mov [r12],eax
    ret
