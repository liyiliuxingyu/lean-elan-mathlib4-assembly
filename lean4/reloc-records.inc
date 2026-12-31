# SPDX-License-Identifier: Apache-2.0
# Encode and decode original-order relocation tables. The layout reader has
# already claimed the file ranges. Keep a separate map from its sorted view.
.bss
.balign 16
rt_map:    .skip IM_MAX
rt_fields: .skip IM_MAX
.ifdef RELOC_Z
    .skip IM_MAX
.include "lean4/elf-compressed.inc"
.endif
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
rt_rel:   .asciz "\t.reloc "
rt_num:   .asciz "\t.count "
rt_gap:   .asciz " "

.macro rt_kind code,width,name
    .byte \code,\width
.Lrt_spell\@:
    .asciz "\name"
    .zero 22-(.-.Lrt_spell\@)
.endm

rt_coff:
    rt_kind 1,8,ADDR64
    rt_kind 2,4,ADDR32
    rt_kind 3,4,ADDR32NB
    rt_kind 4,4,REL32
    rt_kind 11,4,SECREL
    .byte 0
rt_elf:
    rt_kind 1,8,ABS64
    rt_kind 2,4,PC32
    rt_kind 4,4,PLT32
    rt_kind 10,4,ABS32
    rt_kind 11,4,32S
    rt_kind 19,4,TLSGD
    rt_kind 20,4,TLSLD
    rt_kind 21,4,DTPOFF32
    rt_kind 23,4,TPOFF32
    .ifdef ELAN_TEXT
    rt_kind 9,4,GOTPCREL
    rt_kind 22,4,GOTTPOFF
    rt_kind 41,4,GOTPCRELX
    .endif
    rt_kind 42,4,REX_GOTPCRELX
    .byte 0

.text
# EAX relocation type. Return name in RSI, width in ECX.
.Lrt_kind:
    lea rsi,[rip+rt_coff]
    cmp dword ptr [rip+im_type],IM_COFF
    je 1f
    lea rsi,[rip+rt_elf]
1:  movzx ecx,byte ptr [rsi]
    test ecx,ecx
    jz .Lim_bad
    cmp ecx,eax
    je 2f
    add rsi,24
    jmp 1b
2:  movzx ecx,byte ptr [rsi+1]
    add rsi,2
    ret

# Each nonzero record starts with a tag and the one-based target section.
# All target fields must fit in initialized sections without aliasing.
.Lrt_index:
    xor eax,eax
    mov ecx,[rip+im_size]
    lea rdi,[rip+rt_map]
    rep stosb
    mov ecx,[rip+im_size]
    lea rdi,[rip+rt_fields]
    rep stosb
    mov r12,[rip+im_in]
    .ifdef SYMBOL_TEXT
    .ifdef TABLE_TEXT
    call .Ltb_index
    .endif
    call .Lsy_index
    xor eax,eax
    .endif
    cmp dword ptr [rip+im_type],IM_ELF
    je .Lrt_elf
    # Mark each primary COFF symbol. Reject references to auxiliary slots.
    mov rsi,[rip+im_sym]
    mov rdi,rsi
    sub rdi,r12
    lea rdx,[rip+rt_fields]
    add rdi,rdx
1:  cmp eax,[rip+im_nsym]
    je 2f
    ja .Lim_bad
    imul ecx,eax,18
    mov byte ptr [rdi+rcx],2
    movzx edx,byte ptr [rsi+rcx+17]
    lea eax,[rax+rdx+1]
    jmp 1b
2:  lea r13,[r12+20]
    mov r14d,1
    mov ebx,10
.Lrt_coff_row:
    movzx ebp,word ptr [r13+32]
    test ebp,ebp
    jz .Lrt_coff_next
    mov r9d,r14d
    mov r10d,[r13+20]
    mov r11d,[r13+16]
    test r10d,r10d
    jz .Lim_bad
    mov edi,[r13+24]
    test dword ptr [r13+36],0x01000000
    jz 1f
    mov ebp,[r12+rdi]
    dec ebp
    lea rax,[rip+rt_map]
    mov byte ptr [rax+rdi],2
    mov [rax+rdi+1],r9w
    add edi,10
