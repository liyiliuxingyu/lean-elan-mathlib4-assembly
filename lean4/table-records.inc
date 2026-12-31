# SPDX-License-Identifier: Apache-2.0
# Lossless x86-64 headers and string tables. Shared by the COFF and ELF
# profiles. All file ranges have been claimed by the layout reader.
.bss
.balign 8
tb_count: .skip 4
tb_names: .skip (IM_NSEC+1)*8
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
tb_str:   .asciz "\t.str "
tb_open:  .asciz " \""
tb_close: .asciz "\""

.text
# R12 object base. Mark entire tables, never individual characters.
.Ltb_index:
    mov dword ptr [rip+tb_count],0
    lea r8,[rip+rt_map]
    cmp dword ptr [rip+im_type],IM_ELF
    je .Ltb_elf
    mov byte ptr [r8],TB_COFF
    mov ecx,1
    mov edx,20
1:  mov byte ptr [r8+rdx],TB_CSEC
    mov [r8+rdx+1],ecx
    cmp qword ptr [r12+rdx+8],0    # physical and virtual addresses
    jne .Lim_bad
    cmp dword ptr [r12+rdx+28],0   # line-number pointer
    jne .Lim_bad
    cmp word ptr [r12+rdx+34],0
    jne .Lim_bad
    add edx,40
    inc ecx
    cmp ecx,[rip+im_nsec]
    jbe 1b
    mov rdx,[rip+im_str]
    mov eax,[rdx]
    sub rdx,r12
    mov byte ptr [r8+rdx],TB_CLEN
    add edx,4
    sub eax,4
    jmp .Ltb_mark
.Ltb_elf:
    # System V and (only for Elan) GNU, with no OS-specific padding.
    mov rax,0x00010102464c457f
    .ifdef ELAN_TEXT
    cmp byte ptr [r12+7],3
    jne 1f
    mov rax,0x03010102464c457f
1:
    .endif
    cmp [r12],rax
    jne .Lim_bad
    cmp qword ptr [r12+8],0
    jne .Lim_bad
    mov byte ptr [r8],TB_ELF
    xor ecx,ecx
    mov rsi,[rip+im_table]
    mov rdi,rsi
    sub rdi,r12
2:  mov byte ptr [r8+rdi],TB_ESEC
    mov [r8+rdi+1],ecx
    cmp qword ptr [rsi+16],0       # sh_addr
    jne .Lim_bad
    mov eax,[rsi+40]
    cmp eax,[rip+im_nsec]
    jae .Lim_bad
    mov rax,[rsi+48]
    lea rdx,[rax-1]
    test rax,rdx
    jnz .Lim_bad
    cmp dword ptr [rsi+4],3
    jne 3f
    mov rdx,[rsi+24]
    mov rax,[rsi+32]
    test rax,rax
    jz .Lim_bad
    cmp byte ptr [r12+rdx],0
    jne .Lim_bad
    call .Ltb_mark
3:  add rsi,64
    add edi,64
    inc ecx
    cmp ecx,[rip+im_nsec]
    jb 2b
    ret
.Ltb_mark:
    test eax,eax
    jz 1f
    cmp byte ptr [r8+rdx],0
    jne .Lim_bad
    mov byte ptr [r8+rdx],TB_STR
    mov r9d,[rip+tb_count]
    cmp r9d,IM_NSEC
    jae .Lim_bad
    lea r10,[rip+tb_names]
    mov [r10+r9*8],edx
    mov [r10+r9*8+4],eax
    inc dword ptr [rip+tb_count]
1:  ret

# Finish a fixed-size row with the full section name when an offset is used.
.Ltb_end:
    lea rax,[rip+rt_map]
    cmp byte ptr [rax+rbx],TB_ESEC
    jne .Lsy_lf
    im_put im_note
    mov eax,[r13]
    test eax,eax
    jnz 1f
    im_put sy_zero
    jmp .Lsy_lf
