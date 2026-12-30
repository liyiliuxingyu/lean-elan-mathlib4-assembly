# SPDX-License-Identifier: Apache-2.0
# Binary order is all canonical constants followed by all theorem records.
.Lresults:
.ifdef WIN64
    mov r15, [rip+out_base]
.else
    lea r15, [rip+out_text]
.endif
    mov r12, [rip+records]
    mov r13, [rip+strings]
    mov r14, [rip+masks]
    mov eax, [rip+mode]
    cmp eax, ROUTES
    je .Ltrace
    cmp eax, TABLE
    jae .Ltext
    mov esi, [rip+total]
    shl esi, 4
    test eax, eax
    jz .Lhash
    mov edx, esi
    mov rsi, r14
    mov edi, 1
    call .Lsend
    jmp .Lsuccess
.Lhash:
    mov rdi, r14
    lea rdx, [rip+digest]
    call mathlib_sha256
    lea rsi, [rip+digest]
    lea rdi, [rip+hex]
    mov ecx, 32
1:  movzx eax, byte ptr [rsi]
    inc rsi
    mov edx, eax
    shr eax, 4
    and edx, 15
    mov al, [rdi+rax]
    mov dl, [rdi+rdx]
    mov [r15], al
    mov [r15+1], dl
    add r15, 2
    dec ecx
    jnz 1b
    mov byte ptr [r15], 10
    inc r15
    jmp .Ldone

.Ltext:
    lea rsi, [rip+head]
    call .Lappend
    mov ebp, [rip+nodes]
    cmp dword ptr [rip+mode], SHOW
    jb .Lscan
    add ebp, [rip+wanted]
    cmp ebp, [rip+total]
    jae .Lmiss
    cmp dword ptr [rip+mode], WITNESS
    je .Ltrace
    call .Lrow
    jmp .Ldone
.Lscan:
    cmp ebp, [rip+total]
    jae .Lscanned
    cmp dword ptr [rip+mode], TABLE
    je .Lmatch
    call .Llabels
    mov rsi, r8
    call .Lcontains
    je .Lmatch
    mov rsi, r9
    call .Lcontains
    jne .Lskip
.Lmatch:
    call .Lrow
    inc dword ptr [rip+found]
.Lskip:
    inc ebp
    jmp .Lscan
.Lscanned:
    cmp dword ptr [rip+mode], TABLE
    je .Ldone
    cmp dword ptr [rip+found], 0
    je .Lmiss
.Ldone:
    call .Lflush
    jmp .Lsuccess

# UTF-8 substring search. A nonempty match starts on a code point boundary
# for valid UTF-8 queries. Empty arguments have already been rejected.
.Lcontains:
    lea rdi, [rip+query]
1:  xor ecx, ecx
2:  mov al, [rdi+rcx]
    test al, al
    jz 3f
    cmp al, [rsi+rcx]
    jne 4f
    inc ecx
    jmp 2b
4:  cmp byte ptr [rsi], 0
    je 5f
    inc rsi
    jmp 1b
5:  mov eax, 1
    test eax, eax
3:  ret

.Llabels:
    mov eax, ebp
    shl eax, 4
    mov r8d, [r12+rax+8]
    add r8, r13
    mov eax, [r12+rax+12]
    shl eax, 4
    mov r9d, [r12+rax+8]
    add r9, r13
    ret
.Laxis:
    lea rax, [rip+ax_ids]
    mov edx, [rax+r10*4]
    mov eax, edx
    shl eax, 4
    mov esi, [r12+rax+8]
    add rsi, r13
    ret

# At most 130 labels of 4095 bytes and 160 punctuation/digit bytes.
# Each record starts with under BUFFER/4 bytes already buffered.
.Lrow:
    mov eax, ebp
    sub eax, [rip+nodes]
    call .Ldecimal
    call .Ltab
    call .Llabels
    mov rsi, r8
    call .Lappend
    call .Ltab
    mov rsi, r9
    call .Lappend
    call .Ltab
    mov ebx, ebp
    shl ebx, 4
    xor r10d, r10d
    xor r11d, r11d
