# SPDX-License-Identifier: Apache-2.0
# Parse only AMD64 objects with the section conventions of windows/build.py.
# All on-disk offsets and counts are zero extended before any addition.
# Input records live for the whole link. Section names occupy 64 bytes.
# Each symbol name is NUL-terminated within SYM_ROOM bytes. Auxiliary symbol records have no name and cannot be referenced.
.set S_RANK,   64
.set S_ALIGN,  68
.set S_SIZE,   72
.set S_OFF,    76
.set S_RVA,    80
.set S_COUNT,  84
.set S_DATA,   88
.set S_FIX,    96
.set S_SYMS,  104
.set S_NSYM,  112
.set Y_CLASS,  SYM_ROOM
.set Y_VALUE,  SYM_ROOM+4
.set Y_SEC,    SYM_ROOM+8
.set Y_TARGET, SYM_ROOM+16
.set Y_RVA,    SYM_ROOM+24
.set Y_PREFIX, SYM_ROOM+28

.bss
.balign 16
sections:      .skip MAX_SECTIONS*128
symbols:       .skip MAX_SYMBOLS*SYM_BYTES
num_sections:  .skip 4
num_symbols:   .skip 4
num_relocs:    .skip 4
data_begin:    .skip 4
sym_start:     .skip 8
str_start:     .skip 8
sec_base:      .skip 8
sym_base:      .skip 8
range_count:   .skip 4
ranges:        .skip 32*8
pe_rdata
# Ranks define the output section order. Names following '$' are placed
# after ordinary .rdata in ascending suffix order. Reject unknown sections.
section_keys:
    .asciz ".text"
    .asciz ".data"
    .asciz ".rdata"
    .asciz ".rdata$decode_inputs"
    .asciz ".rdata$expr_tags"
    .asciz ".rdata$mathlib_zstd_dict"
    .asciz ".rdata$parse_inputs"
    .asciz ".rdata$reductions21"
    .asciz ".rdata$replay21_names"
    .asciz ".rdata$replay_signatures"
    .asciz ".rdata$str1.1"
    .asciz ".pdata"
    .asciz ".xdata"
    .asciz ".bss"
    .ifdef GUI_LINK
    .asciz ".rsrc"
    .endif
    .byte 0
.balign 4
section_flags:
    .long 0x60500020,0xc0500040
    .rept 9
    .long 0x40500040
    .endr
    .long 0x40300040,0x40300040,0xc0500080
    .ifdef GUI_LINK
    .long 0x40300040
    .endif
.text
# r12 file base, r13 file length. At least 60 bytes are present.
.Lread_coff:
    cmp word ptr [r12],0x8664
    jne .Lcoff_bad
    mov eax,[r12+16]
    .ifdef SCALAR_LINK
    # The generated lean_u64_eval COFFs have Characteristics=0. Keep
    # the original GNU profile for everything else, including the driver.
    test eax,eax
    jnz .Lgnu_header
    call .Lscalar_header
    jmp .Lheader_ok
.Lgnu_header:
    .endif
    and eax,0xfffeffff
    cmp eax,0x40000
    jne .Lcoff_bad
.Lheader_ok:
    movzx eax,word ptr [r12+2]
    test eax,eax
    jz .Lcoff_bad
    cmp eax,16
    ja .Llimit
    mov edx,[rip+num_sections]
    lea ecx,[rdx+rax]
    cmp ecx,MAX_SECTIONS
    ja .Llimit
    mov [rip+num_sections],ecx
    shl edx,7
    lea r14,[rip+sections]
    add r14,rdx
    mov [rip+sec_base],r14
    imul eax,eax,40
    add eax,20
    mov [rip+data_begin],eax
    mov ecx,[r12+8]
    cmp eax,ecx
    ja .Lcoff_bad
    lea rdx,[r12+rcx]
    mov [rip+sym_start],rdx
    mov eax,[r12+12]
    test eax,eax
    jz .Lsym_bad
    cmp eax,MAX_SYMBOLS
    ja .Llimit
    mov ecx,[rip+num_symbols]
    lea esi,[rcx+rax]
    cmp esi,MAX_SYMBOLS
    ja .Llimit
    mov [rip+num_symbols],esi
    shl ecx,SYM_SHIFT
    lea rdi,[rip+symbols]
    add rdi,rcx
    mov [rip+sym_base],rdi
    imul eax,eax,18
    add rdx,rax
    mov [rip+str_start],rdx
    add r13,r12
    lea rcx,[rdx+4]
    cmp rcx,r13
    ja .Lsym_bad
    mov ecx,[rdx]
    cmp ecx,4
    jb .Lsym_bad
    add rdx,rcx
    cmp rdx,r13
    jne .Lsym_bad

    lea rbp,[r12+20]
    mov dword ptr [rip+range_count],0
    movzx r15d,word ptr [r12+2]
