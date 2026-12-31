# SPDX-License-Identifier: Apache-2.0
# Explicit COFF symbol and auxiliary slots and ELF64 symbols.
# The original symbol table order, string offsets and inline names matter.
# File and table indices refer to the object before linking.
.intel_syntax noprefix
.bss
.balign 4
sy_local: .skip 4
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
# Tags 1 and 2 in rt_map are owned by the relocation serializer.
.equ SY_COFF,3
.equ SY_ELF,4
.equ SY_SECTION,5
.equ SY_FUNCTION,6
.equ SY_WEAK,7
.equ SY_FILE,8                       # one to three adjacent slots

.equ SY_INDEX,1
.equ SY_BYTE,2
.equ SY_WORD,3
.equ SY_LONG,4
.equ SY_QUAD,5
.equ SY_NAME,6
.equ SY_BIND,7
.equ SY_KIND,8
.equ SY_VIS,9
.equ SY_CLASS,10
.equ SY_TYPE,11
.equ SY_SELECT,12

# Name[12], size, format and (kind, offset) pairs terminated by zero.
# The 48-byte variant also holds all the fields of ELF section headers.
.ifdef TABLE_TEXT
.equ SY_WIDTH,48
.equ TB_COFF,11
.equ TB_CSEC,12
.equ TB_CLEN,13
.equ TB_ELF,14
.equ TB_ESEC,15
.equ TB_STR,16
.else
.equ SY_WIDTH,32
.endif
.macro sy_row name,size,format,fields:vararg
.Lsy_row\@:
    .asciz "\name"
    .zero 12-(.-.Lsy_row\@)
    .byte \size,\format,\fields
    .zero SY_WIDTH-(.-.Lsy_row\@)
.endm
sy_rows:
    sy_row .coffsym,18,IM_COFF,SY_INDEX,0,SY_WORD,12,SY_CLASS,16,SY_TYPE,14,SY_LONG,8,SY_BYTE,17,SY_NAME,8
    sy_row .elfsym,24,IM_ELF,SY_INDEX,0,SY_LONG,0,SY_BIND,4,SY_KIND,4,SY_VIS,5,SY_WORD,6,SY_QUAD,8,SY_QUAD,16
    sy_row .auxsect,18,IM_COFF,SY_INDEX,0,SY_LONG,0,SY_WORD,4,SY_WORD,6,SY_LONG,8,SY_WORD,12,SY_SELECT,14,SY_WORD,16
    sy_row .auxfunc,18,IM_COFF,SY_INDEX,0,SY_LONG,0,SY_LONG,4,SY_LONG,8,SY_LONG,12
    sy_row .auxweak,18,IM_COFF,SY_INDEX,0,SY_LONG,0,SY_LONG,4
    sy_row .auxfile1,18,IM_COFF,SY_INDEX,0,SY_NAME,18
    sy_row .auxfile2,36,IM_COFF,SY_INDEX,0,SY_NAME,36
    sy_row .auxfile3,54,IM_COFF,SY_INDEX,0,SY_NAME,54
    .ifdef TABLE_TEXT
sy_table_rows:
    sy_row .coff64,20,IM_COFF,SY_WORD,0,SY_WORD,2,SY_LONG,4,SY_LONG,8,SY_LONG,12,SY_WORD,16,SY_WORD,18
    sy_row .coffsec,40,IM_COFF,SY_INDEX,0,SY_LONG,36,SY_LONG,16,SY_LONG,20,SY_LONG,24,SY_WORD,32,SY_NAME,8
    sy_row .strsize,4,IM_COFF,SY_LONG,0
tb_elf_row:
    sy_row .elf64,64,IM_ELF,SY_WORD,16,SY_WORD,18,SY_LONG,20,SY_QUAD,40,SY_LONG,48,SY_WORD,60,SY_WORD,62
    sy_row .elfsec,64,IM_ELF,SY_INDEX,0,SY_LONG,0,SY_LONG,4,SY_QUAD,8,SY_QUAD,24,SY_QUAD,32,SY_LONG,40,SY_LONG,44,SY_QUAD,48,SY_QUAD,56
    .ifdef PAYLOAD_TEXT
    .ifdef ELAN_TEXT
