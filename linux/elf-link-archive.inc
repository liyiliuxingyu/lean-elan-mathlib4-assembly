# SPDX-License-Identifier: Apache-2.0
# One trailing GNU ar library with a 32-bit symbol index. No extraction
# to disk. File names in the archive never become host paths.
.equ LA_MEMBERS, 2048
.equ LA_KEYS, 65536
.equ LA_OFF, 0
.equ LA_PICKED, 4
.equ LA_DATA, 8
.equ LA_SIZE, 16
.equ LA_BYTES, 24
.bss
.balign 8
.Lle_library: .quad 0
.Lle_ar_end: .quad 0
.Lle_ar_index: .quad 0
.Lle_ar_limit: .quad 0
.Lle_ar_used: .long 0
.Lle_ar_nkeys: .long 0
.Lle_members: .skip LA_BYTES*LA_MEMBERS
.Lle_keys_ar: .skip 16*LA_KEYS
.section .rodata
.Lle_ar_msg: .asciz "Expected one final GNU archive with a valid 32-bit symbol index.\n"
.text
.Lle_bad_ar:
    lea rsi, [rip+.Lle_ar_msg]
    jmp .Lle_fail

# RBX = member header -> RAX payload, RDX length, RBX next header.
.Lle_member:
    mov rax, [rip+.Lle_ar_end]
    sub rax, rbx
    jc .Lle_bad_ar
    cmp rax, 60
    jb .Lle_bad_ar
    cmp word ptr [rbx+58], 0x0a60
    jne .Lle_bad_ar
    lea rsi, [rbx+48]
    xor edx, edx
    mov ecx, 10
1:  lodsb
    cmp al, 32
    je 2f
    sub al, '0'
    cmp al, 9
    ja .Lle_bad_ar
    movzx eax, al
    imul rdx, rdx, 10
    add rdx, rax
    dec ecx
    jnz 1b
    jmp 4f
2:  dec ecx
    jz 4f
3:  lodsb
    cmp al, 32
    jne .Lle_bad_ar
    dec ecx
    jnz 3b
4:  test rdx, rdx
    jz .Lle_bad_ar
    lea rax, [rbx+60]
    lea rbx, [rax+rdx+1]
    and rbx, -2
    cmp rbx, [rip+.Lle_ar_end]
    ja .Lle_bad_ar
    test dl, 1
    jz 5f
    cmp byte ptr [rbx-1], 10
    jne .Lle_bad_ar
5:  ret

.Lle_archive:
    # Direct file records have already been parsed. The archive slot is
    # reused by the first selected member, if any.
    dec dword ptr [rip+.Lle_count]
    jz .Lle_bad_ar
    mov rbx, [r12+F_BUF]
    mov [rip+.Lle_library], rbx
    mov rax, [r12+F_SIZE]
    add rax, rbx
    mov [rip+.Lle_ar_end], rax
    add rbx, 8
    cmp word ptr [rbx], 0x202f
    jne .Lle_bad_ar
    call .Lle_member
    cmp rdx, 4
    jb .Lle_bad_ar
    mov ecx, [rax]
    bswap ecx
    test ecx, ecx
    jz .Lle_bad_ar
    cmp ecx, LA_KEYS
    ja .Lle_limit
    mov [rip+.Lle_ar_nkeys], ecx
    add rdx, rax
    mov [rip+.Lle_ar_limit], rdx
    add rax, 4
    mov [rip+.Lle_ar_index], rax
    lea r13, [rax+rcx*4]
    cmp r13, rdx
    jae .Lle_bad_ar
    mov rax, [rip+.Lle_ar_end]
    sub rax, rbx
    cmp rax, 60
    jb .Lle_bad_ar
    cmp word ptr [rbx], 0x2f2f
    jne 1f
    call .Lle_member                  # optional long-name table
1:  lea r14, [rip+.Lle_members]
.Lle_list_member:
    cmp rbx, [rip+.Lle_ar_end]
    je .Lle_listed
    cmp dword ptr [rip+.Lle_ar_used], LA_MEMBERS
    jae .Lle_limit
    mov rax, rbx
    sub rax, [rip+.Lle_library]
    mov [r14+LA_OFF], eax
    call .Lle_member
    mov [r14+LA_DATA], rax
    mov [r14+LA_SIZE], rdx
    inc dword ptr [rip+.Lle_ar_used]
    add r14, LA_BYTES
    jmp .Lle_list_member
.Lle_listed:
    xor r15d, r15d
    lea r14, [rip+.Lle_keys_ar]
