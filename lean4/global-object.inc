# SPDX-License-Identifier: Apache-2.0
# One executable section. All PC-relative references have zero placeholders.
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.Lcoff:
    .short 0x8664,1
    .long 0,0,0
    .short 0,0
    .ascii ".text\0\0\0"
    .long 0,0,0,60,0,0
    .short 0,0
    .long 0x60500020
.Lelf:
    .byte 127,69,76,70,2,1,1,0
    .quad 0
    .short 1,62
    .long 1
    .quad 0,0,64
    .long 0
    .short 64,0,0,64,7,5
    .zero 64
    .long .Ltextstr-.Lshstrings,1
    .quad 6,0,ELF_TEXT,0
    .long 0,0
    .quad 16,0
    .long .Lrelastr-.Lshstrings,4
    .quad 64,0,0,0
    .long 3,1
    .quad 8,24
    .long .Lsymstr-.Lshstrings,2
    .quad 0,0,512,72
    .long 4,1
    .quad 8,24
    .long .Lstrstr-.Lshstrings,3
    .quad 0,0,0,0
    .long 0,0
    .quad 1,0
    .long .Lsectionstr-.Lshstrings,3
    .quad 0,0,656,.Lstrend-.Lshstrings
    .long 0,0
    .quad 1,0
    .long .Lnotes-.Lshstrings,1
    .quad 0,0,ELF_TEXT,0
    .long 0,0
    .quad 1,0
    .zero 24
    .long 1
    .byte 0x12,0
    .short 1
    .quad 0,0
    .zero 96
.Lshstrings:  .byte 0
.Ltextstr:    .asciz ".text"
.Lrelastr:    .asciz ".rela.text"
.Lsymstr:     .asciz ".symtab"
.Lstrstr:     .asciz ".strtab"
.Lsectionstr: .asciz ".shstrtab"
.Lnotes:      .asciz ".note.GNU-stack"
.Lstrend:
    .zero ELF_TEXT-(.-.Lelf)
.text

# Append one bounded NUL-terminated name to the string table.
# ECX excludes the NUL. Return its offset in EAX. RDI preserved.
.Lpool:
    push rdi
    lea rdi, [rip+pool_bytes]
    mov eax, [rip+str_size]
    add rdi, rax
    inc ecx
    add [rip+str_size], ecx
    rep movsb
    pop rdi
    ret
.Lcoff_name:
    cmp ecx, 8
    ja 1f
    mov rax, [rsi]
    mov [rdi], rax
    jmp 2f
1:  call .Lpool
    mov [rdi+4], eax
2:  mov byte ptr [rdi+16], 2
    add rdi, 18
    ret

# R12 indexes the ordered references. Buffers are zeroed per input.
.Lexternal:
    lea rsi, [rip+ref_data]
    imul eax, r12d, STRIDE
    add rsi, rax
    lea rax, [rip+ref_size]
    mov ecx, [rax+r12*4]
    ret
.Lwrite_object:
    lea rbx, [rip+object]
    mov rdi, rbx
    mov edx, [rip+code_size]
    mov ebp, [rip+ref_count]
    lea r8, [rip+.Lsites]
    cmp dword ptr [rip+target], 0
    jne .Lwrite_elf
    lea rsi, [rip+.Lcoff]
    mov ecx, 60
    rep movsb
    mov [rbx+36], edx
    lea eax, [rdx+60]
    mov [rbx+44], eax
    mov [rbx+52], bp
    imul ecx, ebp, 10
    add eax, ecx
    mov [rbx+8], eax
    lea eax, [rbp+1]
    mov [rbx+12], eax
    lea rsi, [rip+code]
    mov ecx, edx
    rep movsb
    xor ecx, ecx
1:  mov eax, [r8+rcx*4]
    stosd
    inc ecx
    mov eax, ecx
    stosd
    mov ax, 4                         # IMAGE_REL_AMD64_REL32
    stosw
    cmp ecx, ebp
    jb 1b
    mov dword ptr [rip+str_size], 4
    mov word ptr [rdi+12], 1
    mov word ptr [rdi+14], 32
    lea rsi, [rip+symbol]
    mov ecx, [rip+symbol_size]
    call .Lcoff_name
    xor r12d, r12d
2:  call .Lexternal
    cmp r12d, 2
    jb 3f
    mov word ptr [rdi+14], 32