.Lsection:
    cmp qword ptr [rbp+8],0
    jne .Lsect_bad
    cmp dword ptr [rbp+28],0
    jne .Lsect_bad
    cmp word ptr [rbp+34],0
    jne .Lsect_bad
    cmp byte ptr [rbp],47           # slash followed by a decimal string-table index
    jne .Lsection_short
    xor eax,eax
    mov ecx,1
1:  movzx edx,byte ptr [rbp+rcx]
    test edx,edx
    jz 2f
    sub edx,48
    cmp edx,9
    ja .Lsect_bad
    imul eax,eax,10
    add eax,edx
    inc ecx
    cmp ecx,8
    jb 1b
2:  call .Llong_name
    jmp .Lsection_named
.Lsection_short:
    mov rax,[rbp]
    mov [r14],rax
.Lsection_named:
    lea rsi,[rip+section_keys]
    xor ebx,ebx
.Lname_search:
    cmp byte ptr [rsi],0
    je .Lsect_bad
    mov rdi,r14
1:  lodsb
    cmp al,[rdi]
    jne 2f
    inc rdi
    test al,al
    jnz 1b
    jmp .Lrank_found
2:  inc ebx
    test al,al
    jz .Lname_search
3:  lodsb
    test al,al
    jnz 3b
    jmp .Lname_search
.Lrank_found:
    mov [r14+S_RANK],ebx
    mov edx,[rbp+36]
    mov eax,16
    cmp edx,0xc0700080
    jne 1f
    mov edx,0xc0500080
    mov eax,64
1:  cmp edx,0xc1500040
    jne 2f
    mov edx,0xc0500040
2:  lea rcx,[rip+section_flags]
    cmp [rcx+rbx*4],edx
    jne .Lsect_bad
    cmp edx,0x40300040
    jne 3f
    mov eax,4
3:  mov [r14+S_ALIGN],eax
    mov edx,[rbp+16]
    mov [r14+S_SIZE],edx
    cmp edx,MAX_IMAGE
    ja .Llimit
    mov eax,[rbp+20]
    cmp ebx,13
    jne .Linitialized
    test eax,eax
    jnz .Lsect_bad
    cmp dword ptr [rbp+24],0
    jne .Lsect_bad
    cmp word ptr [rbp+32],0
    jne .Lsect_bad
    jmp .Lsection_done
.Linitialized:
    test edx,edx
    jnz 1f
    test eax,eax
    jnz .Lsect_bad
    jmp .Lfixups
1:  call .Lrange
    add rax,r12
    mov [r14+S_DATA],rax
.Lfixups:
    mov rax,[rip+sym_base]
    mov [r14+S_SYMS],rax
    mov eax,[r12+12]
    mov [r14+S_NSYM],eax
    mov eax,[rbp+24]
    movzx ebx,word ptr [rbp+32]
    xor r11d,r11d
    test dword ptr [rbp+36],0x1000000
    jz .Lnormal_count
    cmp ebx,65535
    jne .Lrel_bad
    cmp eax,[rip+data_begin]
    jb .Lrel_bad
    lea rdx,[r12+rax]
    lea rcx,[rdx+10]
    cmp rcx,[rip+sym_start]
    ja .Lrel_bad
    cmp dword ptr [rdx+4],0
    jne .Lrel_bad
    cmp word ptr [rdx+8],0
    jne .Lrel_bad
    mov ebx,[rdx]
    cmp ebx,65536
    jb .Lrel_bad
    dec ebx
    mov r11d,10
