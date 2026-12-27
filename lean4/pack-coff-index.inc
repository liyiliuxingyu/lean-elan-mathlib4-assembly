# SPDX-License-Identifier: Apache-2.0
# COFF archives for the pinned Elan build. Reconstruct all link directories
# from the completed object symbol tables. The GNU index uses big endian
# offsets. A COFF second linker member uses little endian, sorted names and
# 1-based 16-bit member numbers. No original index bytes are required.
.equ EP_MAX_SYMS,2048
.bss
.balign 16
ep_sorted:   .skip EP_MAX_SYMS*16     # name pointer, 1-based member number

.text
.Lep_index:
    mov ebx,[rip+pk_symbols]
    cmp ebx,EP_MAX_SYMS
    ja .Lpk_full
    cmp dword ptr [rip+pk_members],0
    je .Lep_bad
    mov r14,[rip+pk_base]
    lea r15,[r14+PK_PREFIX]
    mov ecx,[rip+pk_names]
    lea r13d,[rcx+rbx*4+4]            # unpadded first payload length
    xor r12d,r12d
    cmp dword ptr [rip+ep_kind],EP_STD
    je .Lep_ms_size
    lea ebp,[r13+69]
    and ebp,-2
    cmp dword ptr [rip+ep_kind],EP_IMPORT
    jne .Lep_size
    mov r12d,[rip+ep_long_size]
    lea ebp,[rbp+r12+61]
    and ebp,-2
    jmp .Lep_size
.Lep_ms_size:
    inc r13d
    and r13d,-2
    mov eax,[rip+pk_members]
    lea r12d,[rcx+rbx*2+9]
    lea r12d,[r12+rax*4]
    and r12d,-2
    lea ebp,[r13+r12+128]
.Lep_size:
    # Keep the two source tables below the prefix used by this output.
    lea eax,[rcx+rbp+PK_OFFSETS]
    cmp eax,PK_PREFIX
    ja .Lpk_full
    mov rdi,r15
    sub rdi,rbp
    mov [rip+pk_archive],rdi
    mov eax,[rip+pk_body]
    add rax,rbp
    mov [rip+pk_bytes],rax
    mov rax,[rip+pk_magic]
    stosq
    mov eax,r13d
    call .Lep_header
    mov eax,ebx
    bswap eax
    stosd
    xor ecx,ecx
1:  cmp ecx,ebx                        # 29 Rust crates have an empty index
    je 2f
    mov eax,[r14+rcx*4]
    add eax,ebp
    bswap eax
    stosd
    inc ecx
    jmp 1b
2:  lea rsi,[r14+PK_OFFSETS]
    mov ecx,[rip+pk_names]
    rep movsb
    cmp dword ptr [rip+ep_kind],EP_STD
    je .Lep_second
    test r13d,1
    jz 3f
    mov al,10                         # GNU pad is outside the declared size
    stosb
3:  cmp dword ptr [rip+ep_kind],EP_IMPORT
    jne .Lep_end
    mov eax,r12d
    call .Lep_header
    mov byte ptr [rdi-59],47           # "//"
    lea rsi,[rip+ep_long]
    mov ecx,r12d
    rep movsb
    test r12d,1
    jz .Lep_end
    mov al,10
    stosb
    jmp .Lep_end

.Lep_second:
    call .Lep_ms_pad
    mov eax,r12d
    call .Lep_header
    mov eax,[rip+pk_members]
    stosd
    lea rsi,[rip+ep_positions]
    mov ecx,eax
1:  lodsd
    add eax,ebp
    stosd
    dec ecx
    jnz 1b
    mov eax,ebx
    stosd

    # Sort (name pointer, member number) records, not the COFF members.
    # The pinned libraries have at most 823 distinct exports each. Keep
    # member numbers attached even when every member is named "module.o".
    mov r12,rdi
    lea r8,[rip+ep_sorted]
    lea rsi,[r14+PK_OFFSETS]
    xor ecx,ecx
    xor r9d,r9d
    lea r13,[rip+ep_positions]
.Lep_name:
    cmp ecx,ebx
    je .Lep_sorted
    mov eax,[r14+rcx*4]
1:  cmp r9d,[rip+pk_members]
    jae .Lep_bad
    cmp [r13+r9*4],eax
    je 2f
    inc r9d
    jmp 1b
2:  mov edi,ecx
    shl edi,4
    add rdi,r8
.Lep_insert:
    cmp rdi,r8
    je .Lep_put
    mov rax,[rdi-16]
    xor edx,edx
1:  mov r10b,[rax+rdx]
    cmp r10b,[rsi+rdx]
    jb .Lep_put
    ja 2f
    test r10b,r10b
    jz .Lep_bad                        # duplicates outside pinned profile
    inc edx
    jmp 1b
2:  mov [rdi],rax
    mov rax,[rdi-8]
    mov [rdi+8],rax
    sub rdi,16
    jmp .Lep_insert
.Lep_put:
    mov [rdi],rsi
    lea eax,[r9+1]
    mov [rdi+8],rax
1:  lodsb                              # .Lpk_add_name appended a NUL
    test al,al
    jnz 1b
    inc ecx
    jmp .Lep_name

.Lep_sorted:
    lea rax,[r14+PK_OFFSETS]
    sub rsi,rax
    cmp esi,[rip+pk_names]
    jne .Lep_bad
    mov rdi,r12
    mov edx,ebx
    shl edx,4
    add rdx,r8
    mov rcx,r8
1:  cmp rcx,rdx
    je 2f
    mov ax,[rcx+8]
    stosw
    add rcx,16
    jmp 1b
2:  cmp r8,rdx
    je 4f
    mov rsi,[r8]
3:  lodsb
    stosb
    test al,al
    jnz 3b
    add r8,16
    jmp 2b
4:  call .Lep_ms_pad
.Lep_end:
    cmp rdi,r15
    jne .Lep_bad
    ret

# Both COFF directories include the optional zero padding in their sizes.
.Lep_ms_pad:
    test byte ptr [rip+pk_names],1
    jz 1f
    xor eax,eax
    stosb
1:  ret

# RDI at the header, EAX payload size. Return RDI just past the header.
.Lep_header:
    push rax
    lea rsi,[rip+pk_member_header]
    cmp dword ptr [rip+ep_kind],EP_STD
    jne 1f
    lea rsi,[rip+pk_index_header]
1:  mov ecx,60
    rep movsb
    mov byte ptr [rdi-60],47
    pop rax
    push rdi
    sub rdi,12
    call .Lpk_decimal
    pop rdi
    ret
