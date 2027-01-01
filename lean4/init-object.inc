# SPDX-License-Identifier: Apache-2.0
# COFF .data carries a private one-byte flag. Its single reference is
# REL32, as are the calls. ELF uses PC32 for the flag, PLT32 for calls.
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.Lcoff_header:
    .short 0x8664,4
    .long 0,0,0
    .short 0,0
    .ascii ".text\0\0\0"
    .long 0,0,0,240,0,0
    .short 0,0
    .long 0x60500020
    .ascii ".data\0\0\0"
    .long 0,0,1,180,0,0
    .short 0,0
    .long 0xc0100040
    .ascii ".xdata\0\0"
    .long 0,0,8,184,0,0
    .short 0,0
    .long 0x40300040
    .ascii ".pdata\0\0"
    .long 0,0,12,192,204,0
    .short 3,0
    .long 0x40300040
    .long 0
    # Version 1, four-byte prologue, one UWOP_ALLOC_SMALL for 40.
    .byte 1,4,1,0,4,0x42,0,0
    .long 0,0,0
    .long 0,0
    .short 3
    .long 4,0
    .short 3
    .long 8,2
    .short 3
    .zero 6
.if .-.Lcoff_header != 240
.error "invalid COFF header"
.endif
.Lcoff_local:
    .long 0,4,0
    .short 1,0x20
    .byte 2,0
    .ascii ".data\0\0\0"
    .long 0
    .short 2,0
    .byte 3,0
    .ascii ".xdata\0\0"
    .long 0
    .short 3,0
    .byte 3,0
.Lelf_header:
    .byte 127,69,76,70,2,1,1,0
    .quad 0
    .short 1,62
    .long 1
    .quad 0,0,64
    .long 0
    .short 64,0,0,64,8,6
    .zero 64
    .long .Le_text-.Lshstr,1
    .quad 6,0,672,0
    .long 0,0
    .quad 16,0
    .long .Le_data-.Lshstr,1
    .quad 3,0,576,1
    .long 0,0
    .quad 1,0
    .long .Le_rela-.Lshstr,4
    .quad 64,0,0,0
    .long 4,1
    .quad 8,24
    .long .Le_sym-.Lshstr,2
    .quad 0,0,0,0
    .long 5,2
    .quad 8,24
    .long .Le_str-.Lshstr,3
    .quad 0,0,0,0
    .long 0,0
    .quad 1,0
    .long .Le_shstr-.Lshstr,3
    .quad 0,0,577,.Lshend-.Lshstr
    .long 0,0
    .quad 1,0
    .long .Le_note-.Lshstr,1
    .quad 0,0,576,0
    .long 0,0
    .quad 1,0
    .byte 0
.Lshstr:   .byte 0
.Le_text:  .asciz ".text"
.Le_data:  .asciz ".data"
.Le_rela:  .asciz ".rela.text"
.Le_sym:   .asciz ".symtab"
.Le_str:   .asciz ".strtab"
.Le_shstr: .asciz ".shstrtab"
.Le_note:  .asciz ".note.GNU-stack"
.Lshend:
    .zero 672-(.-.Lelf_header)
.Lelf_local:
    .zero 24
    .long 0
    .byte 3,0
    .short 2
    .quad 0,0
    .long 4
    .byte 0x12,0
    .short 1
    .quad 0,0

.text
.Lwrite_object:
    lea rbx, [rip+object]
    mov rdi, rbx
    mov r8d, [rip+code_size]
    mov r9d, [rip+num_relocs]
    mov r10d, [rip+num_symbols]
    mov r11d, [rip+pool_length]
    lea rbp, [rip+name_offsets]
    cmp dword ptr [rip+target], 0
    jne .Lelf_output
    lea rsi, [rip+.Lcoff_header]
    mov ecx, 240
    rep movsb
    mov [rbx+12], r10d
    mov [rbx+36], r8d
    lea eax, [r8+240]
    mov [rbx+44], eax
    mov [rbx+52], r9w
    mov [rbx+196], r8d
    lea rsi, [rip+code]
    mov ecx, r8d
    rep movsb
    lea rsi, [rip+rels]
    mov ecx, r9d
1:  movsq
    mov ax, 4
    stosw
    dec ecx
    jnz 1b
    mov eax, edi
    sub eax, ebx
    mov [rbx+8], eax
    lea rsi, [rip+.Lcoff_local]
    mov ecx, 54
    rep movsb
    mov ecx, 3
2:  xor eax, eax
    stosd
    mov eax, [rbp+rcx*4]
    stosd
    xor eax, eax
    stosd
    mov eax, 0x00200000
    stosd
    mov ax, 2
    stosw
    inc ecx
    cmp ecx, r10d
    jb 2b
    mov [rip+pool], r11d
    jmp .Lstrings