tb_elfgnu_row:
    sy_row .elfgnu,64,IM_ELF,SY_WORD,16,SY_WORD,18,SY_LONG,20,SY_QUAD,40,SY_LONG,48,SY_WORD,60,SY_WORD,62
    .endif
    .include "lean4/payload-rows.inc"
    .endif
    .endif
    .byte 0
.macro sy_word group,num,word
    .byte \group,\num
.Lsy_tok\@:
    .asciz "\word"
    .zero 14-(.-.Lsy_tok\@)
.endm
sy_words:
    .ifdef PAYLOAD_TEXT
    sy_word PL_OP,0,PUSH_NONVOL
    sy_word PL_OP,1,ALLOC_LARGE
    sy_word PL_OP,2,ALLOC_SMALL
    sy_word PL_OP,3,SET_FPREG
    sy_word PL_OP,4,SAVE_NONVOL
    sy_word PL_OP,5,SAVE_REG_FAR
    sy_word PL_OP,8,SAVE_XMM128
    sy_word PL_OP,9,SAVE_XMM_FAR
    sy_word PL_OP,10,MACHFRAME
    .endif
    sy_word SY_BIND,0,LOCAL
    sy_word SY_BIND,1,GLOBAL
    sy_word SY_BIND,2,WEAK
    sy_word SY_KIND,0,NOTYPE
    sy_word SY_KIND,1,OBJECT
    sy_word SY_KIND,2,FUNC
    sy_word SY_KIND,3,SECTION
    sy_word SY_KIND,4,FILE
    sy_word SY_KIND,6,TLS
    sy_word SY_VIS,0,DEFAULT
    sy_word SY_VIS,2,HIDDEN
    sy_word SY_CLASS,2,EXTERNAL
    sy_word SY_CLASS,3,STATIC
    sy_word SY_CLASS,6,LABEL
    sy_word SY_CLASS,103,FILE
    sy_word SY_CLASS,104,SECTION
    sy_word SY_CLASS,105,WEAK
    sy_word SY_TYPE,0,NONE
    sy_word SY_TYPE,32,FUNCTION
    sy_word SY_SELECT,0,NONE
    sy_word SY_SELECT,1,NODUPLICATES
    sy_word SY_SELECT,2,ANY
    sy_word SY_SELECT,5,ASSOCIATIVE
    .byte 0
sy_tab:    .asciz "\t"
sy_short:  .asciz "="
sy_long:   .asciz "@"
sy_zero:   .asciz "<null>"
sy_del:    .asciz "\\x7f"

.text
# R12 is the object base. First mark every record in the already checked
# table range. An auxiliary slot must belong to exactly one primary.
.Lsy_index:
    lea r8,[rip+rt_map]
    sub r8,r12
    mov rsi,[rip+im_sym]
    mov r9d,[rip+im_nsym]
    xor ecx,ecx
    cmp dword ptr [rip+im_type],IM_ELF
    je .Lsy_elf
.Lsy_coff_next:
    cmp ecx,r9d
    ja .Lim_bad
    je .Lsy_targets
    mov byte ptr [r8+rsi],SY_COFF
    mov [r8+rsi+1],ecx
    movsx edx,word ptr [rsi+12]      # section index, including special -1/-2
    cmp edx,[rip+im_nsec]
    jg .Lim_bad
    cmp edx,-2
    jl .Lim_bad
    movzx edi,byte ptr [rsi+17]
    inc ecx
    lea eax,[rcx+rdi]
    cmp eax,r9d
    ja .Lim_bad
    movzx ebx,byte ptr [rsi+16]
    cmp ebx,103
    je .Lsy_file
    cmp edx,-2
    je .Lim_bad
    cmp word ptr [rsi+14],32
    je .Lsy_function
    cmp word ptr [rsi+14],0
    jne .Lim_bad
    cmp ebx,105
    je .Lsy_weak
    test edi,edi
    jz .Lsy_coff_skip
    cmp edi,1
    jne .Lim_bad
    cmp ebx,3
    jne .Lim_bad
    test edx,edx
    jle .Lim_bad
    lea rax,[rsi+18]
    cmp byte ptr [rax+15],0
    jne .Lim_bad
    cmp word ptr [rax+16],0
    jne .Lim_bad
    movzx ebp,word ptr [rax+12]
    cmp ebp,[rip+im_nsec]
    ja .Lim_bad
    cmp byte ptr [rax+14],5
    jne 1f
    test ebp,ebp
    jz .Lim_bad
    cmp ebp,edx
    je .Lim_bad
