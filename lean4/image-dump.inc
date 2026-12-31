# SPDX-License-Identifier: Apache-2.0
# Lossless file-order source. Only metadata and non-executable sections can
# use .hex. Every instruction is regenerated and verified by the renderer.
.include "lean4/amd64-encode.inc"
.include "lean4/amd64-render.inc"
.include "lean4/image-common.inc"
.bss
.balign 8
im_cursor:  .skip 8
im_fixsym:  .skip 4
im_boundary:.skip 4
im_line:    .skip 224
.ifdef LEANASM_COFF
.section .rdata,"dr"
.else
.section .rodata
.endif
im_hexchars: .ascii "0123456789abcdef"
im_quad:    .asciz "\t.quad 0x"
im_asciz:   .asciz "\t.asciz \""
im_long:    .asciz "\t.long 0x"
im_eight:   .asciz "\t.8byte 0x"
im_tfloat:  .asciz "\t.tfloat 0x"
im_byte:    .asciz "\t.byte 0x"
im_word:    .asciz "\t.word 0x"
im_note:    .asciz "\t# "
im_field:   .asciz "\t# fixup "
im_rel32:   .asciz " REL32 "
im_secrel:  .asciz " SECREL "
im_pc32:    .asciz " PC32 "
im_plt32:   .asciz " PLT32 "
.ifdef ELAN_TEXT
im_gg:      .asciz " GOTPCREL "
im_gt:      .asciz " GOTTPOFF "
im_gx:      .asciz " GOTPCRELX "
.endif
im_gotp:    .asciz " REX_GOTPCRELX "
im_tlsgd:   .asciz " TLSGD "
im_tlsld:   .asciz " TLSLD "
im_dtpoff:  .asciz " DTPOFF32 "
.ifdef SCALAR_ELF
im_32s:      .asciz " 32S "
im_tpoff:    .asciz " TPOFF32 "
.endif
.text
.macro im_put name
    lea rsi,[rip+\name]
    call .Lim_put
.endm
.globl lean_asm_image_dump
lean_asm_image_dump:
    im_enter
    call .Lim_layout
    call .Lim_identify
    .ifdef RELOC_TEXT
    call .Lrt_index
    .ifdef PAYLOAD_TEXT
    call .Lpl_index
    .endif
    .endif
    mov rdi,[rip+im_dest]
    lea rsi,[rip+im_coff_tag]
    cmp dword ptr [rip+im_type],IM_COFF
    je 1f
    lea rsi,[rip+im_elf_tag]
1:  call .Lim_put
    mov r12,[rip+im_in]
    xor ebx,ebx                      # current file offset
    mov r14d,[rip+im_count]
    lea r15,[rip+im_sections]
.Lim_region:
    mov eax,[rip+im_size]
    test r14d,r14d
    jz 1f
    mov eax,[r15+IS_START]
1:  mov [rip+im_boundary],eax
.Lim_metadata:
    cmp ebx,[rip+im_boundary]
    je .Lim_section
    ja .Lim_bad
    call .Lim_at
    .ifdef RELOC_TEXT
    lea r10,[rip+rt_map]
    add r10,rbx
    .ifdef PAYLOAD_TEXT
    test byte ptr [r10],128
    jnz .Lpl_payload
    cmp byte ptr [r10],0
    je .Lpl_pad
    .endif
    cmp byte ptr [r10],0
    jne .Lrt_emit
    .endif
    im_put im_data
    mov ecx,[rip+im_boundary]
    sub ecx,ebx
    cmp ecx,32
    jbe 1f
    mov ecx,32
1:
    .ifdef RELOC_TEXT
    mov eax,1
3:  cmp eax,ecx
    jae 5f
    cmp byte ptr [r10+rax],0
    jne 4f
    inc eax
    jmp 3b
4:  mov ecx,eax
5:
    .endif
    lea rax,[rdi+rcx*2+1]
    cmp rax,[rip+im_limit]
    ja .Lim_full
    lea rsi,[rip+im_hexchars]
