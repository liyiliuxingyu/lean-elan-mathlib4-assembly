# SPDX-License-Identifier: Apache-2.0
# Minimal relocatable x86-64 files. A leaf has a global function in .text,
# no undefined symbol and no relocation. Header templates contain no code.
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.Lcoff:
    .short 0x8664,1
    .long 0,0,1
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
    .short 64,0,0,64,6,4
    .zero 64
    .long .Ltextstr-.Lshstrings,1
    .quad 6,0,560,0
    .long 0,0
    .quad 16,0
    .long .Lsymstr-.Lshstrings,2
    .quad 0,0,448,48
    .long 3,1
    .quad 8,24
    .long .Lstrstr-.Lshstrings,3
    .quad 0,0,0,0
    .long 0,0
    .quad 1,0
    .long .Lsectionstr-.Lshstrings,3
    .quad 0,0,496,.Lstrend-.Lshstrings
    .long 0,0
    .quad 1,0
    .long .Lnotes-.Lshstrings,1
    .quad 0,0,560,0
    .long 0,0
    .quad 1,0
    .zero 24
    .long 1
    .byte 0x12,0
    .short 1
    .quad 0,0
.Lshstrings:  .byte 0
.Ltextstr:    .asciz ".text"
.Lsymstr:     .asciz ".symtab"
.Lstrstr:     .asciz ".strtab"
.Lsectionstr: .asciz ".shstrtab"
.Lnotes:      .asciz ".note.GNU-stack"
.Lstrend:
    .zero 560-(.-.Lelf)
.text
.Lwrite_object:
    lea rbx, [rip+object]
    mov rdi, rbx
    mov edx, [rip+code_size]
    mov r8d, [rip+symbol_size]
    cmp dword ptr [rip+target], 0
    jne .Lwrite_elf
    lea rsi, [rip+.Lcoff]
    mov ecx, 60
    rep movsb
    lea eax, [rdx+60]
    mov [rbx+8], eax
    mov [rbx+36], edx
    lea rsi, [rip+code]
    mov ecx, edx
    rep movsb
    # COFF symbols up to eight bytes keep the name inline.
    mov word ptr [rdi+12], 1
    mov word ptr [rdi+14], 0x20
    mov byte ptr [rdi+16], 2
    mov dword ptr [rdi+18], 4
    mov ecx, r8d
    lea rsi, [rip+symbol]
    cmp ecx, 8
    ja 1f
    mov r9, rdi
    rep movsb
    lea rdi, [r9+22]
    jmp .Lobject_end
1:  mov dword ptr [rdi+4], 4
    lea eax, [rcx+5]
    mov [rdi+18], eax
    add rdi, 22
    inc ecx
    rep movsb
    jmp .Lobject_end
.Lwrite_elf:
    lea rsi, [rip+.Lelf]
    mov ecx, 560
    rep movsb
    mov [rbx+160], edx
    mov [rbx+488], edx
    lea eax, [rdx+560]
    mov [rbx+280], eax
    lea eax, [r8+2]
    mov [rbx+288], eax
    lea rsi, [rip+code]
    mov ecx, edx
    rep movsb
    inc rdi
    lea rsi, [rip+symbol]
    lea ecx, [r8+1]
    rep movsb
.Lobject_end:
    sub rdi, rbx
    mov [rip+object_size], edi
    ret

# Bound every input-derived pointer before decoding. Full equality
# against the rebuilt file also verifies all static and unused fields.
.Lread_object:
    mov rbx, rsi
    mov edx, [rip+item_size]
    cmp edx, 4096
    ja .Linvalid
    cmp edx, 83
    jb .Linvalid
    cmp word ptr [rbx], 0x8664
    jne .Lread_elf
    mov ecx, [rbx+36]
    cmp ecx, 512
    ja .Linvalid
    lea eax, [rcx+82]
    cmp eax, edx
    ja .Linvalid
    lea rbp, [rbx+60]
    lea r12, [rbp+rcx]
    mov rsi, r12
    cmp dword ptr [rsi], 0
    jne .Lread_name
    add rsi, 22
    jmp .Lread_name
.Lread_elf:
    cmp edx, 563
    jb .Linvalid
    cmp dword ptr [rbx], 0x464c457f
    jne .Linvalid
    mov dword ptr [rip+target], 1
    mov ecx, [rbx+160]
    cmp ecx, 512
    ja .Linvalid
    lea eax, [rcx+562]
    cmp eax, edx
    ja .Linvalid
    lea rbp, [rbx+560]
    lea r12, [rbp+rcx]
    lea rsi, [r12+1]
.Lread_name:
    call .Lsymbol
    mov rsi, rbp
    mov r13, r12
    ret