1:  cmp r10d, [rip+nax]
    jae .Lnewline
    bt qword ptr [r14+rbx], r10
    jnc 3f
    test r11d, r11d
    jz 2f
    mov byte ptr [r15], ','
    inc r15
2:  inc r11d
    call .Laxis
    call .Lappend
3:  inc r10d
    jmp 1b

# Run breadth-first search only for a single path request. After Tarjan
# every index is -1. Reuse the index fields as predecessors, and the frame
# array as a FIFO. References always point to canonical vertices.
.Ltrace:
    xor r10d, r10d
1:  cmp r10d, [rip+nax]
    jae .Lmiss
    call .Laxis
    lea rdi, [rip+query]
    call .Lequal
    je 2f
    inc r10d
    jmp 1b
2:  cmp dword ptr [rip+mode], ROUTES
    je .Lroutes
    mov eax, ebp
    shl eax, 4
    bt qword ptr [r14+rax], r10
    jnc .Lmiss
    mov ebx, edx                       # destination axiom
    mov r8, [rip+dfs_data]
    mov r9, [rip+frames]
    mov r10, [rip+refs]
    mov [r8+rbp*8], ebp
    mov [r9], ebp
    xor r11d, r11d                     # next item
    mov ecx, 1                         # queue length
.Ldequeue:
    cmp r11d, ecx
    jae .Lbad
    mov edi, [r9+r11*4]
    inc r11d
    cmp edi, ebx
    je .Lreconstruct
    mov eax, edi
    shl eax, 4
    mov esi, [r12+rax]
    mov edx, [r12+rax+4]
.Lenqueue:
    cmp esi, edx
    jae .Ldequeue
    mov eax, [r10+rsi*4]
    inc esi
    cmp dword ptr [r8+rax*8], -1
    jne .Lenqueue
    mov [r8+rax*8], edi
    mov [r9+rcx*4], eax
    inc ecx
    jmp .Lenqueue
.Lreconstruct:
    xor ecx, ecx
1:  mov [r9+rcx*4], edi
    inc ecx
    cmp edi, ebp
    je 2f
    mov edi, [r8+rdi*8]
    jmp 1b
2:  mov ebx, ecx
    push rbx
    call .Lrow
    pop rbx
    lea rsi, [rip+trace]
    call .Lappend
    xor ebp, ebp
.Lstep:
    mov eax, ebp
    call .Ldecimal
    call .Ltab
    dec ebx
    mov rax, [rip+frames]
    mov eax, [rax+rbx*4]
    mov r8d, eax
    call .Ldecimal
    call .Ltab
    mov eax, r8d
    shl eax, 4
    mov edx, [r12+rax+12]
    cmp r8d, [rip+nodes]
    jb 1f
    mov eax, edx
    shl eax, 4
    mov dl, 's'
1:  mov [r15], dl
    inc r15
    call .Ltab
    mov esi, [r12+rax+8]
    add rsi, r13
    call .Lappend
    call .Lnewline
    inc ebp
    test ebx, ebx
    jnz .Lstep
    jmp .Ldone

.Ldecimal:
    xor ecx, ecx
    mov edi, 10
1:  xor edx, edx
    div edi
    add edx, 48
    push rdx
    inc ecx
    test eax, eax
    jnz 1b
2:  pop rdx
    mov [r15], dl
    inc r15
    dec ecx
    jnz 2b
    ret
.Lappend:
    lodsb
    test al, al
    jz 1f
    mov [r15], al
    inc r15
    jmp .Lappend
1:  ret
.Ltab:
    mov byte ptr [r15], 9
    inc r15
    ret
.Lnewline:
    mov byte ptr [r15], 10
    inc r15
    lea rax, [rip+out_text+BUFFER/4]
    cmp r15, rax
    jae .Lflush
    ret
.Lflush:
    lea rsi, [rip+out_text]
    mov rdx, r15
    sub rdx, rsi
    mov r15, rsi
    mov edi, 1
    jmp .Lsend
