# SPDX-License-Identifier: Apache-2.0
# Native application objects with two PC-relative references.
# Definitions identify the second operand as either a call or an address. GNU-compatible relocations and
# per-function Windows unwind metadata.
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.Lcoff:
    .short 0x8664,3
    .long 0,0,3
    .short 0,0
    .ascii ".text\0\0\0"
    .long 0,0,0,140,0,0
    .short 0,0
    .long 0x60500020
    .ascii ".xdata\0\0"
    .long 0,0,8,0,0,0
    .short 0,0
    .long 0x40300040
    .ascii ".pdata\0\0"
    .long 0,0,12,0,0,0
    .short 3,0
    .long 0x40300040
.Lwin_tables:
    # UNWIND_INFO, version 1, seven-byte sub rsp, 568.
    # UWOP_ALLOC_LARGE with an allocation of 71 units of 8 bytes.
    .byte 1,7,2,0,7,1
    .short FRAME/8
    .long 0,0,0
.Lpdata_relocations:
    .long 0,0
    .short 3
    .long 4,0
    .short 3
    .long 8,2
    .short 3
.Lxdata_symbol:
    .ascii ".xdata\0\0"
    .long 0
    .short 2,0
    .byte 3,0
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
    .quad 6,0,704,0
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
    .quad 0,0,608,.Lstrend-.Lshstrings
    .long 0,0
    .quad 1,0
    .long .Lnotes-.Lshstrings,1
    .quad 0,0,704,0
    .long 0,0
    .quad 1,0
    .zero 24
    .long 1
    .byte 0x12,0
    .short 1
    .quad 0,0
    .long 0
    .byte 0x12,0
    .short 0
    .quad 0,0
    .zero 24
.Lshstrings:  .byte 0
.Ltextstr:    .asciz ".text"
.Lrelastr:    .asciz ".rela.text"
.Lsymstr:     .asciz ".symtab"
.Lstrstr:     .asciz ".strtab"
.Lsectionstr: .asciz ".shstrtab"
.Lnotes:      .asciz ".note.GNU-stack"
.Lstrend:
    .zero 704-(.-.Lelf)
.text

# Append one bounded NUL-terminated name to the string table.
# ECX excludes the NUL. Return its offset in EAX. RDI preserved.
.Lpool:
    push rdi
    lea rdi, [rip+string_pool]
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
    mov rax, [rsi]                      # symbol/callee arrays start zeroed
    mov [rdi], rax
    jmp 2f
1:  call .Lpool
    mov [rdi+4], eax
2:  mov word ptr [rdi+14], 0x20
    mov byte ptr [rdi+16], 2
    add rdi, 18
    ret

.Lwrite_object:
    lea rbx, [rip+object]
    mov rdi, rbx
    mov edx, [rip+code_size]
    mov ebp, 2
    lea r12, [rip+fixups]
    cmp dword ptr [rip+target], 0
    jne .Lwrite_elf
    lea rsi, [rip+.Lcoff]
    mov ecx, 140
    rep movsb
    mov [rbx+36], edx
    lea eax, [rdx+140]
    mov [rbx+80], eax
    add eax, 8
    mov [rbx+120], eax
    add eax, 12
    mov [rbx+44], eax
    mov [rbx+52], bp
    imul ecx, ebp, 10
    add eax, ecx
    mov [rbx+124], eax
    add eax, 30
    mov [rbx+8], eax
    lea rsi, [rip+code]
    mov ecx, edx
    rep movsb
    mov [rdi+12], edx
    lea rsi, [rip+.Lwin_tables]
    mov ecx, 12
    rep movsb
    add rdi, 8
    mov edx, 1
    xor ecx, ecx
1:  mov eax, [r12+rcx*4]
    stosd
    mov eax, edx
    stosd
    mov ax, 4                          # IMAGE_REL_AMD64_REL32
    stosw
    mov edx, 3
    inc ecx
    cmp ecx, ebp
    jb 1b
    lea rsi, [rip+.Lpdata_relocations]
    mov ecx, 30
    rep movsb
    mov dword ptr [rip+str_size], 4
    mov word ptr [rdi+12], 1
    lea rsi, [rip+symbol]
    mov ecx, [rip+symbol_size]
    call .Lcoff_name
    lea rsi, [rip+runtime_name]
    mov ecx, [rip+runtime_size]
    call .Lcoff_name
    lea rsi, [rip+.Lxdata_symbol]
    mov ecx, 18
    rep movsb
    mov dword ptr [rbx+12], 4
    lea rsi, [rip+callee]
    mov ecx, [rip+callee_size]
    call .Lcoff_name
