# SPDX-License-Identifier: Apache-2.0
# COFF unwind entries and a compact ELF with a front section table.
# The ELF symbol and section names precede the aligned function body.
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
    # UWOP_ALLOC_LARGE for the seven-byte prologue.
    .byte 1,7,2,0,7,1
    .short FLOW_FRAME/8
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
    .quad 6,0,0,0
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
    .quad 0,0,0,.Lstrend-.Lshstrings
    .long 0,0
    .quad 1,0
    .long .Lnotes-.Lshstrings,1
    .quad 0,0,0,0
    .long 0,0
    .quad 1,0
    .zero 24
    .long 1
    .byte 0x12,0
    .short 1
    .quad 0,0
.Lshstrings:  .byte 0
.Ltextstr:    .asciz ".text"
.Lrelastr:    .asciz ".rela.text"
.Lsymstr:     .asciz ".symtab"
.Lstrstr:     .asciz ".strtab"
.Lsectionstr: .asciz ".shstrtab"
.Lnotes:      .asciz ".note.GNU-stack"
.Lstrend:
.text
# The separate string pool contains at most all interned names, the
# function name, their terminators and four bytes for the COFF length.
.Lpool_copy:
    push rdi
    lea rdi,[rip+pool]
    mov eax,[rip+str_size]
    add rdi,rax
    inc ecx
    add [rip+str_size],ecx
    rep movsb
    pop rdi
    ret
.Lcoff_name:
    cmp ecx,8
    ja 1f
    push rdi
    rep movsb
    pop rdi
    jmp 2f
1:  call .Lpool_copy
    mov [rdi+4],eax
2:  mov byte ptr [rdi+16],2
    add rdi,18
    ret

.Lwrite_object:
    lea rbx,[rip+object]
    mov rdi,rbx
    mov edx,[rip+code_size]
    mov ebp,[rip+nfix]
    lea r12,[rip+positions]
    lea r10,[rip+links]
    cmp dword ptr [rip+target],0
    jne .Lwrite_elf
    lea rsi,[rip+.Lcoff]
    mov ecx,140
    rep movsb
    mov eax,[rip+nextern]
    add eax,2
    mov [rbx+12],eax
    mov [rbx+36],edx
    lea eax,[rdx+140]
    mov [rbx+80],eax
    add eax,8
    mov [rbx+120],eax
    add eax,12
    mov [rbx+44],eax
    mov [rbx+52],bp
    imul ecx,ebp,10
    add eax,ecx
    mov [rbx+124],eax
    add eax,30
    mov [rbx+8],eax
    lea rsi,[rip+code]
    mov ecx,edx
    rep movsb
    mov [rdi+12],edx
    lea rsi,[rip+.Lwin_tables]
    mov ecx,12
    rep movsb
    add rdi,8
    xor ecx,ecx
1:  cmp ecx,ebp
    jae 2f
    mov eax,[r12+rcx*4]
    stosd
    mov eax,[r10+rcx*4]
    stosd
    mov ax,4
    stosw
    inc ecx
    jmp 1b
2:  lea rsi,[rip+.Lpdata_relocations]
    mov ecx,30
    rep movsb
    mov dword ptr [rdi-6],1
    mov dword ptr [rip+str_size],4
    mov word ptr [rdi+12],1
    mov word ptr [rdi+14],32
    lea rsi,[rip+symbol]
    mov ecx,[rip+symbol_size]
    call .Lcoff_name
    lea rsi,[rip+.Lxdata_symbol]
    mov ecx,18
    rep movsb
    xor r11d,r11d
3:  cmp r11d,[rip+nextern]
    jae 4f
    mov eax,r11d
    call .Lget_name
    call .Lcoff_name
    inc r11d
    jmp 3b
4:  mov ecx,[rip+str_size]
    mov [rip+pool],ecx
    jmp .Lobject_done

.Lwrite_elf:
    lea rsi,[rip+.Lelf]
    mov ecx,560
    rep movsb
    mov [rbx+160],edx
    mov [rbx+552],edx
    mov dword ptr [rip+str_size],1
    lea rsi,[rip+symbol]
    mov ecx,[rip+symbol_size]
    call .Lpool_copy
    xor r11d,r11d
1:  cmp r11d,[rip+nextern]
    jae 2f
    mov eax,r11d
    call .Lget_name
    call .Lpool_copy
    mov [rdi],eax
    mov byte ptr [rdi+4],0x10
    add rdi,24
    inc r11d
    jmp 1b
2:  imul eax,r11d,24
    add eax,48
    mov [rbx+288],eax
    add eax,512
    mov [rbx+408],eax
    lea rsi,[rip+.Lshstrings]
    mov ecx,.Lstrend-.Lshstrings
    rep movsb
    add eax,.Lstrend-.Lshstrings+15
    and eax,-16
    mov [rbx+152],eax
    mov [rbx+472],eax
    lea rdi,[rbx+rax]
    lea rsi,[rip+code]
    mov ecx,[rip+code_size]
    add eax,ecx
    rep movsb
    add eax,7
    and eax,-8
    mov [rbx+216],eax
    lea rdi,[rbx+rax]
    imul ecx,ebp,24
    mov [rbx+224],ecx
    add eax,ecx
    mov [rbx+344],eax
    lea r8,[rip+rel_types]
    xor ecx,ecx
3:  cmp ecx,ebp
    jae 4f
    mov eax,[r12+rcx*4]
    stosq
    movzx eax,byte ptr [r8+rcx]
    stosd
    mov eax,[r10+rcx*4]
    stosd
    mov rax,-4
    stosq
    inc ecx
    jmp 3b
4:  mov ecx,[rip+str_size]
    mov [rbx+352],ecx
.Lobject_done:
    lea rsi,[rip+pool]
    rep movsb
    sub rdi,rbx
    mov [rip+object_size],edi
    ret
