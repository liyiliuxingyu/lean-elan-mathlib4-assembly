# SPDX-License-Identifier: Apache-2.0
# L4AX01 header followed by 16-byte records, direct IDs and NUL strings.
# Each declaration has its own range. A theorem row may reuse the exact
# range of its named declaration, or supply a separate body.
.Lvalidate:
    mov rax, 0x0a0d31305841344c
    cmp [r12], rax
    jne .Lbad
    mov edx, [r12+8]
    test edx, edx
    jz .Lbad
    cmp edx, MAX_ROWS
    ja .Lsize
    mov [rip+nodes], edx
    mov eax, [r12+12]
    cmp eax, MAX_ROWS
    ja .Lsize
    add eax, edx
    cmp eax, MAX_ROWS
    ja .Lsize
    mov [rip+total], eax
    mov r14d, eax
    mov edx, [r12+16]
    cmp edx, MAX_EDGES
    ja .Lsize
    mov ecx, [r12+20]
    cmp ecx, MAX_LABELS
    ja .Lsize
    shl eax, 4
    lea r13, [r12+24]
    mov [rip+records], r13
    lea rdi, [r13+rax]
    mov [rip+refs], rdi
    lea rdi, [rdi+rdx*4]
    mov [rip+strings], rdi
    sub rdi, r12
    add rdi, rcx
    cmp rdi, [rip+bytes]
    jne .Lbad

    # Per vertex: mask 16, index/lowlink 8, DFS frame 8, stack slot 4.
    imul esi, r14d, 36
    call .Lallocate
    mov [rip+masks], rax
    lea rax, [rax+r14*8]
    lea rax, [rax+r14*8]
    mov [rip+dfs_data], rax
    lea rax, [rax+r14*8]
    mov [rip+frames], rax
    lea rax, [rax+r14*8]
    mov [rip+active], rax

    xor r8d, r8d                        # next unused direct ID
    xor r9d, r9d                        # next label byte
    xor r10d, r10d                      # current row
    mov r11, r13
    mov r15, [rip+strings]
.Lrecord:
    cmp [r11+8], r9d
    jne .Lbad
    mov eax, [r11+12]
    cmp r10d, [r12+8]
    jae .Lstatement
    cmp eax, 255
    ja .Lbad
    lea rdi, [rip+types]
    mov ecx, 8
    repne scasb
    jne .Lbad
    jmp .Lnext_range
.Lstatement:
    cmp eax, [r12+8]
    jae .Lbad
    shl eax, 4
    cmp dword ptr [r13+rax+12], 't'
    jne .Lbad
    mov rdx, [r13+rax]
    cmp rdx, [r11]
    je .Llabel
.Lnext_range:
    cmp r8d, [r11]
    jne .Lbad
    mov r8d, [r11+4]
    cmp r8d, [r11]
    jb .Lbad
    cmp r8d, [r12+16]
    ja .Lbad
.Llabel:
    mov ebx, r9d
.Lcharacter:
    cmp r9d, [r12+20]
    jae .Lbad
    movzx eax, byte ptr [r15+r9]
    inc r9d
    test al, al
    jz .Lend_name
    cmp al, 32
    jb .Lbad
    cmp al, 127
    je .Lbad
    jb .Lcharacter
    # UTF-8: reject overlong sequences, surrogate halves and > U+10FFFF.
    cmp al, 0xc2
    jb .Lbad
    cmp al, 0xf4
    ja .Lbad
    mov ecx, 1
    cmp al, 0xe0
    jb .Lcontinuation
    inc ecx
    cmp al, 0xf0
    jb 1f
    inc ecx
1:  cmp r9d, [r12+20]
    jae .Lbad
    mov dl, [r15+r9]
    cmp al, 0xe0
    jne 2f
    cmp dl, 0xa0
    jb .Lbad
2:  cmp al, 0xed
    jne 3f
    cmp dl, 0xa0
    jae .Lbad
3:  cmp al, 0xf0
    jne 4f
    cmp dl, 0x90
    jb .Lbad
4:  cmp al, 0xf4
    jne .Lcontinuation
    cmp dl, 0x90
    jae .Lbad
.Lcontinuation:
    cmp r9d, [r12+20]
    jae .Lbad
    mov al, [r15+r9]
    and al, 0xc0
    cmp al, 0x80
    jne .Lbad
    inc r9d
    dec ecx
    jnz .Lcontinuation
    jmp .Lcharacter