.Lnormal_count:
    test ebx,ebx
    jnz .Lnonempty
    test eax,eax
    jnz .Lrel_bad
    jmp .Lsection_done
.Lnonempty:
    cmp ebx,MAX_RELOCS
    ja .Llimit
    add [rip+num_relocs],ebx
    cmp dword ptr [rip+num_relocs],MAX_RELOCS
    ja .Llimit
    mov [r14+S_COUNT],ebx
    imul edx,ebx,10
    add edx,r11d
    call .Lrange
    add rax,r12
    add rax,r11
    mov [r14+S_FIX],rax
.Lsection_done:
    add rbp,40
    add r14,128
    dec r15d
    jnz .Lsection

    mov rbp,[rip+sym_start]
    mov r14,[rip+sym_base]
    mov r15d,[r12+12]
.Lsymbol:
    cmp dword ptr [rbp],0
    je 1f
    mov rax,[rbp]
    mov [r14],rax
    jmp 2f
1:  mov eax,[rbp+4]
    call .Lsymbol_name
2:  cmp byte ptr [r14],0
    je .Lsym_bad
    movzx ebx,byte ptr [rbp+16]
    mov [r14+Y_CLASS],ebx
    cmp ebx,2
    jne 3f
    mov ecx,[rip+prefix_len]
    test ecx,ecx
    jz 3f
    mov [r14+Y_PREFIX],ecx
    # Prefix only external symbols, leaving local labels and section
    # symbols unchanged. Preserve the original suffix for host lookups.
    xor eax,eax
1:  cmp byte ptr [r14+rax],0
    je 2f
    inc eax
    jmp 1b
2:  lea edx,[rax+rcx]
    cmp edx,SYM_ROOM-1
    ja .Lsym_bad
    lea rdi,[r14+rcx]
1:  mov dl,[r14+rax]
    mov [rdi+rax],dl
    dec eax
    jns 1b
    lea rsi,[rip+prefix_name]
    mov rdi,r14
    rep movsb
3:  mov eax,[rbp+8]
    mov [r14+Y_VALUE],eax
    movsx ecx,word ptr [rbp+12]
    test ecx,ecx
    js .Lmeta
    jz .Lexternal
    cmp ebx,2
    je 3f
    cmp ebx,3
    je 3f
    cmp ebx,6
    jne .Lsym_bad
3:  cmp cx,[r12+2]
    ja .Lsym_bad
    dec ecx
    shl ecx,7
    add rcx,[rip+sec_base]
    cmp eax,[rcx+S_SIZE]
    ja .Lsym_bad
    mov [r14+Y_SEC],rcx
    mov [r14+Y_TARGET],r14
    jmp .Lnext_symbol
.Lmeta:
    cmp ecx,-2
    jne 4f
    cmp ebx,103
    jne .Lsym_bad
    jmp .Lnext_symbol
4:  cmp ecx,-1
    jne .Lsym_bad
    cmp ebx,3
    jne .Lsym_bad
    jmp .Lnext_symbol
.Lexternal:
    cmp ebx,2
    jne .Lsym_bad
    test eax,eax
    jnz .Lsym_bad
.Lnext_symbol:
    movzx eax,byte ptr [rbp+17]
    inc eax
    sub r15d,eax
    jb .Lsym_bad
    jz .Lparsed
    imul edx,eax,18
    add rbp,rdx
    shl eax,SYM_SHIFT
    add r14,rax
    jmp .Lsymbol
.Lparsed:
    ret

# Validate [eax, eax+edx) against the header, the symbol table, and every
# other data or relocation range in this input. At most 16*2 ranges.
.Lrange:
    cmp eax,[rip+data_begin]
    jb .Lcoff_bad
    lea r8,[rax+rdx]
    lea rcx,[r12+r8]
    cmp rcx,[rip+sym_start]
    ja .Lcoff_bad
    mov ecx,[rip+range_count]
    lea r9,[rip+ranges]
    test ecx,ecx
    jz 3f
1:  cmp eax,[r9+4]
    jae 2f
    cmp r8d,[r9]
    ja .Lcoff_bad
2:  add r9,8
    dec ecx
    jnz 1b
3:  mov [r9],eax
    mov [r9+4],r8d
    inc dword ptr [rip+range_count]
    ret