1:  call .Lrt_entries
.Lrt_coff_next:
    add r13,40
    inc r14d
    cmp r14d,[rip+im_nsec]
    jbe .Lrt_coff_row
    ret

.Lrt_elf:
    .ifdef RELOC_Z
    call .Lrz_prepare
    .endif
    mov r13,[rip+im_table]
    mov r14d,1
    mov ebx,24
.Lrt_elf_row:
    cmp r14d,[rip+im_nsec]
    jae .Lrt_done
    add r13,64
    inc r14d
    cmp dword ptr [r13+4],4           # SHT_RELA
    jne .Lrt_elf_row
    call .Lim_rows
    test eax,eax
    jz .Lrt_elf_row
    mov ebp,eax
    mov r9d,[r13+44]
    mov eax,r9d
    shl eax,6
    add rax,[rip+im_table]
    cmp dword ptr [rax+4],8
    je .Lim_bad
    mov r10d,[rax+24]
    mov r11d,[rax+32]
    .ifdef RELOC_Z
    lea rdx,[rip+rz_sections]
    cmp dword ptr [rdx+r9*8],0
    je 1f
    mov r10d,[rdx+r9*8]
    mov r11d,[rdx+r9*8+4]
1:
    .endif
    mov edi,[r13+24]
    call .Lrt_entries
    jmp .Lrt_elf_row
.Lrt_done:
    ret

# EDI table offset, EBP count, EBX stride. R9D target id, R10D raw file
# start and R11D size. Original relocation order may differ from code order.
.Lrt_entries:
    lea rax,[rip+rt_map]
    mov byte ptr [rax+rdi],1
    mov [rax+rdi+1],r9w
    lea rdx,[r12+rdi]
    cmp ebx,24
    je 1f
    mov eax,[rdx+4]
    cmp eax,[rip+im_nsym]
    jae .Lim_bad
    imul eax,eax,18
    add rax,[rip+im_sym]
    sub rax,r12
    lea rcx,[rip+rt_fields]
    cmp byte ptr [rcx+rax],2
    jne .Lim_bad
    movzx eax,word ptr [rdx+8]
    jmp 2f
1:  cmp dword ptr [rdx+4],0
    jne .Lim_bad
    mov eax,[rdx+12]
    test eax,eax
    jz .Lim_bad
    cmp eax,[rip+im_nsym]
    jae .Lim_bad
    mov eax,[rdx+8]
2:  call .Lrt_kind
    mov eax,[rdx]
    mov esi,r11d
    sub esi,eax
    jb .Lim_bad
    cmp esi,ecx
    jb .Lim_bad
    add eax,r10d
    lea rsi,[rip+rt_fields]
    cmp ecx,8
    je 3f
    cmp dword ptr [rsi+rax],0
    jne .Lim_bad
    mov dword ptr [rsi+rax],-1
    jmp 4f
3:  cmp qword ptr [rsi+rax],0
    jne .Lim_bad
    mov qword ptr [rsi+rax],-1
4:
    .ifdef PAYLOAD_TEXT
    mov [rsi+rax],cl                # mark the first byte with the field width
    .endif
    add edi,ebx
    dec ebp
    jnz .Lrt_entries
    ret

# Emit an explicit row instead of .hex. The range reader has already
# checked record size, field width and symbol classification.
.Lrt_emit:
    lea rbp,[rip+rt_map]
    add rbp,rbx
    cmp byte ptr [rbp],2
    .ifdef SYMBOL_TEXT
    ja .Lsy_emit
    .endif
    je .Lrt_count
    im_put rt_rel
    movzx eax,word ptr [rbp+1]
    call .Lim_u32
    im_put rt_gap
    mov eax,[r12+rbx]
    call .Lim_u32
    im_put rt_gap
    cmp dword ptr [rip+im_type],IM_ELF
    je .Lrt_emit_elf
    mov r13d,[r12+rbx+4]
    mov eax,r13d
    call .Lim_u32
    im_put rt_gap
    movzx eax,word ptr [r12+rbx+8]
    add ebx,10
    jmp .Lrt_emit_name
