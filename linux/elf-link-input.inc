# SPDX-License-Identifier: Apache-2.0
# This reader accepts the section families used by our GAS files. Unhandled
# sections, executable stack requests and overlapping blocks are errors.
.section .rodata
.Lle_sn: .asciz ".shstrtab"
.Lle_st: .asciz ".strtab"
.Lle_sy: .asciz ".symtab"
.Lle_rx: .asciz ".text"
.Lle_ro: .asciz ".rodata"
.Lle_rw: .asciz ".data"
.Lle_zi: .asciz ".bss"
.Lle_tz: .asciz ".tbss"
.Lle_got: .asciz "_GLOBAL_OFFSET_TABLE_"
.Lle_eh: .asciz ".eh_frame"
.Lle_np: .asciz ".note.gnu.property"
.Lle_ns: .asciz ".note.GNU-stack"
.Lle_ra: .ascii ".rela"
.Lle_mg: .asciz ".rodata.str1.1"
.text
# R12 is the file record throughout. Check a complete section interval
# before returning its contents. NOBITS is never used as a file range.
.Lle_range:
    mov rax, [rbx+24]
    cmp rax, [r12+F_SIZE]
    ja .Lle_bad
    mov rdx, [r12+F_SIZE]
    sub rdx, rax
    cmp [rbx+32], rdx
    ja .Lle_bad
    add rax, [r12+F_BUF]
    ret

# RAX = string table index, RDI = base, RCX = table size -> RSI.
# Bound comparisons even when many symbols use the same suffix.
.Lle_string:
    sub rcx, rax
    jbe .Lle_bad
    add rdi, rax
    mov rsi, rdi
    cmp rcx, 4096
    jbe 1f
    mov ecx, 4096
1:  xor eax, eax
    repne scasb
    jne .Lle_bad
    ret
.Lle_section_name:
    mov eax, [rbx]
    mov rdi, [r12+F_NAMES]
    mov rcx, [r12+F_STRLEN]
    jmp .Lle_string

.Lle_parse:
    push r13
    push r14
    push r15
    mov r15, [r12+F_BUF]
    mov rax, 0x00010102464c457f
    cmp [r15], rax
    jne .Lle_bad
    cmp qword ptr [r15+8], 0
    jne .Lle_bad
    mov rax, 0x00000001003e0001
    cmp [r15+16], rax
    jne .Lle_bad
    mov rax, [r15+24]
    or rax, [r15+32]
    jne .Lle_bad
    mov rax, 0x0000004000000000
    cmp [r15+48], rax
    jne .Lle_bad
    cmp dword ptr [r15+56], 0x00400000
    jne .Lle_bad
    movzx ecx, word ptr [r15+60]
    cmp ecx, 4
    jb .Lle_bad
    cmp ecx, LE_SECS
    ja .Lle_limit
    mov [r12+F_COUNT], rcx
    mov rax, [r15+40]
    cmp rax, 64
    jb .Lle_bad
    test al, 7
    jnz .Lle_bad
    mov rdx, [r12+F_SIZE]
    sub rdx, rax
    jc .Lle_bad
    shr rdx, 6
    cmp rdx, rcx
    jb .Lle_bad
    add rax, r15
    mov [r12+F_SEC], rax
    mov rdi, rax
    mov ecx, 8
    xor eax, eax
    repe scasq
    jne .Lle_bad
    movzx ebx, word ptr [r15+62]
    cmp ebx, [r12+F_COUNT]
    jae .Lle_bad
    shl ebx, 6
    add rbx, [r12+F_SEC]
    cmp dword ptr [rbx+4], 3
    jne .Lle_bad
    call .Lle_range
    mov [r12+F_NAMES], rax
    mov rcx, [rbx+32]
    test rcx, rcx
    jz .Lle_bad
    mov [r12+F_STRLEN], rcx
    mov r13d, 1