.Lle_ar_name:
    mov [r14], r13
    mov rcx, [rip+.Lle_ar_limit]
    sub rcx, r13
    jbe .Lle_bad_ar
    cmp byte ptr [r13], 0
    je .Lle_bad_ar
    cmp rcx, 4096
    jbe 1f
    mov ecx, 4096
1:  mov rdi, r13
    xor eax, eax
    repne scasb
    jne .Lle_bad_ar
    mov r13, rdi
    mov rax, [rip+.Lle_ar_index]
    mov edx, [rax+r15*4]
    bswap edx
    xor r8d, r8d
    mov r9d, [rip+.Lle_ar_used]
    lea r11, [rip+.Lle_members]
2:  cmp r8d, r9d
    jae .Lle_bad_ar
    lea ecx, [r8+r9]
    shr ecx, 1
    imul eax, ecx, LA_BYTES
    add rax, r11
    cmp edx, [rax+LA_OFF]
    je 4f
    jb 3f
    lea r8d, [rcx+1]
    jmp 2b
3:  mov r9d, ecx
    jmp 2b
4:  mov [r14+8], rax
    add r14, 16
    inc r15d
    cmp r15d, [rip+.Lle_ar_nkeys]
    jb .Lle_ar_name
    mov rcx, [rip+.Lle_ar_limit]
    sub rcx, r13
    jz 1f
    cmp rcx, 1
    jne .Lle_bad_ar
    cmp byte ptr [r13], 0
    jne .Lle_bad_ar
1:  lea r12, [rip+.Lle_files]
    mov r13d, [rip+.Lle_count]
2:  call .Lle_requested
    add r12, F_BYTES
    dec r13d
    jnz 2b

    # Rescan the index in order for backward dependencies. Each member
    # can be selected at most once, and every selection must satisfy the
    # symbol that caused it to be pulled in.
.Lle_scan:
    mov r15d, [rip+.Lle_count]
    lea r14, [rip+.Lle_keys_ar]
    mov r13d, [rip+.Lle_ar_nkeys]
.Lle_consider:
    mov rbx, [r14+8]
    cmp dword ptr [rbx+LA_PICKED], 0
    jne .Lle_not_needed
    mov rsi, [r14]
    call .Lle_lookup
    cmp qword ptr [r9], 0
    je .Lle_not_needed
    cmp dword ptr [r9+8], 0
    jne .Lle_not_needed
    mov ecx, [rip+.Lle_count]
    cmp ecx, LE_FILES
    jae .Lle_limit
    mov rax, [rbx+LA_SIZE]
    cmp rax, 64
    jb .Lle_bad_ar
    mov [r12+F_SIZE], rax
    mov rax, [rbx+LA_DATA]
    mov [r12+F_BUF], rax
    imul eax, ecx, LE_SECS*M_SIZE
    lea rdi, [rip+.Lle_maps]
    add rax, rdi
    mov [r12+F_MAP], rax
    mov dword ptr [rbx+LA_PICKED], 1
    call .Lle_parse
    call .Lle_requested
    mov rsi, [r14]
    call .Lle_lookup
    cmp dword ptr [r9+8], 1
    jne .Lle_bad_ar
    inc dword ptr [rip+.Lle_count]
    add r12, F_BYTES
.Lle_not_needed:
    add r14, 16
    dec r13d
    jnz .Lle_consider
    cmp r15d, [rip+.Lle_count]
    jne .Lle_scan
    # Reuse the table for final relocated definitions.
    lea rdi, [rip+.Lle_index]
    mov ecx, 2*LE_HASH
    xor eax, eax
    rep stosq
    mov [rip+.Lle_global], eax
    ret

.Lle_requested:
    push r13
    push r14
    mov r13d, [r12+F_LIMIT]
    imul r14d, r13d, 24
    add r14, [r12+F_SYMS]
1:  cmp r13d, [r12+F_NSYM]
    jae 4f
    call .Lle_sym_name
    cmp byte ptr [rsi], 0
    je .Lle_bad
    call .Lle_lookup
    cmp qword ptr [r9], 0
    jne 2f
    inc dword ptr [rip+.Lle_global]
    cmp dword ptr [rip+.Lle_global], LE_HASH/2
    ja .Lle_limit
    mov [r9], rsi
2:  cmp word ptr [r14+6], 0
    je 3f
    mov dword ptr [r9+8], 1
3:  add r14, 24
    inc r13d
    jmp 1b
4:  pop r14
    pop r13
    ret