2:  mov ecx, [rip+str_size]
    mov [rip+string_pool], ecx
    jmp .Lcomplete
.Lwrite_elf:
    lea rsi, [rip+.Lelf]
    mov ecx, 704
    rep movsb
    mov [rbx+160], edx
    mov [rbx+552], edx
    lea rsi, [rip+code]
    mov ecx, edx
    rep movsb
    lea eax, [rdx+711]
    and eax, -8
    mov [rbx+216], eax
    lea rdi, [rbx+rax]
    imul ecx, ebp, 24
    mov [rbx+224], ecx
    add eax, ecx
    mov [rbx+344], eax
    xor ecx, ecx
    mov edx, 2
1:  mov eax, [r12+rcx*4]
    stosq
    mov eax, 4                          # R_X86_64_PLT32 for E8
    test ecx, ecx
    jz 3f
    cmp dword ptr [rip+with_target], 0
    je 3f
    mov eax, 2                          # R_X86_64_PC32 for LEA
3:
    stosd
    mov eax, edx
    stosd
    mov rax, -4
    stosq
    mov edx, 3
    inc ecx
    cmp ecx, ebp
    jb 1b
    mov dword ptr [rip+str_size], 1
    lea rsi, [rip+symbol]
    mov ecx, [rip+symbol_size]
    call .Lpool
    lea rsi, [rip+runtime_name]
    mov ecx, [rip+runtime_size]
    call .Lpool
    mov [rbx+560], eax
    mov dword ptr [rbx+288], 96
    lea rsi, [rip+callee]
    mov ecx, [rip+callee_size]
    call .Lpool
    mov [rbx+584], eax
    mov byte ptr [rbx+588], 0x12
2:  mov ecx, [rip+str_size]
    mov [rbx+352], ecx
.Lcomplete:
    lea rsi, [rip+string_pool]
    rep movsb
    sub rdi, rbx
    mov [rip+object_size], edi
    ret

# Only walk in-range portions. The complete regenerated object must
# then match every byte, including all indices, offsets and relocations.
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
    cmp dword ptr [rip+item_size], 220
    jb .Linvalid
    cmp word ptr [rbx], 0x8664
    jne .Lread_elf
    mov eax, [rbx+8]
    lea rbp, [rbx+rax]
    mov eax, [rbx+12]
    cmp eax, 4
    jne .Linvalid
    imul eax, eax, 18
    lea r12, [rbp+rax]
    cmp r12, r13
    jae .Linvalid
    mov rsi, rbp
    call .Lcoff_pointer
    call .Lsymbol
    lea rsi, [rbp+18]
    call .Lcoff_pointer
    call .Lruntime_name
    cmp dword ptr [rip+with_target], 0
    je 1f
    lea rsi, [rbp+54]
    call .Lcoff_pointer
    call .Lcallee
1:  lea rsi, [rbx+140]
    mov ecx, [rbx+36]
    jmp .Lextent
.Lread_elf:
    cmp dword ptr [rip+item_size], 732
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
    call .Lruntime_name
    cmp dword ptr [rbx+288], 96
    jne .Linvalid
    cmp dword ptr [rip+with_target], 0
    je 1f
    mov eax, [rbx+584]
    lea rsi, [r12+rax]
    cmp rsi, r13
    jae .Linvalid
    call .Lcallee
1:  lea rsi, [rbx+704]
    mov ecx, [rbx+160]
.Lextent:
    cmp ecx, 4096
    ja .Linvalid
    lea rax, [rsi+rcx]
    cmp rax, r13
    ja .Linvalid
    mov r13, rax
    ret

# Runtime targets are explicitly restricted by each frontend.
.Lruntime_name:
    call .Lid
    cmp ecx, 1
    jb .Linvalid
    cmp ecx, 63
    ja .Linvalid
    mov [rip+runtime_size], ecx
    mov rsi, rdx
    lea rdi, [rip+runtime_name]
    rep movsb
    jmp .Lverify_runtime