# eax indexes the validated COFF string table, r14 is a zeroed record.
.Llong_name:
.ifdef WIDE_SYMBOLS
    mov ecx,64
    jmp .Lcopy_name
.endif
.Lsymbol_name:
.ifdef WIDE_SYMBOLS
    mov ecx,SYM_ROOM
.Lcopy_name:
.endif
    cmp eax,4
    jb .Lsym_bad
    add rax,[rip+str_start]
    mov rsi,rax
    mov rdi,r14
.ifndef WIDE_SYMBOLS
    mov ecx,64
.endif
1:  cmp rsi,r13
    jae .Lsym_bad
    lodsb
    test al,al
    jz 2f
    stosb
    dec ecx
    jnz 1b
    jmp .Lsym_bad
2:  ret

.ifdef SCALAR_LINK
# Limited to the compact format of lean4/uint64-compiler.s in a named
# group. Check all extents before addressing the name or the symbols.
# The normal section, symbol, fixup and overlap checks still run.
pe_rdata
.Lscalar_names:
    .ascii ".text\0\0\0.xdata\0\0.pdata\0\0"
.Lscalar_unwind:
    .byte 1,6,3,0,6,0x42,2,0x60,1,0x70,0,0
.Lscalar_relocs:
    .long 0
    .long 0,0
    .short 3
    .long 4,0
    .short 3
    .long 8,1
    .short 3
.Lscalar_symbols:
    .ascii ".text\0\0\0"
    .long 0
    .short 1,0
    .byte 3,0
    .ascii ".xdata\0\0"
    .long 0
    .short 2,0
    .byte 3,0
    .long 0,4
.Lscalar_after_value:
    .short 1,32
    .byte 2,0
    .long 18
    .asciz "lean_u64_eval"
.Lscalar_end:
.text
.Lscalar_header:
    cmp dword ptr [rip+prefix_len],0
    je .Lcoff_bad
    cmp r13,20+120+16+24+30+72
    jb .Lcoff_bad
    cmp word ptr [r12+2],3
    jne .Lcoff_bad
    cmp dword ptr [r12+4],0
    jne .Lcoff_bad
    cmp dword ptr [r12+12],3
    jne .Lcoff_bad
    mov eax,[r12+36]
    test eax,eax
    jz .Lcoff_bad
    test al,15
    jnz .Lcoff_bad
    lea rcx,[rax+140+24+30+72]
    cmp rcx,r13
    jne .Lcoff_bad
    cmp dword ptr [r12+40],140
    jne .Lcoff_bad
    cmp dword ptr [r12+76],12
    jne .Lcoff_bad
    cmp dword ptr [r12+116],12
    jne .Lcoff_bad
    lea edx,[rax+140]
    cmp [r12+80],edx
    jne .Lcoff_bad
    add edx,12
    cmp [r12+120],edx
    jne .Lcoff_bad
    add edx,12
    cmp [r12+124],edx
    jne .Lcoff_bad
    cmp word ptr [r12+132],3
    jne .Lcoff_bad
    add edx,30
    cmp [r12+8],edx
    jne .Lcoff_bad
    lea rsi,[rip+.Lscalar_names]
    lea rdi,[r12+20]
    mov ecx,3
1:  cmpsq
    jne .Lcoff_bad
    add rdi,32
    dec ecx
    jnz 1b
    lea rdi,[r12+rdx-54]
    mov ecx,.Lscalar_relocs-.Lscalar_unwind
    repe cmpsb
    jne .Lcoff_bad
    # The public symbol and the .pdata record describe the same wrapper.
    mov r8d,[rdi]
    mov r9d,[rdi+4]
    cmp r8d,r9d
    jae .Lcoff_bad
    sub eax,r9d
    cmp eax,15
    ja .Lcoff_bad
    add rdi,8
    mov ecx,.Lscalar_after_value-.Lscalar_relocs
    repe cmpsb
    jne .Lcoff_bad
    cmp [rdi],r8d
    jne .Lcoff_bad
    add rdi,4
    mov ecx,.Lscalar_end-.Lscalar_after_value
    repe cmpsb
    jne .Lcoff_bad
    ret
.endif