.Lend_name:
    mov ecx, r9d
    sub ecx, ebx
    cmp ecx, 2
    jb .Lbad
    cmp ecx, NAME_CAP
    ja .Lsize
    cmp r10d, [r12+8]
    jae .Lnext_record
    cmp dword ptr [r11+12], 'a'
    jne .Lnext_record
    lea rdi, [r15+rbx]
    mov al, ','
    repne scasb
    je .Lbad
    mov ecx, [rip+nax]
    cmp ecx, 128
    jae .Lsize
    lea rbp, [rip+ax_ids]
    xor edx, edx
1:  cmp edx, ecx
    jae 2f
    mov eax, [rbp+rdx*4]
    shl eax, 4
    mov eax, [r13+rax+8]
    lea rdi, [r15+rax]
    lea rsi, [r15+rbx]
    call .Lequal
    je .Lbad
    inc edx
    jmp 1b
2:  mov [rbp+rcx*4], r10d
    inc dword ptr [rip+nax]
    mov eax, r10d
    shl eax, 4
    add rax, [rip+masks]
    bts qword ptr [rax], rcx             # RCX may address the high word
.Lnext_record:
    add r11, 16
    inc r10d
    cmp r10d, r14d
    jb .Lrecord
    cmp r9d, [r12+20]
    jne .Lbad
    cmp r8d, [r12+16]
    jne .Lbad
    mov rsi, [rip+refs]
    mov edx, [r12+8]
    test r8d, r8d
    jz 2f
1:  lodsd
    cmp eax, edx
    jae .Lbad
    dec r8d
    jnz 1b
2:  ret

# Iterative Tarjan traversal. Index 0 means new, -1 means finalized.
# Each frame stores a vertex and the first edge not yet visited. Live
# back-edges lower lowlink. A returning child always contributes its mask.
# At an SCC root all outgoing contributions have reached the root; copy the
# same union to each member before consuming a later edge to that SCC.
.Lcollect:
    mov r8, [rip+records]
    mov r9, [rip+refs]
    mov r10, [rip+masks]
    mov r11, [rip+dfs_data]
    mov r12, [rip+frames]
    mov r13, [rip+active]
    xor ebx, ebx                        # clock
    xor ebp, ebp                        # next start vertex
    xor r14d, r14d                      # live frame count
    xor r15d, r15d                      # active SCC stack height
.Lroot:
    cmp dword ptr [r11+rbp*8], 0
    jne .Ladvance
    mov eax, ebp
.Ldiscover:
    inc ebx
    mov [r11+rax*8], ebx
    mov [r11+rax*8+4], ebx
    mov [r13+r15*4], eax
    inc r15d
    mov [r12+r14*8], eax
    shl eax, 4
    mov edx, [r8+rax]
    mov [r12+r14*8+4], edx
    inc r14d
.Lvisit:
    mov edi, [r12+r14*8-8]
    mov edx, [r12+r14*8-4]
    mov esi, edi
    shl esi, 4
    cmp edx, [r8+rsi+4]
    jae .Lunwind
    inc dword ptr [r12+r14*8-4]
    mov eax, [r9+rdx*4]
    mov ecx, [r11+rax*8]
    test ecx, ecx
    jz .Ldiscover
    cmp ecx, -1
    je .Lknown
    cmp ecx, [r11+rdi*8+4]
    jae .Lvisit
    mov [r11+rdi*8+4], ecx
    jmp .Lvisit
.Lknown:
    shl eax, 4
    movdqu xmm0, [r10+rax]
    por xmm0, [r10+rsi]
    movdqu [r10+rsi], xmm0
    jmp .Lvisit
.Lunwind:
    mov ecx, [r11+rdi*8+4]
    movdqu xmm0, [r10+rsi]
    cmp ecx, [r11+rdi*8]
    jne .Lreturn_frame
.Lfinish_scc:
    dec r15d
    mov eax, [r13+r15*4]
    mov dword ptr [r11+rax*8], -1
    mov edx, eax
    shl edx, 4
    movdqu [r10+rdx], xmm0
    cmp eax, edi
    jne .Lfinish_scc
.Lreturn_frame:
    dec r14d
    jz .Ladvance
    mov eax, [r12+r14*8-8]
    cmp ecx, [r11+rax*8+4]
    jae 1f
    mov [r11+rax*8+4], ecx
1:  shl eax, 4
    por xmm0, [r10+rax]
    movdqu [r10+rax], xmm0
    jmp .Lvisit
.Ladvance:
    inc ebp
    cmp ebp, [rip+total]
    jb .Lroot
    ret
