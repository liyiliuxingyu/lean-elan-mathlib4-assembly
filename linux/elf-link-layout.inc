# SPDX-License-Identifier: Apache-2.0
# Match the stripped -m elf_x86_64 static layout used in the package.
# Text, read-only data and writable storage each have their own PT_LOAD.
.bss
.balign 8
.Lle_notes:     .long 0
.Lle_features:  .skip 8
.Lle_rbase:     .long 0
.Lle_rend:      .long 0
.Lle_rwbase:    .long 0
.Lle_rwend:     .long 0
.Lle_loadfile:  .long 0
.section .rodata
.Lle_note_head:
    .long 4,32,5,0x00554e47
.Lle_types: .byte 0,7,1,1,1,8,1,8,3
.Lle_flags: .long 0,2,6,2,2,1027,3,3,0
.Lle_keys: .long 0,.Lle_np-.Lle_sn,.Lle_rx-.Lle_sn,.Lle_ro-.Lle_sn
    .long .Lle_eh-.Lle_sn,.Lle_tz-.Lle_sn,.Lle_rw-.Lle_sn,.Lle_zi-.Lle_sn
.text
.Lle_layout:
    lea rbp, [rip+.Lle_groups]
    cmp dword ptr [rbp+CODE*G_BYTES+G_SIZE], 0
    je .Lle_bad
    mov ecx, 3                       # header, code, non-executable stack
    mov eax, [rbp+CONST*G_BYTES+G_SIZE]
    or eax, [rbp+FRAME*G_BYTES+G_SIZE]
    jz 1f
    inc ecx
1:  mov eax, [rbp+DATA*G_BYTES+G_SIZE]
    or eax, [rbp+ZERO*G_BYTES+G_SIZE]
    jz 1f
    inc ecx
1:  cmp dword ptr [rbp+TLSZERO*G_BYTES+G_SIZE], 0
    je 1f
    cmp dword ptr [rbp+ZERO*G_BYTES+G_SIZE], 0
    je .Lle_bad
    inc ecx
1:  mov eax, [rip+.Lle_notes]
    test eax, eax
    jz 1f
    cmp eax, [rip+.Lle_count]
    jne .Lle_bad
    add ecx, 2
    imul eax, ecx, 56
    add eax, 64
    mov [rbp+NOTE*G_BYTES+G_FILE], eax
    add eax, LE_BASE
    mov [rbp+NOTE*G_BYTES+G_VMA], eax
    mov dword ptr [rbp+NOTE*G_BYTES+G_SIZE], 48
    mov dword ptr [rbp+NOTE*G_BYTES+G_ALIGN], 8
1:  mov [rip+.Lle_phnum], ecx
    mov dword ptr [rbp+CODE*G_BYTES+G_FILE], 4096
    mov dword ptr [rbp+CODE*G_BYTES+G_VMA], LE_BASE+4096
    mov eax, [rbp+CODE*G_BYTES+G_SIZE]
    add eax, 4096
    mov ecx, [rbp+CONST*G_BYTES+G_SIZE]
    or ecx, [rbp+FRAME*G_BYTES+G_SIZE]
    jz .Lle_ro_end
    add eax, 4095
    and eax, -4096
    mov [rip+.Lle_rbase], eax
    mov [rbp+CONST*G_BYTES+G_FILE], eax
    lea ecx, [rax+LE_BASE]
    mov [rbp+CONST*G_BYTES+G_VMA], ecx
    add eax, [rbp+CONST*G_BYTES+G_SIZE]
    cmp dword ptr [rbp+FRAME*G_BYTES+G_SIZE], 0
    je .Lle_ro_end
    mov ecx, [rbp+FRAME*G_BYTES+G_ALIGN]
    call .Lle_align
    mov [rbp+FRAME*G_BYTES+G_FILE], eax
    lea ecx, [rax+LE_BASE]
    mov [rbp+FRAME*G_BYTES+G_VMA], ecx
    add eax, [rbp+FRAME*G_BYTES+G_SIZE]
.Lle_ro_end:
    mov [rip+.Lle_rend], eax
    mov r14d, eax                     # first byte after read-only file data
    mov edx, [rbp+DATA*G_BYTES+G_SIZE]
    or edx, [rbp+ZERO*G_BYTES+G_SIZE]
    jz .Lle_end_contents
    lea r15d, [rax+4095]
    and r15d, -4096
    cmp dword ptr [rip+.Lle_rbase], 0
    je .Lle_separate
    cmp dword ptr [rbp+FRAME*G_BYTES+G_SIZE], 0
    jne .Lle_separate
    test eax, 4095
    jz .Lle_separate
    # Share the file's last partial read-only page using a separate
    # writable mapping when doing so does not cost an extra memory page.
    add eax, 4096
    call .Lle_rw_span
    # Compare the pre-alignment file end with the virtual end of
    # the whole segment. Padding before the first writable section
    # counts as wasted space. A page-aligned end wastes no tail.
    mov edx, eax
    and edx, 4095
    jz .Lle_rw_ready
    mov ecx, [rip+.Lle_rend]
    and ecx, 4095
    cmp edx, ecx
    ja .Lle_rw_ready
