# SPDX-License-Identifier: Apache-2.0
# Emit sections in their original order, except for function-local constants.
.Lef_section:
    mov eax,[r13+4]
    cmp eax,EF_ADDRSIG
    je .Lef_emit_sig
    cmp eax,1
    je 1f
    cmp eax,8
    jne .Lrc_ret
1:  mov eax,[r13]
    call .Lef_name
    cmp qword ptr [r13+48],0
    je .Lrc_bad
    mov rax,[r13+56]
    cmp rax,32
    ja .Lrc_bad
    lea rdx,[rax-1]
    test rdx,rax
    jnz .Lrc_bad
    cmp eax,2
    je .Lrc_bad
    lea rax,[rip+ef_pool_flag]
    cmp byte ptr [rax+r12],0
    jne .Lrc_ret
    rcput rc_newline
    test byte ptr [r13+8],4
    jz .Lef_prepare_data
    cmp dword ptr [r13+4],1
    jne .Lrc_bad
    cmp qword ptr [r13+32],0
    je .Lrc_bad
    call .Lef_emit_pool
.Lef_prepare_data:
    mov r14,[rip+ef_data]
    add r14,[r13+24]
    mov r15,r14
    add r15,[r13+32]
    xor ebp,ebp
    xor edx,edx
    lea rax,[rip+ef_rela]
    mov rax,[rax+r12*8]
    test rax,rax
    jz 1f
    mov rbp,[rip+ef_data]
    add rbp,[rax+24]
    mov rdx,rbp
    add rdx,[rax+32]
1:  mov [rip+rc_endrel],rdx
    lea rax,[rip+ef_head]
    mov r10d,[rax+r12*4]
    mov [rip+ef_label],r10d
    test r10d,r10d
    jz 2f
    ef_symbol r11,r10
    cmp qword ptr [r11+8],0
    jne 2f
    mov al,[r11+4]
    and al,15
    cmp al,1
    jne 2f
    # Register the first object symbol before changing sections. Otherwise
    # LLVM may reorder the local ELF symbol table.
    call .Lef_object_type
2:  call .Lef_directive
    cmp qword ptr [r13+48],1
    jbe 3f
    call .Lef_align
3:  rcput rc_sec
    mov eax,r12d
    call .Lrc_number
    rcput rc_colon
    mov r10d,[rip+ef_label]
    test r10d,r10d
    jz 4f
    ef_symbol r11,r10
    cmp qword ptr [r11+8],0
    jne 4f
    call .Lef_take_label
4:  test byte ptr [r13+8],4
    jz 5f
    cmp dword ptr [rip+ef_label],0
    jne .Lrc_bad
    jmp .Lrc_code
5:  cmp dword ptr [r13+4],8
    jne .Lef_data
    cmp dword ptr [rip+ef_label],0
    jne .Lrc_bad
    cmp qword ptr [r13+32],0
    je .Lrc_ret
    rcput ef_zero
    mov eax,[r13+32]
    call .Lrc_number
    rcput rc_newline
    ret
.Lef_take_label:
    call .Lef_label
    lea rax,[rip+ef_next]
    mov eax,[rax+r10*4]
    mov [rip+ef_label],eax
    ret

.Lef_directive:
    rcput ef_section
    mov eax,[r13]
    call .Lef_lookup
    call .Lrc_text
    rcput ef_flags
    mov rax,[r13+8]
    test rax,rax
    jz 2f
    lea rsi,[rip+ef_a]
    cmp rax,2
    je 1f
    lea rsi,[rip+ef_aw]
    cmp rax,3
    je 1f
    lea rsi,[rip+ef_ax]
    cmp rax,6
    je 1f
    lea rsi,[rip+ef_am]
    cmp rax,0x12
    je 1f
    lea rsi,[rip+ef_ams]
    cmp rax,0x32
    jne .Lrc_bad
1:  call .Lrc_text
2:  lea rsi,[rip+ef_prog]
    cmp dword ptr [r13+4],8
    jne 3f
    lea rsi,[rip+ef_nobits]
3:  call .Lrc_text
    mov rax,[r13+56]
    test rax,rax
    jz 4f
    rcchar 44
    call .Lrc_number
4:  rcput rc_newline
    ret
.Lef_align:
    rcput ef_align
    bsf eax,[r13+48]
    jz .Lrc_bad
    call .Lrc_number
    rcput rc_newline
    ret

.Lef_emit_pool:
    mov ecx,[rip+ef_fun]
    inc dword ptr [rip+ef_fun]
    lea rax,[rip+ef_pool_head]
    mov eax,[rax+rcx*4]
    test eax,eax
    jz .Lrc_ret
    push r13
.Lef_pool_one:
    mov [rip+ef_pool_item],eax
    ef_symbol rbx,rax
    movzx edx,word ptr [rbx+6]
    ef_header r13,rdx
    call .Lef_directive
    cmp qword ptr [rbx+8],0
    jne 1f
    call .Lef_align
1:  mov eax,[rbx]
    call .Lef_lookup
    call .Lrc_text
    rcput rc_colon
    mov rax,[rip+ef_data]
    add rax,[r13+24]
    mov rdx,[r13+32]
    mov ecx,[rip+ef_pool_item]
    lea r8,[rip+ef_next]
    mov ecx,[r8+rcx*4]
    test ecx,ecx
    jz 2f
    ef_symbol r8,rcx
    mov rdx,[r8+8]
