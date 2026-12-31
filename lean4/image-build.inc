# SPDX-License-Identifier: Apache-2.0
# Reconstruct the complete object without the original binary. The offset
# column fixes every instruction boundary. Re-read the completed section
# headers and require an exact match with all .code/.endcode intervals.
.ifndef PACK_FIXED
.include "lean4/image-common.inc"
.endif
.bss
.balign 16
im_expected: .skip IM_NSEC*16
im_marks:    .skip IV_BYTES
im_encoded:  .skip 16
im_reference:.skip 32
im_nexp:     .skip 4
im_active:   .skip 4
im_tag:      .skip 4
.text
.globl lean_asm_image_build
lean_asm_image_build:
    im_enter
    mov dword ptr [rip+lean_asm_error_line],1
    mov r12,rdi                      # source cursor
    lea rdi,[rip+im_marks]
    mov ecx,IV_BYTES/8
    xor eax,eax
    rep stosq
    mov rdi,r12
    lea r13,[rdi+rsi]                # end of source
    mov r14,[rip+im_dest]            # next object byte
    mov dword ptr [rip+im_nexp],0
    mov dword ptr [rip+im_active],0
    cmp rsi,14
    jb .Lim_bad
    cmp byte ptr [r12+9],67
    jne 1f
    mov dword ptr [rip+im_tag],IM_COFF
    lea rsi,[rip+im_coff_tag]
    mov ecx,14
    jmp 2f
1:  mov dword ptr [rip+im_tag],IM_ELF
    lea rsi,[rip+im_elf_tag]
    mov ecx,13
2:  repe cmpsb
    jne .Lim_bad
    mov r12,rdi
.Lim_row:
    inc dword ptr [rip+lean_asm_error_line]
    mov rsi,r12
    mov rax,r13
    sub rax,r12
    cmp rax,11
    jb .Lim_bad
    call .Lim_parse_u32
    mov rdx,r14
    sub rdx,[rip+im_dest]
    cmp rax,rdx
    jne .Lim_bad
    cmp byte ptr [rsi],9
    jne .Lim_bad
    lea rbx,[rsi+1]                  # body start
    mov r12,rbx
    xor ebp,ebp
1:  cmp r12,r13
    jae .Lim_bad
    mov al,[r12]
    inc r12
    cmp al,10
    je 3f
    cmp al,9
    je 1b
    cmp al,32
    jb .Lim_bad
    cmp al,126
    ja .Lim_bad
    cmp al,35                        # # begins a comment
    jne 1b
    test rbp,rbp
    jnz 1b
    lea rbp,[r12-1]
    jmp 1b
3:  test rbp,rbp
    jnz 4f
    lea rbp,[r12-1]
4:  cmp rbp,rbx
    jbe .Lim_bad
    mov al,[rbp-1]
    cmp al,9
    je 5f
    cmp al,32
    jne .Lim_body
5:  dec rbp
    jmp 4b
.Lim_body:
    mov rsi,rbp
    sub rsi,rbx
    cmp rsi,131072
    ja .Lim_bad
    cmp dword ptr [rip+im_active],0
    jne .Lim_opcode
    cmp esi,4
    jb .Lim_bad
    cmp dword ptr [rbx],0x646e652e   # .end
    je .Lim_end
    cmp dword ptr [rbx],0x646f632e   # .code
    je .Lim_open
    .ifdef RELOC_TEXT
    cmp dword ptr [rbx],0x6c65722e   # .rel
    je .Lrt_parse
    cmp dword ptr [rbx],0x756f632e   # .cou
    je .Lrt_parse
    .endif
    .ifdef PAYLOAD_TEXT
    jmp .Lsy_parse
    .endif
    .ifdef SYMBOL_TEXT
    cmp dword ptr [rbx],0x7865682e   # .hex
    jne .Lsy_parse
    .endif
    cmp esi,7
    jb .Lim_bad
    cmp esi,69                       # 32 bytes per .hex line
    ja .Lim_bad
    cmp dword ptr [rbx],0x7865682e
    jne .Lim_bad
    cmp byte ptr [rbx+4],32
    jne .Lim_bad
    test esi,1
    jz .Lim_bad
    lea rsi,[rbx+5]
.Lim_bytes:
    cmp r14,[rip+im_limit]
    jae .Lim_full
    call .Lim_nibble
    shl al,4
    mov dl,al
    call .Lim_nibble
    or al,dl
    mov [r14],al
    inc r14
    cmp rsi,rbp
    jb .Lim_bytes
    jmp .Lim_row
