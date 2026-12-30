# SPDX-License-Identifier: Apache-2.0
# The first pass lays down ordinary section data, checks symbol ranges,
# and publishes definitions. The second resolves all forward references.
.text
.Lle_define:
    push r13
    mov r13d, 1
    mov r14, [r12+F_SEC]
    mov r15, [r12+F_MAP]
.Lle_copy:
    add r14, 64
    add r15, M_SIZE
    mov eax, [r15+M_GROUP]
    test eax, eax
    jz .Lle_copied
    cmp eax, TLSZERO
    je .Lle_copied
    cmp eax, FRAME
    je .Lle_copied
    cmp eax, ZERO
    je .Lle_copied
    mov rcx, [r14+32]
    test rcx, rcx
    jz .Lle_copied
    shl eax, 5
    lea rbx, [rip+.Lle_groups]
    add rbx, rax
    mov edi, [r15+M_OFF]
    add edi, [rbx+G_FILE]
    lea rax, [rip+.Lle_image]
    add rdi, rax
    mov rsi, [r15+M_HOST]
    cmp r13d, [r12+F_MERGE_NO]
    jne 1f
    mov ecx, [rip+.Lle_compact]
1:  rep movsb
.Lle_copied:
    inc r13d
    cmp r13d, [r12+F_COUNT]
    jb .Lle_copy
    mov r13d, 1
    mov r14, [r12+F_SYMS]
    mov r15, [r12+F_VALS]
    jmp .Lle_test_sym
.Lle_sym:
    add r14, 24
    movzx edx, byte ptr [r14+4]
    mov eax, edx
    shr eax, 4
    cmp r13d, [r12+F_LIMIT]
    jb 1f
    cmp eax, 1
    jne .Lle_bad
    jmp 2f
1:  test eax, eax
    jnz .Lle_bad
2:  and edx, 15
    cmp edx, 4
    jbe 1f
    cmp byte ptr [r14+4], 6
    jne .Lle_bad
1:
    test byte ptr [r14+5], 0xfd        # default or hidden
    jnz .Lle_bad
    call .Lle_sym_name
    movzx ebx, word ptr [r14+6]
    mov r8, [r14+8]
    test ebx, ebx
    jz .Lle_external
    cmp ebx, 0xfff1
    je .Lle_absolute
    cmp ebx, [r12+F_COUNT]
    jae .Lle_bad
    mov ecx, ebx
    shl ecx, 6
    add rcx, [r12+F_SEC]
    mov rdx, [rcx+32]
    sub rdx, r8
    jc .Lle_bad
    cmp [r14+16], rdx
    ja .Lle_bad
    cmp ebx, [r12+F_MERGE_NO]
    jne 1f
    cmp r8, LP_BYTES
    jae .Lle_bad
    cmp byte ptr [r14+4], 0
    jne .Lle_bad
    lea rax, [rip+.Lle_posmap]
    mov r8d, [rax+r8*4]
    sub r8d, 1
    jc .Lle_bad
1:  shl ebx, 4
    add rbx, [r12+F_MAP]
    mov edi, [rbx+M_GROUP]
    test edi, edi
    jz .Lle_metadata_sym
    cmp edi, FRAME
    je .Lle_metadata_sym
    cmp byte ptr [r14+4], 6
    jne 1f
    cmp edi, TLSZERO
    jne .Lle_bad
    cmp r8, 8
    jae .Lle_bad
    sub r8, 8                         # TPOFF relative to thread pointer
    jmp .Lle_known
1:  cmp edi, TLSZERO
    je .Lle_bad
    shl edi, 5
    lea rax, [rip+.Lle_groups]
    mov eax, [rax+rdi+G_VMA]
    add eax, [rbx+M_OFF]
    add r8, rax
    jmp .Lle_known
.Lle_metadata_sym:
    # Relocatable partial links may retain unreferenced section symbols
    # for .note.GNU-stack, .note.gnu.property or .eh_frame.
    cmp byte ptr [r14+4], 3
    jne .Lle_bad
    or r8, [r14+16]
    jne .Lle_bad
    jmp .Lle_next_sym
