# SPDX-License-Identifier: Apache-2.0
# Construct stripped little-endian ELF64 headers. The output starts
# zero-filled. Never copy executable headers from a reference image.
.text
.Lle_headers:
    lea r12, [rip+.Lle_image]
    lea rbp, [rip+.Lle_groups]
    mov rax, 0x00010102464c457f
    mov [r12], rax
    mov rax, 0x00000001003e0002
    mov [r12+16], rax
    mov eax, [rip+.Lle_entry]
    mov [r12+24], eax
    mov dword ptr [r12+32], 64
    mov eax, [rip+.Lle_shoff]
    mov [r12+40], eax
    mov dword ptr [r12+52], 0x00380040
    mov eax, [rip+.Lle_phnum]
    mov [r12+56], ax
    mov word ptr [r12+58], 64
    mov edx, [rip+.Lle_shnum]
    mov [r12+60], dx
    dec edx
    mov [r12+62], dx
    # First load spans the file header, program headers and optional note.
    lea rdi, [r12+64]
    imul eax, eax, 56
    add eax, 64
    add eax, [rbp+NOTE*G_BYTES+G_SIZE]
    mov dword ptr [rdi], 1
    mov dword ptr [rdi+4], 4
    mov dword ptr [rdi+16], LE_BASE
    mov dword ptr [rdi+24], LE_BASE
    mov [rdi+32], eax
    mov [rdi+40], eax
    mov dword ptr [rdi+48], 4096
    add rdi, 56
    mov dword ptr [rdi], 1
    mov dword ptr [rdi+4], 5
    mov dword ptr [rdi+8], 4096
    mov dword ptr [rdi+16], LE_BASE+4096
    mov dword ptr [rdi+24], LE_BASE+4096
    mov eax, [rbp+CODE*G_BYTES+G_SIZE]
    mov [rdi+32], eax
    mov [rdi+40], eax
    mov dword ptr [rdi+48], 4096
    add rdi, 56
    mov eax, [rip+.Lle_rbase]
    test eax, eax
    jz .Lle_rw_header
    mov dword ptr [rdi], 1
    mov dword ptr [rdi+4], 4
    mov [rdi+8], eax
    mov edx, [rip+.Lle_rend]
    sub edx, eax
    add eax, LE_BASE
    mov [rdi+16], eax
    mov [rdi+24], eax
    mov [rdi+32], edx
    mov [rdi+40], edx
    mov dword ptr [rdi+48], 4096
    add rdi, 56
.Lle_rw_header:
    mov eax, [rip+.Lle_rwbase]
    test eax, eax
    jz .Lle_header_note
    mov dword ptr [rdi], 1
    mov dword ptr [rdi+4], 6
    mov edx, [rip+.Lle_loadfile]
    mov [rdi+8], edx
    mov edx, [rip+.Lle_rwend]
    sub edx, eax
    add eax, LE_BASE
    mov [rdi+16], eax
    mov [rdi+24], eax
    mov eax, [rbp+DATA*G_BYTES+G_SIZE]
    mov [rdi+32], eax
    mov [rdi+40], edx
    mov dword ptr [rdi+48], 4096
    add rdi, 56
.Lle_header_note:
    mov eax, [rbp+NOTE*G_BYTES+G_FILE]
    test eax, eax
    jz .Lle_tls_header
    lea edx, [rax+LE_BASE]
    mov dword ptr [rdi], 4
    mov dword ptr [rdi+56], 0x6474e553
    mov ecx, 2
1:  mov dword ptr [rdi+4], 4
    mov [rdi+8], eax
    mov [rdi+16], edx
    mov [rdi+24], edx
    mov dword ptr [rdi+32], 48
    mov dword ptr [rdi+40], 48
    mov dword ptr [rdi+48], 8
    add rdi, 56
    dec ecx
    jnz 1b
    lea r8, [r12+rax]
    mov rax, [rip+.Lle_note_head]
    mov [r8], rax
    mov rax, [rip+.Lle_note_head+8]
    mov [r8+8], rax
    mov dword ptr [r8+16], 0xc0010001
    mov dword ptr [r8+20], 4
    mov eax, [rip+.Lle_features]
    mov [r8+24], eax
    mov dword ptr [r8+32], 0xc0010002
    mov dword ptr [r8+36], 4
    mov eax, [rip+.Lle_features+4]
    mov [r8+40], eax
.Lle_tls_header:
    cmp dword ptr [rbp+TLSZERO*G_BYTES+G_SIZE], 0
    je .Lle_header_stack
    cmp dword ptr [rbp+NOTE*G_BYTES+G_SIZE], 0
    je 1f
    # Move GNU_PROPERTY after TLS. Leave the note itself unchanged.
    lea rsi, [rdi-56]
    mov rcx, 7
    rep movsq
    sub rdi, 112
    push rdi
    xor eax, eax
    mov ecx, 7
    rep stosq
    pop rdi
    call .Lle_tls
    add rdi, 112
    jmp .Lle_header_stack
1:  call .Lle_tls
    add rdi, 56
.Lle_header_stack:
    mov dword ptr [rdi], 0x6474e551
    mov dword ptr [rdi+4], 6
    mov qword ptr [rdi+48], 16
    mov edi, [rbp+STRINGS*G_BYTES+G_FILE]
    add rdi, r12
    lea rsi, [rip+.Lle_names]
    mov ecx, [rbp+STRINGS*G_BYTES+G_SIZE]
    rep movsb
    mov edi, [rip+.Lle_shoff]
    lea rdi, [r12+rdi+64]
    lea rsi, [rbp+G_BYTES]
    mov ecx, STRINGS
.Lle_shdr:
    cmp dword ptr [rsi+G_SIZE], 0
    je 1f
    mov eax, [rsi+G_NAME]
    mov [rdi], eax
    mov eax, [rsi+G_TYPE]
    mov [rdi+4], eax
    mov eax, [rsi+G_FLAGS]
    mov [rdi+8], eax
    mov eax, [rsi+G_VMA]
    mov [rdi+16], eax
    mov eax, [rsi+G_FILE]
    mov [rdi+24], eax
    mov eax, [rsi+G_SIZE]
    mov [rdi+32], eax
    mov eax, [rsi+G_ALIGN]
    mov [rdi+48], eax
    add rdi, 64
1:  add rsi, G_BYTES
    dec ecx
    jnz .Lle_shdr
    ret

.Lle_tls:
    mov dword ptr [rdi], 7
    mov dword ptr [rdi+4], 4
    mov eax, [rbp+TLSZERO*G_BYTES+G_FILE]
    mov [rdi+8], eax
    mov eax, [rbp+TLSZERO*G_BYTES+G_VMA]
    mov [rdi+16], eax
    mov [rdi+24], eax
    mov dword ptr [rdi+40], 8
    mov dword ptr [rdi+48], 8
    ret