2:  movzx edx,byte ptr [r12+rbx]
    mov eax,edx
    shr eax,4
    and edx,15
    mov al,[rsi+rax]
    stosb
    mov al,[rsi+rdx]
    stosb
    inc ebx
    dec ecx
    jnz 2b
    mov al,10
    stosb
    jmp .Lim_metadata
.Lim_section:
    call .Lim_at
    test r14d,r14d
    jz .Lim_finish
    im_put im_code
    mov eax,[r15+IS_ID]
    call .Lim_u32
    im_put im_note
    mov rsi,[r15+IS_NAME]
    mov ecx,[r15+IS_LENGTH]
    call .Lim_span
    add ebx,[r15+IS_SIZE]
    mov [rip+im_boundary],ebx
    mov ebx,[r15+IS_START]
    mov r13,[r15+IS_REL]
    mov ebp,[r15+IS_NREL]
.Lim_insn:
    call .Lim_at
    cmp ebx,[rip+im_boundary]
    je .Lim_next
    mov eax,ebx
    sub eax,[r15+IS_START]
    cmp eax,[r15+IS_POOL]
    jae .Lim_instruction
    im_put im_quad
    mov eax,[r12+rbx+4]
    call .Lim_u32
    mov eax,[r12+rbx]
    call .Lim_u32
    add ebx,8
    call .Lim_lf
    jmp .Lim_insn
.Lim_instruction:
    mov r8,[rip+im_next]
    cmp [r8],ebx
    je .Lim_iv_row
    mov [rip+im_cursor],rdi
    lea rdi,[r12+rbx]
    mov esi,[rip+im_boundary]
    sub esi,ebx
    lea rdx,[rip+im_line]
    mov ecx,224
    .ifdef ELAN_TEXT
    call .Lxe_render
    .else
    call lean_asm_render_x64
    .endif
    test eax,eax
    jz .Lim_bad
    add ebx,eax
    mov rdi,[rip+im_cursor]
    im_put im_line
    test ebp,ebp
    jz .Lim_nofix
    call .Lim_fixup
    add eax,[r15+IS_START]
    cmp eax,ebx
    jae .Lim_nofix
    lea esi,[rax+4]
    cmp esi,ebx
    ja .Lim_bad                      # fixup crosses instruction boundary
    mov [rip+im_fixsym],edx
    push rax
    push rcx
    im_put im_field
    mov eax,[rsp+8]
    call .Lim_u32
    pop rcx
    pop rax
    lea rsi,[rip+im_rel32]
    cmp dword ptr [rip+im_type],IM_ELF
    je .Lim_elfnote
    cmp ecx,4
    je .Lim_designator
    lea rsi,[rip+im_secrel]
    jmp .Lim_designator
.Lim_elfnote:
    .ifdef ELAN_TEXT
    lea rsi,[rip+im_gg]
    cmp ecx,9
    je .Lim_designator
    lea rsi,[rip+im_gt]
    cmp ecx,22
    je .Lim_designator
    lea rsi,[rip+im_gx]
    cmp ecx,41
    je .Lim_designator
    .endif
    .ifdef SCALAR_ELF
    lea rsi,[rip+im_32s]
    cmp ecx,11
    je .Lim_designator
    lea rsi,[rip+im_tpoff]
    cmp ecx,23
    je .Lim_designator
    .endif
    lea rsi,[rip+im_pc32]
    cmp ecx,2
    je .Lim_designator
    lea rsi,[rip+im_plt32]
    cmp ecx,4
    je .Lim_designator
    lea rsi,[rip+im_gotp]
    cmp ecx,42
    je .Lim_designator
    lea rsi,[rip+im_tlsgd]
    cmp ecx,19
    je .Lim_designator
    lea rsi,[rip+im_tlsld]
    cmp ecx,20
    je .Lim_designator
    lea rsi,[rip+im_dtpoff]
.Lim_designator:
    call .Lim_put
    mov eax,[rip+im_fixsym]
    call .Lim_symbol
    add r13,10
    cmp dword ptr [rip+im_type],IM_COFF
    je 1f
    add r13,14