.Lle_separate:
    mov eax, r15d
    call .Lle_rw_span
.Lle_rw_ready:
    mov [rip+.Lle_rwend], eax
    mov eax, [rip+.Lle_rwbase]
    mov edx, eax
    sub edx, r14d
    and edx, 4095
    add edx, r14d
    mov [rbp+DATA*G_BYTES+G_FILE], edx
    mov [rbp+TLSZERO*G_BYTES+G_FILE], edx
    lea ecx, [rax+LE_BASE]
    mov [rbp+TLSZERO*G_BYTES+G_VMA], ecx
    cmp dword ptr [rbp+DATA*G_BYTES+G_SIZE], 0
    je 1f
    mov [rip+.Lle_loadfile], edx
    add edx, [rbp+DATA*G_BYTES+G_SIZE]
    mov r14d, edx
    jmp 2f
1:  and eax, 4095
    mov [rip+.Lle_loadfile], eax
2:  mov [rbp+ZERO*G_BYTES+G_FILE], edx
.Lle_end_contents:
    mov [rbp+STRINGS*G_BYTES+G_FILE], r14d
    mov dword ptr [rbp+STRINGS*G_BYTES+G_ALIGN], 1
    mov dword ptr [rbp+STRINGS*G_BYTES+G_NAME], 1
    lea r8, [rip+.Lle_names]
    lea rdi, [r8+1]
    lea rsi, [rip+.Lle_sn]
    mov ecx, 10
    rep movsb
    mov r9d, 1
    mov r10d, 1
.Lle_name_table:
    mov eax, r9d
    shl eax, 5
    lea r11, [rbp+rax]
    lea rdx, [rip+.Lle_types]
    movzx eax, byte ptr [rdx+r9]
    mov [r11+G_TYPE], eax
    lea rdx, [rip+.Lle_flags]
    mov eax, [rdx+r9*4]
    mov [r11+G_FLAGS], eax
    cmp r9d, STRINGS
    je .Lle_name_end
    cmp dword ptr [r11+G_SIZE], 0
    je 2f
    mov [r11+G_ID], r10d
    inc r10d
    mov rax, rdi
    sub rax, r8
    mov [r11+G_NAME], eax
    lea rsi, [rip+.Lle_sn]
    lea rax, [rip+.Lle_keys]
    mov eax, [rax+r9*4]
    add rsi, rax
1:  lodsb
    stosb
    test al, al
    jnz 1b
2:  inc r9d
    jmp .Lle_name_table
.Lle_name_end:
    mov [r11+G_ID], r10d
    inc r10d
    mov [rip+.Lle_shnum], r10d
    sub rdi, r8
    mov [r11+G_SIZE], edi
    lea eax, [r14+rdi+7]
    and eax, -8
    mov [rip+.Lle_shoff], eax
    shl r10d, 6
    add eax, r10d
    cmp eax, LE_OUTPUT
    ja .Lle_limit
    mov [rip+.Lle_size], eax
    lea rsi, [rip+.Lle_unwind_data]
    mov edi, [rbp+FRAME*G_BYTES+G_FILE]
    lea rax, [rip+.Lle_image]
    add rdi, rax
    mov ecx, [rbp+FRAME*G_BYTES+G_SIZE]
    rep movsb
    ret

# EAX value, ECX power of two.
.Lle_align:
    lea eax, [rax+rcx-1]
    neg ecx
    and eax, ecx
    ret
.Lle_rw_span:
    cmp dword ptr [rbp+DATA*G_BYTES+G_SIZE], 0
    je 1f
    mov ecx, [rbp+DATA*G_BYTES+G_ALIGN]
    call .Lle_align
    mov [rip+.Lle_rwbase], eax
    lea ecx, [rax+LE_BASE]
    mov [rbp+DATA*G_BYTES+G_VMA], ecx
    add eax, [rbp+DATA*G_BYTES+G_SIZE]
1:  cmp dword ptr [rbp+ZERO*G_BYTES+G_SIZE], 0
    je 3f
    mov ecx, [rbp+ZERO*G_BYTES+G_ALIGN]
    call .Lle_align
    cmp dword ptr [rbp+DATA*G_BYTES+G_SIZE], 0
    jne 2f
    mov [rip+.Lle_rwbase], eax
2:  lea ecx, [rax+LE_BASE]
    mov [rbp+ZERO*G_BYTES+G_VMA], ecx
    mov edx, [rbp+ZERO*G_BYTES+G_SIZE]
    add edx, 7
    and edx, -8
    mov [rbp+ZERO*G_BYTES+G_SIZE], edx
    add eax, edx
3:  ret
