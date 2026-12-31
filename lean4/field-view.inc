# SPDX-License-Identifier: Apache-2.0
# Read-only view of a canonical .field64 dump. Enter only after the original
# object has passed the complete dump -> build -> byte comparison.
.ifndef PAYLOAD_TEXT
.error "FIELD_VIEW requires PAYLOAD_TEXT"
.endif
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
fv_list:    .asciz "list"
fv_all:     .asciz "list-all"
fv_magic:   .ascii "LEANVIEW"
fv_columns: .ascii "# offset\tbytes\tinstruction or directive\n"
.equ FV_COLUMNS_LEN,.-fv_columns
fv_digits:  .ascii "0123456789abcdef"
.bss
.balign 8
fv_scratch: .skip 8
fv_flag:    .skip 4

.text
.Lfv_list:
    mov dword ptr [rip+fv_flag],1
    jmp .Lrt_dump
.Lfv_all:
    mov edi,RT_LIMIT
    call .Lpie_reserve
    mov [rip+fv_scratch],rax
    mov dword ptr [rip+fv_flag],1
    jmp .Lta_dump

.Lfv_single:
    mov edi,TA_LIMIT
    call .Lpie_reserve
    mov r8,rax
    lea r9,[rax+TA_LIMIT]
    mov rdi,[rip+rt_data]
    mov rsi,[rip+rt_size]
    mov rdx,[rip+rt_text]
    mov rcx,[rip+rt_len]
    call .Lfv_render
    mov rsi,r8
    mov rdx,rax
    jmp .Lrt_write

# R12/RBX point to the original bytes. Copy the verified text aside because
# the human-readable view may be longer. No file is opened until every
# record fits and the input stream has been consumed exactly.
.Lfv_batch:
    mov rdi,[rip+fv_scratch]
    lea rsi,[r14+4]
    mov ecx,[r14]
    rep movsb
    mov rdi,r12
    mov rsi,rbx
    mov rdx,[rip+fv_scratch]
    mov ecx,[r14]
    lea r8,[r14+4]
    mov r9,r15
    call .Lfv_render
    mov [r14],eax
    ret

# Internal ABI: RDI/RSI raw object and length, RDX/RCX text and length,
# R8/R9 output range. Return length in RAX and start in R8.
.Lfv_render:
    push rbp
    push rbx
    push r12
    push r13
    push r14
    push r15
    push r8
    mov r14,rdi
    mov r15,rsi
    mov r12,rdx
    lea r13,[rdx+rcx]
    mov rbp,r9
    mov rbx,r8
    mov r8d,2                          # first line, outside, inside = 2, 0, 1
.Lfv_line:
    mov rdi,r12
    mov rcx,r13
    sub rcx,rdi
    jz .Lfv_done
    jb .Lrt_invalid
    mov al,10
    repne scasb
    jne .Lrt_invalid
    mov r11,rdi                        # byte after LF
    mov rcx,r11
    sub rcx,r12
    cmp r8d,2
    je .Lfv_comment
    cmp rcx,16
    jb .Lfv_short
    cmp dword ptr [r12+9],0x646f632e   # .cod
    jne .Lfv_end
    cmp word ptr [r12+13],0x2065       # e and a space
    jne .Lfv_end
    test r8d,r8d
    jnz .Lrt_invalid
    mov r8d,1
    jmp .Lfv_comment
.Lfv_end:
    cmp rcx,18
    jne .Lfv_short
    cmp dword ptr [r12+9],0x646e652e   # .end
    jne .Lfv_short
    cmp dword ptr [r12+13],0x65646f63  # code
    jne .Lfv_short
    cmp r8d,1
    jne .Lrt_invalid
    xor r8d,r8d
    jmp .Lfv_comment
.Lfv_short:
    test r8d,r8d
    jz .Lfv_next
    mov rsi,r12
    call .Lfv_offset
    mov r9d,eax
    mov rsi,r11
    call .Lfv_offset
    cmp rax,r15
    ja .Lrt_invalid
    sub eax,r9d
    lea edx,[rax-1]
    cmp edx,14
    jbe .Lfv_width
    # A .code region can contain an inline, NUL-terminated attribution.
    # Keep the architectural 15-byte maximum for real instructions.
    test eax,eax
    jz .Lrt_invalid
    lea rdx,[r12+17]
    cmp rdx,r11
    ja .Lrt_invalid
    cmp dword ptr [r12+9],0x6373612e   # .asc
    jne .Lrt_invalid
    cmp word ptr [r12+13],0x7a69       # iz
    jne .Lrt_invalid
    cmp word ptr [r12+15],0x2220       # space, opening quote
    jne .Lrt_invalid
.Lfv_width:
    mov r10d,eax
    mov rcx,r11
    sub rcx,r12
    lea rax,[rcx+r10*2+1]
    add rax,rbx
    cmp rax,rbp
    ja .Lpie_mem_bad
    mov rsi,r12
    mov rdi,rbx
    mov ecx,9
    rep movsb                          # printed offset and tab
    lea rdx,[r14+r9]
    lea r9,[rip+fv_digits]
.Lfv_hex:
    movzx ecx,byte ptr [rdx]
    inc rdx
    mov eax,ecx
    shr eax,4
    mov al,[r9+rax]
    stosb
    and ecx,15
    mov al,[r9+rcx]
    stosb
    dec r10d
    jnz .Lfv_hex
    mov al,9
    stosb
    mov rcx,r11
    sub rcx,rsi
    rep movsb
    mov rbx,rdi
    jmp .Lfv_next
.Lfv_comment:
    lea rax,[rbx+rcx+2]
    cmp rax,rbp
    ja .Lpie_mem_bad
    mov word ptr [rbx],0x2023
    lea rdi,[rbx+2]
    mov rsi,r12
    rep movsb
    mov rbx,rdi
    cmp r8d,2
    jne .Lfv_next
    lea rax,[rbx+FV_COLUMNS_LEN]
    cmp rax,rbp
    ja .Lpie_mem_bad
    lea rsi,[rip+fv_columns]
    mov ecx,FV_COLUMNS_LEN
    rep movsb
    mov rbx,rdi
    xor r8d,r8d
.Lfv_next:
    mov r12,r11
    jmp .Lfv_line
.Lfv_done:
    test r8d,r8d
    jnz .Lrt_invalid
    pop r8
    mov rax,rbx
    sub rax,r8
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    pop rbp
    ret

# The next row always contains the next file offset, including .endcode.
.Lfv_offset:
    lea rax,[rsi+9]
    cmp rax,r13
    ja .Lrt_invalid
    cmp byte ptr [rsi+8],9
    jne .Lrt_invalid
    xor eax,eax
    mov ecx,8
.Lfv_digit:
    movzx edx,byte ptr [rsi]
    inc rsi
    sub edx,48
    cmp edx,9
    jbe .Lfv_nibble
    sub edx,49
    cmp edx,5
    ja .Lrt_invalid
    add edx,10
.Lfv_nibble:
    shl eax,4
    or eax,edx
    dec ecx
    jnz .Lfv_digit
    ret