.Lim_open:
    cmp esi,14
    jne .Lim_bad
    cmp word ptr [rbx+4],0x2065
    jne .Lim_bad
    mov eax,[rip+im_nexp]
    cmp eax,IM_NSEC
    jae .Lim_bad
    shl eax,4
    lea r15,[rip+im_expected]
    add r15,rax
    mov rax,r14
    sub rax,[rip+im_dest]
    mov [r15],eax
    lea rsi,[rbx+6]
    call .Lim_parse_u32
    mov [r15+8],eax
    mov dword ptr [r15+12],0
    mov dword ptr [rip+im_active],1
    jmp .Lim_row
.Lim_opcode:
# Preserve the type and the exact interval of every inline-data row.
# No row may bypass .code or alter the offsets of a different image.
.Lim_inline_row:
    cmp esi,10
    jb .Lim_normal_op
    mov r8,[rbx]
    movabs rax,0x783020676e6f6c2e    # .long 0x
    cmp r8,rax
    je .Lim_long
    movabs rax,0x783020657479622e    # .byte 0x
    cmp r8,rax
    je .Lim_byte
    movabs rax,0x78302064726f772e    # .word 0x
    cmp r8,rax
    je .Lim_word
    movabs rax,0x302065747962382e    # .8byte 0x
    cmp r8,rax
    je .Lim_eight
    movabs rax,0x2074616f6c66742e    # .tfloat 0x
    cmp r8,rax
    je .Lim_tfloat
    movabs rax,0x22207a696373612e    # .asciz "
    cmp r8,rax
    jne .Lim_normal_op
    cmp byte ptr [rbx+rsi-1],34
    jne .Lim_bad
    lea r9d,[rsi-8]                  # bytes between quotes, plus NUL
    mov r8d,IV_ASCII
    call .Lim_mark
    lea rsi,[rbx+8]
    lea ecx,[r9-1]
    mov rdi,r14
1:  lodsb
    cmp al,32
    jb .Lim_bad
    cmp al,34
    je .Lim_bad
    cmp al,92
    je .Lim_bad
    stosb
    dec ecx
    jnz 1b
    mov byte ptr [rdi],0
    add r14,r9
    jmp .Lim_row
.Lim_byte:
    cmp esi,10
    jne .Lim_bad
    mov r9d,1
    mov r8d,IV_BYTE
    call .Lim_mark
    lea rsi,[rbx+8]
    mov ecx,2
    call .Lim_parse_hex
    mov [r14],al
    inc r14
    jmp .Lim_row
.Lim_word:
    cmp esi,12
    jne .Lim_bad
    mov r9d,2
    mov r8d,IV_PAD
    call .Lim_mark
    lea rsi,[rbx+8]
    mov ecx,4
    call .Lim_parse_hex
    mov [r14],ax
    add r14,2
    jmp .Lim_row
.Lim_long:
    cmp esi,16
    jne .Lim_bad
    mov r9d,4
    mov r8d,IV_LONG
    call .Lim_mark
    lea rsi,[rbx+8]
    call .Lim_parse_u32
    mov [r14],eax
    add r14,4
    jmp .Lim_row
.Lim_eight:
    cmp esi,25
    jne .Lim_bad
    cmp byte ptr [rbx+8],120
    jne .Lim_bad
    mov r9d,8
    mov r8d,IV_QWORD
    call .Lim_mark
    lea rsi,[rbx+9]
    jmp .Lim_two_words
.Lim_tfloat:
    cmp esi,30
    jne .Lim_bad
    cmp word ptr [rbx+8],0x7830
    jne .Lim_bad
    mov r9d,10
    mov r8d,IV_EXT
    call .Lim_mark
    lea rsi,[rbx+10]
    mov ecx,4
    call .Lim_parse_hex
    mov [r14+8],ax
.Lim_two_words:
    call .Lim_parse_u32
    mov [r14+4],eax
    call .Lim_parse_u32
    mov [r14],eax
    add r14,r9
    jmp .Lim_row

# R8D type, R9D size (nonzero). Coalesce only adjacent like-typed rows.
.Lim_mark:
    lea rax,[r14+r9]
    cmp rax,[rip+im_limit]
    ja .Lim_full
    mov rdx,r14
    sub rdx,[rip+im_dest]
    lea rdi,[rip+im_marks]
    mov ecx,IV_COUNT