1:  call .Lim_string
    jmp .Lsy_note

.Ltb_section:
    # Preserve the decimal slash spelling in its eight-byte slot. Bounds
    # for the resolved string are independent of the spelling's width.
    lea rax,[rdi+rcx]
    cmp rax,[rip+im_limit]
    ja .Lim_full
    rep movsb
    im_put im_note
    mov rsi,r13
    call .Lim_coff_name
    jmp .Lsy_note

# R13D tracks the origin of name offsets, EBP the exclusive file end.
.Ltb_strings:
    xor ecx,ecx
    lea rdx,[rip+tb_names]
1:  cmp ecx,[rip+tb_count]
    jae .Lim_bad
    cmp [rdx+rcx*8],ebx
    je 2f
    inc ecx
    jmp 1b
2:  mov ebp,[rdx+rcx*8+4]
    add ebp,ebx
    cmp ebp,[rip+im_boundary]
    ja .Lim_bad
    mov r13d,ebx
    cmp dword ptr [rip+im_type],IM_COFF
    jne .Ltb_string
    sub r13d,4
.Ltb_string:
    im_put tb_str
    mov eax,ebx
    sub eax,r13d
    call .Lim_u32
    im_put tb_open
    mov r8d,ebx
    cmp byte ptr [r12+rbx],127
    jne 1f
    im_put sy_del
    inc ebx
1:  cmp ebx,ebp
    jae .Lim_bad
    mov eax,ebx
    sub eax,r8d
    cmp eax,4096
    ja .Lim_bad
    mov al,[r12+rbx]
    inc ebx
    test al,al
    jz 2f
    cmp al,32
    jb .Lim_bad
    cmp al,126
    ja .Lim_bad
    cmp al,34
    je .Lim_bad
    cmp al,35
    je .Lim_bad
    cmp al,92
    je .Lim_bad
    cmp rdi,[rip+im_limit]
    jae .Lim_full
    stosb
    jmp 1b
2:  im_put tb_close
    call .Lim_lf
    cmp ebx,ebp
    je .Lim_metadata
    call .Lim_at
    jmp .Ltb_string

# .str OFFSET8 "..." emits exactly one terminated sequence. The canonical
# re-dump checks the offset in the presence of shared name suffixes.
.Ltb_parse:
    cmp esi,16
    jb .Lim_bad
    cmp byte ptr [rbx+4],32
    jne .Lim_bad
    cmp word ptr [rbx+13],0x2220
    jne .Lim_bad
    cmp byte ptr [rbp-1],34
    jne .Lim_bad
    lea rsi,[rbx+5]
    call .Lim_parse_u32
    add rsi,2
    dec rbp
    mov rcx,rbp
    sub rcx,rsi
    cmp rcx,4099
    ja .Lim_bad
    cmp rcx,4
    jb 1f
    cmp dword ptr [rsi],0x6637785c # \x7f
    jne 1f
    cmp r14,[rip+im_limit]
    jae .Lim_full
    mov byte ptr [r14],127
    inc r14
    add rsi,4
    sub ecx,4
1:  lea rax,[r14+rcx+1]
    cmp rax,[rip+im_limit]
    ja .Lim_full
    mov rdi,r14
    mov r14,rax
    rep movsb
    mov byte ptr [rdi],0
    jmp .Lim_row

# Populate the constant ELF identification and fixed structure sizes.
.Ltb_init_row:
    .ifdef ELAN_TEXT
    lea rax,[rip+tb_elfgnu_row]
    cmp r11,rax
    jne 2f
    mov rax,0x03010102464c457f
    jmp .Ltb_store_ident
2:
    .endif
    lea rax,[rip+tb_elf_row]
    cmp r11,rax
    jne 1f
    mov rax,0x00010102464c457f
.Ltb_store_ident:
    mov [r14],rax
    mov dword ptr [r14+52],64
    mov dword ptr [r14+56],0x00400000
1:  ret
