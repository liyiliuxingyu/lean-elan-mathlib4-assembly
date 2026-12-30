# SPDX-License-Identifier: Apache-2.0
# One SHF_MERGE|SHF_STRINGS pool. Share identical strings and suffixes of
# longer strings. If several hosts fit, compare their bytes from the end.
# Keep distinct, unshared words in input order.
.equ LP_STRINGS, 2048
.equ LP_BYTES, 65536
.equ LP_START, 0
.equ LP_LEN, 4
.equ LP_POS, 8
.equ LP_HOST, 12
.bss
.balign 8
.Lle_pool: .skip LP_BYTES
.Lle_posmap: .skip LP_BYTES*4
.Lle_words: .skip LP_STRINGS*16
.Lle_nwords: .long 0
.Lle_compact: .long 0
.text
.Lle_merge:
    cmp qword ptr [rbx+48], 1
    jne .Lle_bad
    cmp dword ptr [rip+.Lle_nwords], 0
    jne .Lle_bad
    mov r11, [rbx+32]
    test r11, r11
    jz .Lle_bad
    cmp r11, LP_BYTES
    ja .Lle_limit
    push rbx
    push r12
    push r13
    push r14
    push r15
    mov [r12+F_MERGE_NO], r13d
    mov r15, [r14+M_HOST]
    lea rax, [rip+.Lle_pool]
    mov [r14+M_HOST], rax
    lea r12, [rip+.Lle_words]
    mov r13, r12
    xor edx, edx
1:  cmp dword ptr [rip+.Lle_nwords], LP_STRINGS
    jae .Lle_limit
    inc dword ptr [rip+.Lle_nwords]
    mov [r13+LP_START], edx
    mov ecx, r11d
    sub ecx, edx
    lea rdi, [r15+rdx]
    xor eax, eax
    repne scasb
    jne .Lle_bad
    sub rdi, r15
    mov eax, edi
    sub eax, edx
    mov [r13+LP_LEN], eax
    mov edx, edi
    add r13, 16
    cmp edx, r11d
    jb 1b
    mov r14, r12
.Lle_seek_suffix:
    mov r8d, [r14+LP_LEN]
    mov r9d, [r14+LP_START]
    add r9, r15
    xor ebx, ebx
    mov r10, r12
.Lle_candidate:
    mov eax, [r10+LP_LEN]
    cmp eax, r8d
    jb .Lle_skip_word
    ja 1f
    cmp r10, r14
    jae .Lle_skip_word
1:  mov edi, [r10+LP_START]
    add edi, eax
    sub edi, r8d
    add rdi, r15
    mov rsi, r9
    mov ecx, r8d
    repe cmpsb
    jne .Lle_skip_word
    test rbx, rbx
    jz .Lle_better
    mov esi, [rbx+LP_START]
    add esi, [rbx+LP_LEN]
    sub esi, r8d
    add rsi, r15
    sub rdi, r8
    mov ecx, [r10+LP_LEN]
    sub ecx, r8d
    mov edx, [rbx+LP_LEN]
    sub edx, r8d
2:  test edx, edx
    jz 3f
    test ecx, ecx
    jz .Lle_skip_word
    dec rsi
    dec rdi
    mov al, [rdi]
    cmp al, [rsi]
    jb .Lle_better
    ja .Lle_skip_word
    dec ecx
    dec edx
    jmp 2b
3:  test ecx, ecx
    jz .Lle_skip_word
.Lle_better:
    mov rbx, r10
.Lle_skip_word:
    add r10, 16
    cmp r10, r13
    jb .Lle_candidate
    test rbx, rbx
    jz .Lle_keep_word
    sub rbx, r12
    inc ebx
    mov [r14+LP_HOST], ebx
    jmp .Lle_advance_word
.Lle_keep_word:
    mov eax, [rip+.Lle_compact]
    mov [r14+LP_POS], eax
    lea rdi, [rip+.Lle_pool]
    add rdi, rax
    mov ecx, r8d
    add [rip+.Lle_compact], ecx
    mov rsi, r9
    rep movsb
.Lle_advance_word:
    add r14, 16
    cmp r14, r13
    jb .Lle_seek_suffix
    mov r14, r12
1:  mov rbx, r14
    mov ecx, [rip+.Lle_nwords]
2:  mov edx, [rbx+LP_HOST]
    test edx, edx
    jz 3f
    lea rbx, [r12+rdx-1]
    dec ecx
    jnz 2b
    jmp .Lle_bad
3:  mov eax, [rbx+LP_POS]
    add eax, [rbx+LP_LEN]
    sub eax, [r14+LP_LEN]
    inc eax
    mov edi, [r14+LP_START]
    lea rsi, [rip+.Lle_posmap]
    mov [rsi+rdi*4], eax
    add r14, 16
    cmp r14, r13
    jb 1b
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    ret

# Canonical x86 multi-byte NOP patterns for gaps up to 15 bytes.
.section .rodata
.Lle_padding:
    .byte 0x90
    .byte 0x66,0x90
    .byte 0x0f,0x1f,0
    .byte 0x0f,0x1f,0x40,0
    .byte 0x0f,0x1f,0x44,0,0
    .byte 0x66,0x0f,0x1f,0x44,0,0
    .byte 0x0f,0x1f,0x80,0,0,0,0
    .byte 0x0f,0x1f,0x84,0,0,0,0,0
    .byte 0x66,0x0f,0x1f,0x84,0,0,0,0,0
    .byte 0x66,0x2e,0x0f,0x1f,0x84,0,0,0,0,0
.text
.Lle_pad:
    # EAX previous cursor, EDX first byte of next code section
    sub edx, eax
    cmp edx, 15
    ja .Lle_bad
    lea rdi, [rip+.Lle_image+4096]
    add rdi, rax
1:  mov ecx, 10
    cmp edx, ecx
    cmovb ecx, edx
    sub edx, ecx
    lea eax, [rcx-1]
    imul eax, ecx
    shr eax, 1
    lea rsi, [rip+.Lle_padding]
    add rsi, rax
    rep movsb
    test edx, edx
    jnz 1b
    ret