.Lelf_output:
    lea rsi, [rip+.Lelf_header]
    mov ecx, 672
    rep movsb
    mov [rbx+160], r8d
    mov [rbx+416], r11d
    lea rsi, [rip+code]
    mov ecx, r8d
    rep movsb
    mov ecx, r8d
    neg ecx
    and ecx, 7
    xor eax, eax
    rep stosb
    mov eax, edi
    sub eax, ebx
    mov [rbx+280], eax
    imul edx, r9d, 24
    mov [rbx+288], edx
    add eax, edx
    mov [rbx+344], eax
    imul edx, r10d, 24
    mov [rbx+352], edx
    add eax, edx
    mov [rbx+408], eax
    lea rsi, [rip+rels]
    mov ecx, r9d
    mov edx, 2
1:  lodsd
    stosq
    mov eax, edx
    stosd
    movsd
    mov rax, -4
    stosq
    mov edx, 4
    dec ecx
    jnz 1b
    lea rsi, [rip+.Lelf_local]
    mov ecx, 72
    rep movsb
    mov [rdi-8], r8d
    mov ecx, 3
2:  mov eax, [rbp+rcx*4]
    stosd
    mov eax, 0x12
    stosd
    xor eax, eax
    stosq
    stosq
    inc ecx
    cmp ecx, r10d
    jb 2b
    mov dword ptr [rip+pool], 0
.Lstrings:
    lea rsi, [rip+pool]
    mov ecx, r11d
    rep movsb
    sub rdi, rbx
    mov [rip+object_size], edi
    ret

# Extract external operands from the real relocation and symbol tables.
# Do not trust any reported offset or count. Other fields, instructions
# and all padding are checked by the final full-object equality test.
.Lread_object:
    mov rbx, rsi
    cmp dword ptr [rip+item_size], 240
    jb .Linvalid
    cmp word ptr [rbx], 0x8664
    jne .Lread_elf
    mov eax, [rbx+8]
    mov [rip+sym_begin], eax
    mov ecx, [rbx+12]
    cmp ecx, INIT_SYMS
    ja .Linvalid
    mov [rip+sym_length], ecx
    imul edx, ecx, 18
    add rax, rdx
    cmp eax, [rip+item_size]
    ja .Linvalid
    cmp rax, ITEM_MAX
    ja .Linvalid
    mov [rip+str_begin], eax
    movzx ebp, word ptr [rbx+52]
    mov eax, [rbx+44]
    mov [rip+rel_begin], eax
    imul edx, ebp, 10
    jmp .Lbound_table
.Lread_elf:
    cmp dword ptr [rip+item_size], 672
    jb .Linvalid
    cmp dword ptr [rbx], 0x464c457f
    jne .Linvalid
    mov dword ptr [rip+target], 1
    mov eax, [rbx+344]
    mov [rip+sym_begin], eax
    mov edx, [rbx+352]
    add rax, rdx
    lea rsi, [rbx+rax]
    cmp rsi, r13
    ja .Linvalid
    mov eax, edx
    mov ecx, 24
    xor edx, edx
    div ecx
    cmp eax, INIT_SYMS
    ja .Linvalid
    mov [rip+sym_length], eax
    mov eax, [rbx+408]
    mov [rip+str_begin], eax
    mov eax, [rbx+288]
    xor edx, edx
    div ecx
    mov ebp, eax
    mov eax, [rbx+280]
    mov [rip+rel_begin], eax
    mov edx, [rbx+288]
.Lbound_table:
    cmp ebp, 3
    jb .Linvalid
    cmp ebp, INIT_MAX*2+4
    ja .Linvalid
    mov [rip+rel_length], ebp
    add rax, rdx
    lea rsi, [rbx+rax]
    cmp rsi, r13
    ja .Linvalid
    mov eax, [rip+str_begin]
    lea rsi, [rbx+rax+4]
    cmp rsi, r13
    jae .Linvalid
    call .Lname
    cmp byte ptr [rsi], 0
    jne .Linvalid
    # Guard, optional runtime starter, pairs of dependency and release,
    # then the heartbeat and allocation for the success constructor.
    mov ebp, 1
    test byte ptr [rip+rel_length], 1
    jnz .Lread_dep
    call .Loperand
    call .Lboot
    jz .Linvalid
    inc ebp
.Lread_dep:
    lea eax, [rbp+2]
    cmp eax, [rip+rel_length]
    je .Lcheck_phase
    ja .Linvalid
    call .Loperand
    call .Ldep
    cmp byte ptr [rsi], 0
    jne .Linvalid
    add ebp, 2
    jmp .Lread_dep
.Loperand:
    mov edx, [rip+rel_begin]
    add rdx, rbx
    mov esi, [rip+sym_begin]
    add rsi, rbx
    cmp dword ptr [rip+target], 0
    jne 1f
    imul eax, ebp, 10
    mov eax, [rdx+rax+4]
    cmp eax, [rip+sym_length]
    jae .Linvalid
    imul eax, eax, 18
    mov eax, [rsi+rax+4]
    jmp 2f
1:  imul eax, ebp, 24
    mov eax, [rdx+rax+12]
    cmp eax, [rip+sym_length]
    jae .Linvalid
    imul eax, eax, 24
    mov eax, [rsi+rax]
2:  mov edx, [rip+str_begin]
    add rax, rdx
    lea rsi, [rbx+rax]
    cmp rsi, r13
    jae .Linvalid
    ret
