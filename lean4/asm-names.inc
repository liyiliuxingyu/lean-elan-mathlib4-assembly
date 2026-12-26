# SPDX-License-Identifier: Apache-2.0
# Canonical assembly tokens. R12 is the current byte, R13 the exclusive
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