.Lle_section:
    mov ebx, r13d
    shl ebx, 6
    add rbx, [r12+F_SEC]
    mov r14d, r13d
    shl r14d, 4
    add r14, [r12+F_MAP]
    # ld -r may leave the end address of the preceding section on
    # the empty, non-allocated .note.GNU-stack marker.
    cmp qword ptr [rbx+16], 0
    je 1f
    cmp dword ptr [rbx+4], 1
    jne .Lle_bad
    mov rax, [rbx+8]
    or rax, [rbx+32]
    jne .Lle_bad
1:  mov rcx, [rbx+48]
    test rcx, rcx
    jz .Lle_bad
    cmp rcx, 4096
    ja .Lle_bad
    lea rax, [rcx-1]
    test rax, rcx
    jnz .Lle_bad
    mov rdx, [rbx+24]
    cmp rdx, 64
    jb .Lle_bad
    cmp rdx, [r12+F_SIZE]
    ja .Lle_bad
    cmp dword ptr [rbx+4], 8
    je .Lle_class
    # GAS may align a read-only section to 16 in memory but only 8 in
    # the file. Check file bounds separately from output alignment.
    and eax, 7
    test rdx, rax
    jnz .Lle_bad
    call .Lle_range
    mov [r14+M_HOST], rax
    mov rcx, [rbx+32]
    test rcx, rcx
    jz .Lle_class
    add rcx, rax
    # Check section table and every earlier, nonempty file block.
    mov r8, [r12+F_SEC]
    mov r9d, [r12+F_COUNT]
    shl r9d, 6
    add r9, r8
    cmp rax, r9
    jae 1f
    cmp r8, rcx
    jb .Lle_bad
1:  add r8, 64
    cmp r8, rbx
    je .Lle_class
    cmp dword ptr [r8+4], 8
    je 1b
    mov r9, [r8+32]
    test r9, r9
    jz 1b
    mov r10, [r8+24]
    add r10, r15
    add r9, r10
    cmp rax, r9
    jae 1b
    cmp r10, rcx
    jb .Lle_bad
    jmp 1b
.Lle_class:
    call .Lle_section_name
    mov r8, rsi
    mov eax, [rbx+4]
    cmp eax, 2
    je .Lle_symbol_table
    cmp eax, 3
    je .Lle_string_table
    cmp eax, 4
    je .Lle_rela_table
    cmp qword ptr [rbx+40], 0
    jne .Lle_bad
    cmp qword ptr [rbx+56], 0
    jne .Lle_string_pool
    cmp eax, 7
    je .Lle_note
    cmp eax, 8
    je .Lle_no_bytes
    cmp eax, 1
    jne .Lle_bad
    mov rdx, [rbx+8]
    test rdx, rdx
    jz .Lle_stack_flag
    cmp rdx, 6
    je .Lle_instructions
    cmp rdx, 3
    je .Lle_writable
    cmp rdx, 2
    jne .Lle_bad
    lea rdi, [rip+.Lle_eh]
    call .Lle_equal
    je .Lle_add_frame
    mov rsi, r8
    lea rdi, [rip+.Lle_ro]
    mov ecx, 7
    repe cmpsb
    jne .Lle_bad
    cmp byte ptr [rsi], '.'
    je .Lle_extra_const
    cmp byte ptr [rsi], 0
    jne .Lle_bad
    mov edx, CONST
    jmp .Lle_unique
.Lle_string_pool:
    cmp eax, 1
    jne .Lle_bad
    cmp qword ptr [rbx+8], 50
    jne .Lle_bad
    cmp qword ptr [rbx+56], 1
    jne .Lle_bad
    lea rdi, [rip+.Lle_mg]
    call .Lle_equal
    jne .Lle_bad
    call .Lle_merge
.Lle_extra_const:
    mov edx, CONST
    jmp .Lle_assign
.Lle_instructions:
    cmp qword ptr [rip+.Lle_begin_file], 0
    je 1f
    cmp qword ptr [rbx+48], 1
    jne .Lle_group_error
1:  lea rdi, [rip+.Lle_rx]
    mov edx, CODE
    jmp .Lle_required
.Lle_writable:
    lea rdi, [rip+.Lle_rw]
    mov edx, DATA
    jmp .Lle_required
