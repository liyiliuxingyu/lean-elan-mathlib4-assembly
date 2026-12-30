# SPDX-License-Identifier: Apache-2.0
# Direct linking of a named group replaces ld -r and objcopy's symbol
# prefix for the frontend bundles. No output file is used as a work area.
# Keep the input order of each group. Only byte-aligned code is accepted
# inside groups. Read-only data, writable data and BSS keep group alignment.
.equ LP_GLOBALS, 65536
.equ LP_SPELLINGS, 2097152
.bss
.balign 8
.Lle_begin_file: .quad 0
.Lle_prefix: .quad 0
.Lle_prefix_len: .long 0
.Lle_prefix_used: .long 0
.Lle_prefix_n: .long 0
.balign 8
.Lle_prior: .skip G_BYTES*9
.Lle_pref_index: .skip LP_GLOBALS*8
.Lle_pref_pool: .skip LP_SPELLINGS

.section .rodata
.Lle_group: .asciz "--group"
.Lle_ungroup: .asciz "--end-group"
.Lle_group_msg: .asciz "Expected --group PREFIX objects... --end-group. Use - for no prefix.\n"

.text
.Lle_group_error:
    lea rsi, [rip+.Lle_group_msg]
    jmp .Lle_fail
.Lle_open_group:
    cmp dword ptr [rip+.Lle_creating], 0
    jne .Lle_group_error
    cmp qword ptr [rip+.Lle_begin_file], 0
    jne .Lle_group_error
    cmp r13d, 4
    jb .Lle_group_error
    mov [rip+.Lle_begin_file], r12
    mov rdi, [r14+8]
    add r14, 8
    dec r13d
    cmp byte ptr [rdi], 0
    je .Lle_group_error
    cmp word ptr [rdi], '-'
    je 3f
    mov [rip+.Lle_prefix], rdi
    xor ecx, ecx
1:  mov al, [rdi+rcx]
    test al, al
    jz 2f
    cmp ecx, 32
    jae .Lle_group_error
    inc ecx
    cmp al, '_'
    je 1b
    mov dl, al
    sub dl, '0'
    cmp dl, 9
    jbe 1b
    or al, 32
    sub al, 'a'
    cmp al, 25
    jbe 1b
    jmp .Lle_group_error
2:  mov [rip+.Lle_prefix_len], ecx
3:  lea rdi, [rip+.Lle_prior]
    lea rsi, [rip+.Lle_groups]
    .irp section,CONST,DATA,ZERO
    mov rax, [rsi+\section*G_BYTES]
    mov [rdi+\section*G_BYTES], rax
    mov qword ptr [rsi+\section*G_BYTES], 0
    .endr
    jmp .Lle_next_arg

# Save the group base in the temporary descriptor. Restore the total
# size and maximum alignment, then adjust each original section offset.
.Lle_close_group:
    mov r8, [rip+.Lle_begin_file]
    test r8, r8
    jz .Lle_group_error
    cmp r8, r12
    je .Lle_group_error
    lea rdi, [rip+.Lle_prior]
    lea rsi, [rip+.Lle_groups]
    .irp section,CONST,DATA,ZERO
    mov eax, [rdi+\section*G_BYTES+G_SIZE]
    mov ecx, [rsi+\section*G_BYTES+G_ALIGN]
    test ecx, ecx
    jz 1f
    lea eax, [rax+rcx-1]
    mov edx, ecx
    neg edx
    and eax, edx
1:  mov [rdi+\section*G_BYTES+G_SIZE], eax
    add eax, [rsi+\section*G_BYTES+G_SIZE]
    .if \section == ZERO
    cmp eax, LE_DATA
    .else
    cmp eax, LE_OUTPUT
    .endif
    ja .Lle_limit
    mov [rsi+\section*G_BYTES+G_SIZE], eax
    mov eax, [rdi+\section*G_BYTES+G_ALIGN]
    cmp ecx, eax
    cmovb ecx, eax
    mov [rsi+\section*G_BYTES+G_ALIGN], ecx
    .endr
1:  mov r9, [r8+F_MAP]
    mov ecx, [r8+F_COUNT]
2:  mov eax, [r9+M_GROUP]
    shl eax, 5
    mov eax, [rdi+rax+G_SIZE]
    add [r9+M_OFF], eax
    add r9, M_SIZE
    dec ecx
    jnz 2b
    add r8, F_BYTES
    cmp r8, r12
    jb 1b
    mov qword ptr [rip+.Lle_begin_file], 0
    mov qword ptr [rip+.Lle_prefix], 0
    jmp .Lle_next_arg

# Compute once, because archive scanning, global definition and symbol
# resolution need exactly the same names, even for forward references.
.Lle_prefix_file:
    cmp qword ptr [rip+.Lle_prefix], 0
    je 4f
    push r13
    push r14
    push r15
    mov r13d, [r12+F_LIMIT]
    mov eax, [rip+.Lle_prefix_n]
    mov edx, [r12+F_NSYM]
    sub edx, r13d
    add edx, eax
    cmp edx, LP_GLOBALS
    ja .Lle_limit
    mov [rip+.Lle_prefix_n], edx
    lea r15, [rip+.Lle_pref_index]
    lea r15, [r15+rax*8]
    mov [r12+F_PREFIX], r15
    imul r14d, r13d, 24
    add r14, [r12+F_SYMS]
1:  cmp r13d, [r12+F_NSYM]
    jae 3f
    call .Lle_unprefixed
    mov r8, rsi
    sub rdi, rsi
    cmp edi, 2
    jb .Lle_bad
    mov r9d, edi
    mov ecx, [rip+.Lle_prefix_len]
    mov eax, [rip+.Lle_prefix_used]
    lea edx, [rdi+rcx]
    cmp edx, 4096
    ja .Lle_limit
    add edx, eax
    cmp edx, LP_SPELLINGS
    ja .Lle_limit
    mov [rip+.Lle_prefix_used], edx
    lea rdi, [rip+.Lle_pref_pool]
    add rdi, rax
    mov [r15], rdi
    mov rsi, [rip+.Lle_prefix]
    rep movsb
    mov ecx, r9d
    mov rsi, r8
    rep movsb
    add r15, 8
    add r14, 24
    inc r13d
    jmp 1b
3:  pop r15
    pop r14
    pop r13
4:  ret