2:  add rdx,rax
    add rax,[rbx+8]
    call .Lef_literals
    dec dword ptr [rip+ef_pending]
    mov ecx,[rip+ef_pool_item]
    lea rax,[rip+ef_pool_next]
    mov eax,[rax+rcx*4]
    test eax,eax
    jnz .Lef_pool_one
    pop r13
    ret

# Merge the ordered RELA stream and sorted symbol offsets. Emit literal
# bytes only for non-executable data between symbols and relocations.
.Lef_data:
    xor ebx,ebx
.Lef_data_next:
    mov eax,[r13+32]
    cmp rbp,[rip+rc_endrel]
    jae 1f
    mov edx,[rbp]
    cmp edx,eax
    jae .Lrc_bad
    mov eax,edx
1:  mov r10d,[rip+ef_label]
    test r10d,r10d
    jz 2f
    ef_symbol r11,r10
    mov edx,[r11+8]
    cmp edx,eax
    cmovb eax,edx
2:  cmp eax,ebx
    jb .Lrc_bad
    je .Lef_data_at
    mov [rip+ef_stop],eax
    lea rdx,[r14+rax]
    lea rax,[r14+rbx]
    call .Lef_literals
    mov ebx,[rip+ef_stop]
    jmp .Lef_data_next
.Lef_data_at:
    test r10d,r10d
    jz 1f
    cmp ebx,[r11+8]
    jne 1f
    call .Lef_take_label
    jmp .Lef_data_next
1:  cmp rbp,[rip+rc_endrel]
    jae .Lrc_ret
    mov eax,[r13+32]
    sub eax,ebx
    cmp dword ptr [rbp+8],1
    je 2f
    cmp dword ptr [rbp+8],2
    jne .Lrc_bad
    cmp eax,4
    jb .Lrc_bad
    cmp dword ptr [r14+rbx],0
    jne .Lrc_bad
    add ebx,4
    rcput ef_long
    jmp 3f
2:  cmp eax,8
    jb .Lrc_bad
    cmp qword ptr [r14+rbx],0
    jne .Lrc_bad
    add ebx,8
    rcput ef_quad
3:  mov eax,[rbp+12]
    xor edx,edx
    call .Lef_ref
    mov rax,[rbp+16]
    call .Lrc_delta
    cmp dword ptr [rbp+8],2
    jne 4f
    rcput ef_minus
4:  rcput rc_newline
    add rbp,24
    jmp .Lef_data_next

# Emit [RAX,RDX). Match the original emitter's string escaping and line width.
.Lef_literals:
    cmp rax,rdx
    ja .Lrc_bad
    je .Lrc_ret
    mov r8,rax
    mov r9,rdx
1:  cmp byte ptr [rax],0
    jne .Lef_nonzero
    inc rax
    cmp rax,r9
    jb 1b
    rcput ef_zero
    mov rax,r9
    sub rax,r8
    call .Lrc_number
    rcput rc_newline
    ret
.Lef_nonzero:
    mov rax,r9
    sub rax,r8
    sub rax,4
    cmp rax,1020
    ja .Lef_bytes
    cmp byte ptr [r9-1],0
    jne .Lef_bytes
    mov rcx,r8
1:  movzx eax,byte ptr [rcx]
    sub eax,32
    cmp eax,94
    ja .Lef_bytes
    inc rcx
    lea rax,[rcx+1]
    cmp rax,r9
    jb 1b
    rcput ef_asciz
2:  mov al,[r8]
    test al,al
    jz 5f
    cmp al,34
    je 3f
    cmp al,92
    jne 4f
3:  rcchar 92
4:  rcchar al
    inc r8
    jmp 2b
5:  rcput ef_quote
    ret
.Lef_bytes:
    lea r11,[rip+ef_digits]
1:  rcput ef_byte
    mov r10d,16
2:  rcput ef_hex
    movzx eax,byte ptr [r8]
    mov edx,eax
    shr eax,4
    and edx,15
    mov al,[r11+rax]
    mov dl,[r11+rdx]
    rcchar al
    rcchar dl
    inc r8
    cmp r8,r9
    jae 3f
    dec r10d
    jz 3f
    rcput ef_comma
    jmp 2b
3:  rcput rc_newline
    cmp r8,r9
    jb 1b
    ret

.Lef_emit_sig:
    mov r14,[rip+ef_data]
    add r14,[r13+24]
    mov r15,r14
    add r15,[r13+32]
    rcput ef_sig
1:  cmp r14,r15
    jae .Lrc_ret
    xor ebx,ebx
    xor ecx,ecx
2:  cmp r14,r15
    jae .Lrc_bad
    cmp ecx,28
    ja .Lrc_bad
    movzx edx,byte ptr [r14]
    inc r14
    mov eax,edx
    and eax,127
    cmp ecx,28
    jne 3f
    cmp eax,15
    ja .Lrc_bad
3:  shl eax,cl
    or ebx,eax
    add ecx,7
    test edx,128
    jnz 2b
    rcput ef_sig_sym
    mov eax,ebx
    xor edx,edx
    call .Lef_ref
    rcput rc_newline
    jmp 1b