1:  imul edx,edx,40
    movzx edx,word ptr [r12+rdx+12]  # 20 + (section-1)*40 + 32
    cmp dx,[rax+4]
    jne .Lim_bad
    mov eax,SY_SECTION
    jmp .Lsy_aux
.Lsy_function:
    cmp ebx,2
    je 1f
    cmp ebx,3
    jne .Lim_bad
1:  test edi,edi
    jz .Lsy_coff_skip
    cmp edi,1
    jne .Lim_bad
    test edx,edx
    jle .Lim_bad
    cmp word ptr [rsi+18+16],0
    jne .Lim_bad
    cmp [rsi+18+12],r9d
    ja .Lim_bad
    mov eax,SY_FUNCTION
    jmp .Lsy_aux
.Lsy_weak:
    cmp edi,1
    jne .Lim_bad
    test edx,edx
    jnz .Lim_bad
    cmp [rsi+18],r9d
    jae .Lim_bad
    cmp dword ptr [rsi+18+4],3        # weak external alias in this profile
    jne .Lim_bad
    cmp qword ptr [rsi+18+8],0
    jne .Lim_bad
    cmp word ptr [rsi+18+16],0
    jne .Lim_bad
    mov eax,SY_WEAK
    jmp .Lsy_aux
.Lsy_file:
    cmp edx,-2
    jne .Lim_bad
    cmp word ptr [rsi+14],0
    jne .Lim_bad
    lea eax,[rdi-1]
    cmp eax,2
    ja .Lim_bad
    add eax,SY_FILE
.Lsy_aux:
    mov [r8+rsi+18],al
    mov [r8+rsi+19],ecx
    add ecx,edi
    imul edi,edi,18
    add rsi,rdi
.Lsy_coff_skip:
    add rsi,18
    jmp .Lsy_coff_next

# A weak target can precede or follow the current row. It must be a
# primary symbol, never a pointer into the middle of a file name.
.Lsy_targets:
    mov rsi,[rip+im_sym]
1:  cmp rsi,[rip+im_str]
    jae 3f
    cmp byte ptr [r8+rsi],SY_WEAK
    jne 2f
    imul eax,[rsi],18
    add rax,[rip+im_sym]
    cmp byte ptr [r8+rax],SY_COFF
    jne .Lim_bad
    lea rdx,[rsi-18]
    cmp rax,rdx
    je .Lim_bad
2:  add rsi,18
    jmp 1b
3:  ret

.Lsy_elf:
    .ifdef ELAN_TEXT
    test rsi,rsi
    jnz 1f
    test r9d,r9d
    jnz .Lim_bad
    ret
1:
    .endif
    test r9d,r9d
    jz .Lim_bad
    cmp [rip+sy_local],r9d
    ja .Lim_bad
    mov rax,[rsi]
    or rax,[rsi+8]
    or rax,[rsi+16]
    jnz .Lim_bad
    mov rax,[rip+im_names]
    cmp rax,[rip+im_namend]
    jae .Lim_bad
    cmp byte ptr [rax],0
    jne .Lim_bad
.Lsy_elf_next:
    mov byte ptr [r8+rsi],SY_ELF
    mov [r8+rsi+1],ecx
    movzx edx,word ptr [rsi+6]
    cmp edx,[rip+im_nsec]
    jb 1f
    cmp edx,0xfff1                 # ABS
    jne .Lim_bad