1:  dec ebp
    call .Lim_span
    jmp .Lim_insn
.Lim_nofix:
    call .Lim_lf
    jmp .Lim_insn
.Lim_next:
    test ebp,ebp
    jnz .Lim_bad
    im_put im_endcode
    call .Lim_lf
    add r15,IS_BYTES
    dec r14d
    jmp .Lim_region
.Lim_finish:
    mov r8,[rip+im_next]
    cmp dword ptr [r8],0
    jne .Lim_bad
    im_put im_end
    call .Lim_lf
    mov rax,rdi
    sub rax,[rip+im_dest]
    jmp .Lim_leave
.Lim_span:
    lea rax,[rdi+rcx]
    cmp rax,[rip+im_limit]
    ja .Lim_full
    rep movsb
.Lim_lf:
    cmp rdi,[rip+im_limit]
    jae .Lim_full
    mov al,10
    stosb
    ret
.Lim_put:
    lodsb
    test al,al
    jz 1f
    cmp rdi,[rip+im_limit]
    jae .Lim_full
    stosb
    jmp .Lim_put
1:  ret
# Enumerate only the ranges of a positively identified object. Never
# recover from a failed decode by printing bytes or an untyped literal.
.Lim_iv_row:
    mov r8,[rip+im_next]
    mov r9d,[r8+4]
    cmp ebx,r9d
    jae .Lim_bad
    cmp r9d,[rip+im_boundary]
    ja .Lim_bad
    mov eax,[r8+8]
    cmp eax,IV_ASCII
    je .Lim_ascii
    cmp eax,IV_BYTE
    jne .Lim_not_byte
    im_put im_byte
    movzx eax,byte ptr [r12+rbx]
    shl eax,24
    mov ecx,2
    call .Lim_hex_number
    inc ebx
    jmp .Lim_iv_end
.Lim_not_byte:
    cmp eax,IV_LONG
    jne 1f
    im_put im_long
    mov eax,[r12+rbx]
    call .Lim_u32
    add ebx,4
    jmp .Lim_iv_end
1:  cmp eax,IV_PAD
    jne 2f
    im_put im_word
    movzx eax,word ptr [r12+rbx]
    call .Lim_u16
    add ebx,2
    jmp .Lim_iv_end
2:  cmp eax,IV_EXT
    jne 3f
    im_put im_tfloat
    movzx eax,word ptr [r12+rbx+8]
    call .Lim_u16
    jmp 4f
3:  cmp eax,IV_QWORD
    jne .Lim_bad
    im_put im_eight
4:  mov eax,[r12+rbx+4]
    call .Lim_u32
    mov eax,[r12+rbx]
    call .Lim_u32
    add ebx,8
    cmp dword ptr [r8+8],IV_EXT
    jne .Lim_iv_end
    add ebx,2
    jmp .Lim_iv_end
.Lim_ascii:
    im_put im_asciz
1:  cmp ebx,r9d
    jae .Lim_bad
    mov al,[r12+rbx]
    inc ebx
    cmp rdi,[rip+im_limit]
    jae .Lim_full
    test al,al
    jz 2f
    stosb
    jmp 1b
2:  mov al,34
    stosb
.Lim_iv_end:
    call .Lim_lf
    cmp ebx,r9d
    ja .Lim_bad
    je 1f
    call .Lim_at
    jmp .Lim_iv_row
1:  add qword ptr [rip+im_next],12
    jmp .Lim_insn
.Lim_u16:
    shl eax,16
    mov ecx,4
    jmp .Lim_hex_number

.Lim_at:
    mov eax,ebx
.Lim_u32:
    mov ecx,8
.Lim_hex_number:
    lea rdx,[rdi+rcx]
    cmp rdx,[rip+im_limit]
    ja .Lim_full
    mov edx,eax
    lea rsi,[rip+im_hexchars]
1:  rol edx,4
    mov eax,edx
    and eax,15
    mov al,[rsi+rax]
    stosb
    dec ecx
    jnz 1b
    ret