1:  cmp dword ptr [rdi+8],0
    je 2f
    cmp [rdi+8],r8d
    jne 3f
    cmp [rdi+4],edx
    je 4f
3:  add rdi,12
    dec ecx
    jnz 1b
    jmp .Lim_bad
2:  mov [rdi],edx
    mov [rdi+8],r8d
4:  add edx,r9d
    mov [rdi+4],edx
    ret

.Lim_normal_op:
    cmp esi,24
    jne 1f
    movabs rax,0x783020646175712e    # .quad 0x
    cmp [rbx],rax
    je .Lim_quad
1:  cmp esi,8
    jne .Lim_encode
    cmp dword ptr [rbx],0x646e652e
    jne .Lim_encode
    cmp dword ptr [rbx+4],0x65646f63 # .endcode
    jne .Lim_bad
    mov rax,r14
    sub rax,[rip+im_dest]
    sub eax,[r15]
    jbe .Lim_bad
    mov [r15+4],eax
    inc dword ptr [rip+im_nexp]
    mov dword ptr [rip+im_active],0
    jmp .Lim_row
.Lim_quad:
    # Only a contiguous data prefix is allowed. Layout revalidation
    # below checks the same size using the reconstructed COFF symbols.
    mov rax,r14
    sub rax,[rip+im_dest]
    sub eax,[r15]
    cmp eax,[r15+12]
    jne .Lim_bad
    cmp eax,64
    jae .Lim_bad
    lea rax,[r14+8]
    cmp rax,[rip+im_limit]
    ja .Lim_full
    lea rsi,[rbx+8]
    call .Lim_parse_u32
    mov [r14+4],eax
    call .Lim_parse_u32
    mov [r14],eax
    add r14,8
    add dword ptr [r15+12],8
    jmp .Lim_row
.Lim_encode:
    mov rdi,rbx
    lea rdx,[rip+im_encoded]
    lea rcx,[rip+im_reference]
    .ifdef ELAN_TEXT
    call .Lxe_encode
    .else
    call lean_asm_encode_x64
    .endif
    test eax,eax
    jz .Lim_bad
    cmp dword ptr [rip+im_reference+8],0
    jne .Lim_bad                     # numeric operands, no unresolved names
    mov ecx,eax
    lea rsi,[rip+im_encoded]
    mov rdi,r14
    add r14,rax
    cmp r14,[rip+im_limit]
    ja .Lim_full
    rep movsb
    jmp .Lim_row
.Lim_end:
    cmp esi,4
    jne .Lim_bad
    cmp r12,r13
    jne .Lim_bad
    mov rdi,[rip+im_dest]
    mov rsi,r14
    sub rsi,rdi
    call .Lim_layout
    call .Lim_identify
    mov rsi,[rip+im_next]
    lea rdi,[rip+im_marks]
    mov ecx,IV_BYTES
    repe cmpsb
    jne .Lim_bad
    mov eax,[rip+im_tag]
    cmp eax,[rip+im_type]
    jne .Lim_bad
    mov ecx,[rip+im_nexp]
    cmp ecx,[rip+im_count]
    jne .Lim_bad
    lea rsi,[rip+im_sections]
    lea rdi,[rip+im_expected]
1:  test ecx,ecx
    jz 2f
    mov rax,[rdi]
    cmp [rsi+IS_START],rax           # start and length
    jne .Lim_bad
    mov eax,[rdi+8]
    cmp [rsi+IS_ID],eax
    jne .Lim_bad
    mov eax,[rdi+12]
    cmp [rsi+IS_POOL],eax
    jne .Lim_bad
    add rdi,16
    add rsi,IS_BYTES
    dec ecx
    jmp 1b
2:  mov rax,[rip+im_size]
    jmp .Lim_leave
.Lim_parse_u32:
    mov ecx,8
.Lim_parse_hex:
    xor edx,edx
1:  call .Lim_nibble
    shl edx,4
    or edx,eax
    dec ecx
    jnz 1b
    mov eax,edx
    ret
.Lim_nibble:
    movzx eax,byte ptr [rsi]
    inc rsi
    sub eax,48
    cmp eax,9
    jbe 1f
    sub eax,49                       # lowercase a..f
    cmp eax,5
    ja .Lim_bad
    add eax,10
1:  ret