1:  movzx eax,byte ptr [rsi+4]
    cmp eax,16
    setb dl
    cmp ecx,[rip+sy_local]
    setb dh
    cmp dl,dh
    jne .Lim_bad
    test ecx,ecx
    jz 2f
    cmp dword ptr [rsi],0
    jne 2f
    cmp eax,3                       # only section symbols omit the name
    jne .Lim_bad
    cmp word ptr [rsi+6],0
    je .Lim_bad
2:  add rsi,24
    inc ecx
    cmp ecx,r9d
    jb .Lsy_elf_next
    ret

# Emit at RBX. Keep R14/R15 (the executable-section iterator) intact.
# RBP points to the row schema and R13 to the first binary byte.
.Lsy_emit:
    movzx eax,byte ptr [rbp]
    .ifdef TABLE_TEXT
    cmp eax,TB_STR
    je .Ltb_strings
    .ifdef ELAN_TEXT
    cmp eax,TB_ELF
    jne 1f
    cmp byte ptr [r12+7],3
    jne 1f
    lea rbp,[rip+tb_elfgnu_row]
    jmp .Lsy_print
1:
    .endif
    sub eax,SY_COFF
    cmp eax,TB_ESEC-SY_COFF
    ja .Lim_bad
    imul eax,eax,SY_WIDTH
    .else
    sub eax,SY_COFF
    cmp eax,SY_FILE+2-SY_COFF
    ja .Lim_bad
    shl eax,5
    .endif
    lea rbp,[rip+sy_rows]
    add rbp,rax
.Lsy_print:
    lea r13,[r12+rbx]
    im_put sy_tab
    mov rsi,rbp
    call .Lim_put
    lea r10,[rbp+14]
.Lsy_field:
    movzx r9d,byte ptr [r10]
    test r9d,r9d
    jz .Lsy_end
    im_put rt_gap
    movzx r8d,byte ptr [r10+1]
    add r10,2
    cmp r9d,SY_NAME
    je .Lsy_out_name
    add r8,r13
    cmp r9d,SY_INDEX
    je .Lsy_out_index
    cmp r9d,SY_QUAD
    je .Lsy_out_quad
    cmp r9d,SY_LONG
    je .Lsy_out_long
    cmp r9d,SY_WORD
    je .Lsy_out_word
    movzx eax,byte ptr [r8]
    cmp r9d,SY_BYTE
    je .Lsy_out_byte
    .ifdef PAYLOAD_TEXT
    cmp r9d,PL_OP
    jae .Lpl_emit_bits
    .endif
    cmp r9d,SY_BIND
    jne 1f
    shr eax,4
1:  cmp r9d,SY_KIND
    jne 2f
    and eax,15
2:
.Lsy_out_token:
    lea rsi,[rip+sy_words]
3:  cmp byte ptr [rsi],0
    je .Lim_bad
    cmp [rsi],r9b
    jne 4f
    cmp [rsi+1],al
    je 5f
4:  add rsi,16
    jmp 3b
5:  add rsi,2
    call .Lim_put
    jmp .Lsy_field
.Lsy_out_index:
    lea rax,[rip+rt_map]
    mov eax,[rax+rbx+1]
    call .Lim_u32
    jmp .Lsy_field
.Lsy_out_byte:
    shl eax,24
    mov ecx,2
    call .Lim_hex_number
    jmp .Lsy_field
.Lsy_out_word:
    movzx eax,word ptr [r8]
    call .Lim_u16
    jmp .Lsy_field
.Lsy_out_quad:
    mov eax,[r8+4]
    call .Lim_u32
.Lsy_out_long:
    mov eax,[r8]
    call .Lim_u32
    jmp .Lsy_field