3:  call .Lcoff_name
    inc r12d
    cmp r12d, ebp
    jb 2b
    mov ecx, [rip+str_size]
    mov [rip+pool_bytes], ecx
    jmp .Lcomplete

.Lwrite_elf:
    lea rsi, [rip+.Lelf]
    mov ecx, ELF_TEXT
    rep movsb
    mov [rbx+160], edx
    mov [rbx+552], edx
    lea rsi, [rip+code]
    mov ecx, edx
    rep movsb
    lea eax, [rdx+ELF_TEXT+7]
    and eax, -8
    mov [rbx+216], eax
    lea rdi, [rbx+rax]
    imul ecx, ebp, 24
    mov [rbx+224], ecx
    add eax, ecx
    mov [rbx+344], eax
    add ecx, 48
    mov [rbx+288], ecx
    xor ecx, ecx
1:  mov eax, [r8+rcx*4]
    stosq
    mov eax, 2                         # R_X86_64_PC32
    cmp ecx, 3
    jne 2f
    mov eax, 4                         # R_X86_64_PLT32 (cold jump)
2:  stosd
    lea eax, [rcx+2]
    stosd
    mov rax, -4
    stosq
    inc ecx
    cmp ecx, ebp
    jb 1b
    mov dword ptr [rip+str_size], 1
    lea rsi, [rip+symbol]
    mov ecx, [rip+symbol_size]
    call .Lpool
    lea r8, [rbx+560]
    xor r12d, r12d
3:  call .Lexternal
    call .Lpool
    mov [r8], eax
    mov byte ptr [r8+4], 0x11
    cmp r12d, 2
    jb 4f
    mov byte ptr [r8+4], 0x12
4:  add r8, 24
    inc r12d
    cmp r12d, ebp
    jb 3b
    mov ecx, [rip+str_size]
    mov [rbx+352], ecx
.Lcomplete:
    lea rsi, [rip+pool_bytes]
    rep movsb
    sub rdi, rbx
    mov [rip+object_size], edi
    ret

# Only inspect bounded fields. The driver checks every byte of the
# reconstructed object, including padding, all names and all relocations.
.Lcoff_pointer:
    cmp dword ptr [rsi], 0
    jne 1f
    mov eax, [rsi+4]
    lea rsi, [r12+rax]
    cmp rsi, r13
    jae .Linvalid
1:  ret
.Lread_object:
    mov rbx, rsi
    cmp dword ptr [rip+item_size], 16384
    ja .Linvalid
    cmp dword ptr [rip+item_size], 118
    jb .Linvalid
    cmp word ptr [rbx], 0x8664
    jne .Lread_elf
    mov eax, [rbx+8]
    lea rbp, [rbx+rax]
    mov eax, [rbx+12]
    cmp eax, 2
    je 1f
    cmp eax, 5
    jne .Linvalid
1:  imul eax, eax, 18
    lea r12, [rbp+rax]
    cmp r12, r13
    jae .Linvalid
    mov rsi, rbp
    call .Lcoff_pointer
    call .Lsymbol
    lea rsi, [rbp+18]
    call .Lcoff_pointer
    mov ecx, [rbx+36]
    mov al, [rbx+61]
    jmp .Lkind
.Lread_elf:
    cmp dword ptr [rip+item_size], ELF_TEXT+8
    jb .Linvalid
    cmp dword ptr [rbx], 0x464c457f
    jne .Linvalid
    mov dword ptr [rip+target], 1
    mov eax, [rbx+344]
    lea r12, [rbx+rax]
    lea rsi, [r12+1]
    cmp rsi, r13
    jae .Linvalid
    call .Lsymbol
    mov eax, [rbx+560]
    lea rsi, [r12+rax]
    cmp rsi, r13
    jae .Linvalid
    mov ecx, [rbx+160]
    mov al, [rbx+ELF_TEXT+1]
.Lkind:
    cmp ecx, ONCE_SIZE
    jne 1f
    mov dword ptr [rip+cell_kind], CELL_ONCE
    jmp .Lread_ref
1:  cmp ecx, 8
    jne .Linvalid
    cmp al, 0x8b
    je .Lread_ref
    cmp al, 0x8d
    jne .Linvalid
    mov dword ptr [rip+cell_kind], CELL_VALUE
    jmp .Lread_ref