.Lle_external:
    cmp byte ptr [r14+4], 0x10
    jne .Lle_bad
    or r8, [r14+16]
    jne .Lle_bad
    cmp byte ptr [rsi], 0
    je .Lle_bad
    jmp .Lle_next_sym
.Lle_absolute:
    cmp byte ptr [r14+4], 6
    je .Lle_bad
    xor ebx, ebx
    xor edx, edx
.Lle_known:
    mov [r15+r13*8], r8
    cmp r13d, [r12+F_LIMIT]
    jb .Lle_next_sym
    cmp byte ptr [rsi], 0
    je .Lle_bad
    cmp byte ptr [r14+4], 0x12
    ja .Lle_bad
    mov rdi, [rip+.Lle_enter]
    push rsi
    call .Lle_equal
    pop rsi
    jne .Lle_add_symbol
    test rdx, rdx
    jz .Lle_missing
    cmp dword ptr [rbx+M_GROUP], CODE
    jne .Lle_missing
    mov [rip+.Lle_entry], r8d
.Lle_add_symbol:
    call .Lle_lookup
    cmp qword ptr [r9], 0
    jne .Lle_duplicate
    inc dword ptr [rip+.Lle_global]
    cmp dword ptr [rip+.Lle_global], LE_HASH/2
    ja .Lle_limit
    mov [r9], rsi
    mov [r9+8], r8
.Lle_next_sym:
    inc r13d
.Lle_test_sym:
    cmp r13d, [r12+F_NSYM]
    jb .Lle_sym
    pop r13
    ret

.Lle_sym_name:
    mov rax, [r12+F_PREFIX]
    test rax, rax
    jz .Lle_unprefixed
    mov esi, r13d
    sub esi, [r12+F_LIMIT]
    jb .Lle_unprefixed
    mov rsi, [rax+rsi*8]
    ret
.Lle_unprefixed:
    mov eax, [r14]
    mov rdi, [r12+F_STR]
    mov rcx, [r12+F_NSTR]
    jmp .Lle_string
.Lle_resolve:
    push r13
    mov r13d, [r12+F_LIMIT]
    imul r14d, r13d, 24
    add r14, [r12+F_SYMS]
    mov r15, [r12+F_VALS]
1:  cmp r13d, [r12+F_NSYM]
    jae 3f
    cmp word ptr [r14+6], 0
    jne 2f
    call .Lle_sym_name
    call .Lle_lookup
    cmp qword ptr [r9], 0
    jne 4f
    # GAS emits an unreferenced GOT marker for the local TLS relocation.
    # No actual GOT references are accepted.
    test dword ptr [r12+F_MASK], 1<<TLSZERO
    jz .Lle_missing
    lea rdi, [rip+.Lle_got]
    call .Lle_equal
    jne .Lle_missing
    cmp dword ptr [r12+F_GOT], 0
    jne .Lle_bad
    mov [r12+F_GOT], r13d
    jmp 2f
4:  mov rax, [r9+8]
    mov [r15+r13*8], rax
2:  inc r13d
    add r14, 24
    jmp 1b
3:  pop r13
    ret

# RSI is a bounded string already checked by .Lle_string. Compare the
# full spelling on collision. The open-addressed table stays at most half full.
.Lle_lookup:
    mov r10d, 2166136261
    mov rdi, rsi
1:  movzx eax, byte ptr [rdi]
    test al, al
    jz 2f
    xor r10d, eax
    imul r10d, r10d, 16777619
    inc rdi
    jmp 1b
2:  and r10d, LE_HASH-1
    lea r9, [rip+.Lle_index]
    mov eax, r10d
    shl eax, 4
    add r9, rax
    mov rdi, [r9]
    test rdi, rdi
    jz 3f
    push rsi
    call .Lle_equal
    pop rsi
    je 3f
    inc r10d
    jmp 2b
3:  ret