# '=' means inline with zero padding. '@' gives the original byte offset,
# including the four-byte COFF string-table length. A file name may occupy
# more than one slot. The decoded name in the comment is checked on build.
.Lsy_out_name:
    .ifdef TABLE_TEXT
    lea rax,[rip+rt_map]
    cmp byte ptr [rax+rbx],TB_CSEC
    jne 1f
    cmp byte ptr [r13],0
    je .Lim_bad
1:
    .endif
    cmp dword ptr [r13],0
    je .Lsy_out_ref
    im_put sy_short
    xor ecx,ecx
1:  movzx eax,byte ptr [r13+rcx]
    test eax,eax
    jz 2f
    cmp eax,33
    jb .Lim_bad
    cmp eax,126
    ja .Lim_bad
    cmp eax,35
    je .Lim_bad
    inc ecx
    cmp ecx,r8d
    jb 1b
    jmp 4f
2:  test ecx,ecx
    jz .Lim_bad
    mov edx,ecx
3:  cmp byte ptr [r13+rdx],0
    jne .Lim_bad
    inc edx
    cmp edx,r8d
    jb 3b
4:  mov rsi,r13
    .ifdef TABLE_TEXT
    lea rax,[rip+rt_map]
    cmp byte ptr [rax+rbx],TB_CSEC
    jne 5f
    cmp byte ptr [r13],47
    je .Ltb_section
5:
    .endif
    call .Lim_span
    jmp .Lsy_advance
.Lsy_out_ref:
    cmp r8d,8
    je 1f
    cmp r8d,18
    jne .Lim_bad
    cmp qword ptr [r13+8],0
    jne .Lim_bad
    cmp word ptr [r13+16],0
    jne .Lim_bad
1:  im_put sy_long
    mov eax,[r13+4]
    cmp eax,4
    jb .Lim_bad
    call .Lim_u32
    im_put im_note
    mov esi,[r13+4]
    add rsi,[rip+im_str]
    mov rdx,[rip+im_strend]
    cmp rsi,rdx
    jae .Lim_bad
    cmp byte ptr [rsi],127           # COFF null thunk name prefix
    jne 2f
    im_put sy_del
    mov esi,[r13+4]
    add rsi,[rip+im_str]
    inc rsi
    mov rdx,[rip+im_strend]
2:  xor r8d,r8d
    call .Lim_name
    jmp .Lsy_note
.Lsy_end:
    .ifdef PAYLOAD_TEXT
    lea rax,[rip+pl_pdata_row]
    cmp rbp,rax
    jae .Lpl_end_row
    .endif
    .ifdef TABLE_TEXT
    lea rax,[rip+sy_table_rows]
    cmp rbp,rax
    jae .Ltb_end
    .endif
    cmp byte ptr [rbp+13],IM_ELF
    jne .Lsy_lf
    im_put im_note
    lea rax,[rip+rt_map]
    mov eax,[rax+rbx+1]
    test eax,eax
    jnz 1f
    im_put sy_zero
    jmp .Lsy_lf
1:  call .Lim_symbol
.Lsy_note:
    test ecx,ecx
    jz .Lim_bad
    call .Lim_span
    jmp .Lsy_advance
.Lsy_lf:
    call .Lim_lf
.Lsy_advance:
    movzx eax,byte ptr [rbp+12]
    add ebx,eax
    jmp .Lim_metadata

# Read exactly one non-code row. R12 already points at the next line.
# The caller re-dumps the complete result and compares it byte for byte,
# so redundant indices, padding, spellings and comments must also agree.
.Lsy_parse:
    .ifdef PAYLOAD_TEXT
    jmp .Lpl_parse
.Lsy_schema:
    .endif
    .ifdef TABLE_TEXT
    cmp dword ptr [rbx],0x7274732e   # .str
    jne 1f
    cmp esi,5
    jb .Lim_bad
    cmp byte ptr [rbx+4],32
    je .Ltb_parse
1:
    .endif
    lea r11,[rip+sy_rows]
.Lsy_try_row:
    cmp byte ptr [r11],0
    je .Lim_bad
    lea rdi,[r11]
    mov rsi,rbx
    call .Lsy_match
    je .Lsy_found
    add r11,SY_WIDTH
    jmp .Lsy_try_row