.Lle_no_bytes:
    cmp qword ptr [rbx+8], 1027
    jne 1f
    # The standalone runtime has one local-exec, zero-initialized slot.
    cmp qword ptr [rbx+32], 8
    jne .Lle_bad
    cmp qword ptr [rbx+48], 8
    jne .Lle_bad
    cmp dword ptr [rip+.Lle_groups+TLSZERO*G_BYTES+G_SIZE], 0
    jne .Lle_bad
    lea rdi, [rip+.Lle_tz]
    mov edx, TLSZERO
    jmp .Lle_required
1:
    cmp qword ptr [rbx+8], 3
    jne .Lle_bad
    lea rdi, [rip+.Lle_zi]
    mov edx, ZERO
.Lle_required:
    call .Lle_equal
    jne .Lle_bad
    jmp .Lle_unique
.Lle_unique:
    bts dword ptr [r12+F_MASK], edx
    jc .Lle_bad
.Lle_assign:
    mov [r14+M_GROUP], edx
    shl edx, 5
    lea rdi, [rip+.Lle_groups]
    add rdi, rdx
    mov ecx, [rbx+48]
    mov eax, [rdi+G_SIZE]
    lea eax, [rax+rcx-1]
    mov edx, ecx
    neg edx
    and eax, edx
    mov [r14+M_OFF], eax
    cmp qword ptr [rbx+32], 0
    je .Lle_next_section
    cmp ecx, [rdi+G_ALIGN]
    jbe 1f
    mov [rdi+G_ALIGN], ecx
1:  cmp r13d, [r12+F_MERGE_NO]
    jne 2f
    add eax, [rip+.Lle_compact]
    jmp 3f
2:  add rax, [rbx+32]
    jc .Lle_limit
3:
    cmp rax, LE_DATA
    ja .Lle_limit
    cmp dword ptr [r14+M_GROUP], ZERO
    je 2f
    cmp rax, LE_OUTPUT
    ja .Lle_limit
    cmp dword ptr [r14+M_GROUP], CODE
    jne 2f
    mov edx, [r14+M_OFF]
    cmp edx, [rdi+G_SIZE]
    je 2f
    cmp edx, LE_OUTPUT-4096
    ja .Lle_limit
    push rax
    push rdi
    mov eax, [rdi+G_SIZE]
    call .Lle_pad
    pop rdi
    pop rax
2:  mov [rdi+G_SIZE], eax
    jmp .Lle_next_section
.Lle_stack_flag:
    lea rdi, [rip+.Lle_ns]
    call .Lle_equal
    jne .Lle_bad
    cmp qword ptr [rbx+32], 0
    jne .Lle_bad
    bts dword ptr [r12+F_MASK], 0
    jc .Lle_bad
    jmp .Lle_next_section
.Lle_note:
    cmp qword ptr [rbx+8], 2
    jne .Lle_bad
    cmp qword ptr [rbx+32], 48
    jne .Lle_bad
    cmp qword ptr [rbx+48], 8
    jne .Lle_bad
    lea rdi, [rip+.Lle_np]
    call .Lle_equal
    jne .Lle_bad
    bts dword ptr [r12+F_MASK], NOTE
    jc .Lle_bad
    mov rsi, [r14+M_HOST]
    lea rdi, [rip+.Lle_note_head]
    mov ecx, 16
    repe cmpsb
    jne .Lle_bad
    mov edx, [rsi]
    mov eax, [rsi+16]
    cmp edx, eax
    je .Lle_bad
    mov ecx, 2
1:  mov edx, [rsi]
    sub edx, 0xc0010001
    cmp edx, 1
    ja .Lle_bad
    cmp dword ptr [rsi+4], 4
    jne .Lle_bad
    cmp dword ptr [rsi+12], 0
    jne .Lle_bad
    mov eax, [rsi+8]
    lea rdi, [rip+.Lle_features]
    or [rdi+rdx*4], eax
    add rsi, 16
    dec ecx
    jnz 1b
    inc dword ptr [rip+.Lle_notes]
    jmp .Lle_next_section