.Lrt_emit_elf:
    mov r13d,[r12+rbx+12]
    mov eax,r13d
    call .Lim_u32
    im_put rt_gap
    mov eax,[r12+rbx+20]
    call .Lim_u32
    mov eax,[r12+rbx+16]
    call .Lim_u32
    im_put rt_gap
    mov eax,[r12+rbx+8]
    add ebx,24
.Lrt_emit_name:
    call .Lrt_kind
    call .Lim_put
    im_put im_note
    mov eax,r13d
    call .Lim_symbol
    test ecx,ecx
    jz .Lim_bad
    call .Lim_span
    jmp .Lim_metadata
.Lrt_count:
    im_put rt_num
    movzx eax,word ptr [rbp+1]
    call .Lim_u32
    im_put rt_gap
    mov eax,[r12+rbx]
    call .Lim_u32
    call .Lim_lf
    add ebx,10
    jmp .Lim_metadata

# Parse the numeric fields and the type token. The mandatory canonical
# second pass also verifies the given owner, symbol and instruction notes.
.Lrt_parse:
    cmp esi,24
    jb .Lim_bad
    cmp byte ptr [rbx+6],32
    jne .Lim_bad
    cmp byte ptr [rbx+15],32
    jne .Lim_bad
    lea rsi,[rbx+7]
    call .Lim_parse_u32
    test eax,eax
    jz .Lim_bad
    cmp eax,IM_NSEC
    ja .Lim_bad
    inc rsi
    call .Lim_parse_u32
    lea rcx,[r14+10]
    cmp rcx,[rip+im_limit]
    ja .Lim_full
    mov [r14],eax
    cmp dword ptr [rbx],0x756f632e   # .cou
    je .Lrt_parse_count
    cmp word ptr [rbx+4],0x636f      # oc
    jne .Lim_bad
    lea rax,[rbx+35]
    cmp rbp,rax
    jb .Lim_bad
    cmp byte ptr [rbx+24],32
    jne .Lim_bad
    cmp byte ptr [rbx+33],32
    jne .Lim_bad
    inc rsi
    call .Lim_parse_u32
    inc rsi
    cmp dword ptr [rip+im_tag],IM_ELF
    je .Lrt_parse_elf
    mov [r14+4],eax
    lea r8,[rip+rt_coff]
    call .Lrt_code
    mov [r14+8],ax
    add r14,10
    jmp .Lim_row
.Lrt_parse_elf:
    lea rdx,[rbx+52]
    cmp rbp,rdx
    jb .Lim_bad
    cmp byte ptr [rbx+50],32
    jne .Lim_bad
    lea rdx,[r14+24]
    cmp rdx,[rip+im_limit]
    ja .Lim_full
    mov dword ptr [r14+4],0
    mov [r14+12],eax
    call .Lim_parse_u32
    mov [r14+20],eax
    call .Lim_parse_u32
    mov [r14+16],eax
    inc rsi
    lea r8,[rip+rt_elf]
    call .Lrt_code
    mov [r14+8],eax
    add r14,24
    jmp .Lim_row
.Lrt_parse_count:
    cmp rsi,rbp
    jne .Lim_bad
    cmp word ptr [rbx+4],0x746e      # nt
    jne .Lim_bad
    cmp dword ptr [rip+im_tag],IM_COFF
    jne .Lim_bad
    cmp eax,65536
    jb .Lim_bad
    mov dword ptr [r14+4],0
    mov word ptr [r14+8],0
    add r14,10
    jmp .Lim_row

# Match exactly one complete token, ending before a tab or comment.
.Lrt_code:
    mov r10,rbp
    sub r10,rsi
    cmp r10,21
    ja .Lim_bad
1:  movzx eax,byte ptr [r8]
    test eax,eax
    jz .Lim_bad
    xor ecx,ecx
2:  mov dl,[rsi+rcx]
    cmp dl,[r8+rcx+2]
    jne 3f
    inc ecx
    cmp ecx,r10d
    jb 2b
    cmp byte ptr [r8+rcx+2],0
    je 4f
3:  add r8,24
    jmp 1b
4:  ret