.Lsy_found:
    movzx eax,byte ptr [r11+13]
    .ifdef PAYLOAD_TEXT
    test eax,eax
    jz 1f
    .endif
    cmp eax,[rip+im_tag]
    jne .Lim_bad
1:
    movzx ecx,byte ptr [r11+12]
    lea rax,[r14+rcx]
    cmp rax,[rip+im_limit]
    ja .Lim_full
    mov rdi,r14
    xor eax,eax
    rep stosb
    .ifdef TABLE_TEXT
    call .Ltb_init_row
    .endif
    lea r10,[r11+14]
.Lsy_read_field:
    movzx r9d,byte ptr [r10]
    test r9d,r9d
    jz .Lsy_done
    cmp rsi,rbp
    jae .Lim_bad
    cmp byte ptr [rsi],32
    jne .Lim_bad
    inc rsi
    movzx r8d,byte ptr [r10+1]
    add r10,2
    cmp r9d,SY_NAME
    je .Lsy_read_name
    add r8,r14
    .ifdef PAYLOAD_TEXT
    cmp r9d,PL_HIGH
    jae .Lpl_read_bits
    .endif
    cmp r9d,SY_QUAD
    ja .Lsy_read_word
    mov ecx,8
    cmp r9d,SY_BYTE
    jne 1f
    mov ecx,2
1:  cmp r9d,SY_WORD
    jne 2f
    mov ecx,4
2:  lea rax,[rsi+rcx]
    cmp rax,rbp
    ja .Lim_bad
    call .Lim_parse_hex
    cmp r9d,SY_INDEX
    je .Lsy_read_field
    mov [r8],al
    cmp r9d,SY_BYTE
    je .Lsy_read_field
    mov [r8],ax
    cmp r9d,SY_WORD
    je .Lsy_read_field
    cmp r9d,SY_QUAD
    jne 3f
    mov [r8+4],eax
    lea rax,[rsi+8]
    cmp rax,rbp
    ja .Lim_bad
    call .Lim_parse_u32
3:  mov [r8],eax
    jmp .Lsy_read_field
.Lsy_read_word:
    lea rdx,[rip+sy_words]
    mov rbx,rsi
1:  cmp byte ptr [rdx],0
    je .Lim_bad
    cmp [rdx],r9b
    jne 2f
    mov rsi,rbx
    lea rdi,[rdx+2]
    call .Lsy_match
    je 3f
2:  add rdx,16
    jmp 1b
3:  mov al,[rdx+1]
    cmp r9d,SY_BIND
    jne 4f
    shl al,4
4:  or [r8],al
    jmp .Lsy_read_field
.Lsy_read_name:
    cmp rsi,rbp
    jae .Lim_bad
    lodsb
    cmp al,64
    je .Lsy_read_ref
    cmp al,61
    jne .Lim_bad
    mov rcx,rbp
    sub rcx,rsi
    jbe .Lim_bad
    cmp rcx,r8
    ja .Lim_bad
    mov rdi,r14
    rep movsb
    jmp .Lsy_done
.Lsy_read_ref:
    lea rax,[rsi+8]
    cmp rax,rbp
    jne .Lim_bad
    call .Lim_parse_u32
    mov [r14+4],eax
.Lsy_done:
    cmp rsi,rbp
    jne .Lim_bad
    movzx eax,byte ptr [r11+12]
    add r14,rax
    jmp .Lim_row

# Match a zero-terminated spelling against the next whole token. Return
# ZF=1 at the end or before a space. Never read beyond RBP.
.Lsy_match:
    mov al,[rdi]
    test al,al
    jz 2f
    cmp rsi,rbp
    jae 3f
    cmp al,[rsi]
    jne 3f
    inc rsi
    inc rdi
    jmp .Lsy_match
2:  cmp rsi,rbp
    je 4f
    cmp byte ptr [rsi],32
    ret
3:  or eax,1
4:  ret