.Lle_symbol_table:
    lea rdi, [rip+.Lle_sy]
    call .Lle_equal
    jne .Lle_bad
    cmp qword ptr [rbx+8], 0
    jne .Lle_bad
    cmp qword ptr [rbx+56], 24
    jne .Lle_bad
    cmp qword ptr [rbx+48], 8
    jne .Lle_bad
    cmp dword ptr [r12+F_SYMNO], 0
    jne .Lle_bad
    mov rax, [rbx+32]
    xor edx, edx
    mov ecx, 24
    div rcx
    test edx, edx
    jnz .Lle_bad
    cmp dword ptr [rbx+44], 0
    je .Lle_bad
    cmp eax, [rbx+44]
    jb .Lle_bad
    mov [r12+F_SYMNO], r13d
    mov [r12+F_NSYM], eax
    mov ecx, [rbx+44]
    mov [r12+F_LIMIT], ecx
    mov edx, [rip+.Lle_nsyms]
    add eax, edx
    cmp eax, LE_SYMBOLS
    ja .Lle_limit
    mov [rip+.Lle_nsyms], eax
    lea rax, [rip+.Lle_values]
    lea rax, [rax+rdx*8]
    mov [r12+F_VALS], rax
    mov rax, [r14+M_HOST]
    mov [r12+F_SYMS], rax
    mov rdx, [rax]
    or rdx, [rax+8]
    or rdx, [rax+16]
    jne .Lle_bad
    jmp .Lle_next_section
.Lle_string_table:
    cmp qword ptr [rbx+8], 0
    jne .Lle_bad
    cmp qword ptr [rbx+40], 0
    jne .Lle_bad
    cmp qword ptr [rbx+56], 0
    jne .Lle_bad
    mov rcx, [rbx+32]
    test rcx, rcx
    jz .Lle_bad
    mov rax, [r14+M_HOST]
    cmp byte ptr [rax], 0
    jne .Lle_bad
    cmp byte ptr [rax+rcx-1], 0
    jne .Lle_bad
    movzx ecx, word ptr [r15+62]
    cmp ecx, r13d
    je .Lle_section_strings
    cmp qword ptr [r12+F_STR], 0
    jne .Lle_bad
    mov [r12+F_STR], rax
    mov rcx, [rbx+32]
    mov [r12+F_NSTR], rcx
    lea rdi, [rip+.Lle_st]
    call .Lle_equal
    jne .Lle_bad
    jmp .Lle_next_section
.Lle_section_strings:
    lea rdi, [rip+.Lle_sn]
    call .Lle_equal
    jne .Lle_bad
    jmp .Lle_next_section
.Lle_rela_table:
    cmp qword ptr [rbx+8], 64
    jne .Lle_bad
    cmp qword ptr [rbx+56], 24
    jne .Lle_bad
    cmp qword ptr [rbx+48], 8
    jne .Lle_bad
    lea rdi, [rip+.Lle_ra]
    mov ecx, 5
    repe cmpsb
    jne .Lle_bad
    mov rax, [rbx+32]
    xor edx, edx
    mov ecx, 24
    div rcx
    test edx, edx
    jnz .Lle_bad
    add [rip+.Lle_nfix], eax
    cmp dword ptr [rip+.Lle_nfix], LE_FIXES
    ja .Lle_limit
.Lle_next_section:
    inc r13d
    cmp r13d, [r12+F_COUNT]
    jb .Lle_section
    test dword ptr [r12+F_MASK], 1
    jz .Lle_bad
    mov ebx, [r12+F_SYMNO]
    test ebx, ebx
    jz .Lle_bad
    shl ebx, 6
    add rbx, [r12+F_SEC]
    mov ebx, [rbx+40]
    cmp ebx, [r12+F_COUNT]
    jae .Lle_bad
    shl ebx, 4
    add rbx, [r12+F_MAP]
    mov rcx, [r12+F_STR]
    test rcx, rcx
    jz .Lle_bad
    cmp rcx, [rbx+M_HOST]
    jne .Lle_bad
    pop r15
    pop r14
    pop r13
    ret
