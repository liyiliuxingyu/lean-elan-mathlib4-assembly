/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* Format the Settings::to_toml schema used by Elan 4.2.4. */
.intel_syntax noprefix
.text
/* rdi=default name or NULL, rsi=buffer, rdx=one-past-end including space for NUL.
 * Parsed metadata and override entries live in settings_default.s. Returns
 * length (not including NUL) or -1 for a result too large for the reader. */
.globl elan_format_settings
elan_format_settings:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    mov r12, rdi
    mov r13, rsi
    mov r14, rdx
    mov rdi, r13
    test r12, r12
    jz .Ltelemetry
    lea rsi, [rip+.Ldefault]
    call elan_append_z
    jc .Lfull
    mov rsi, r12
    call .Lstring
    jc .Lfull
.Ltelemetry:
    lea rsi, [rip+.Ltelemetry_false]
    lea rax, [rip+.Ltelemetry_true]
    cmp byte ptr [rip+elan_settings_telemetry], 0
    cmovne rsi, rax
    test r12, r12
    jnz .Lemit_telemetry
    inc rsi                        /* omit the newline when no default precedes */
.Lemit_telemetry:
    call elan_append_z
    jc .Lfull
    mov rsi, [rip+elan_settings_version]
    test rsi, rsi
    jne .Lversion
    lea rsi, [rip+.Ltwelve]
.Lversion:
    call elan_append_z
    jc .Lfull
    lea rsi, [rip+.Loverrides]
    call elan_append_z
    jc .Lfull
    mov r12, rdi
    mov rbp, [rip+elan_override_count]
    lea r15, [rip+elan_override_entries]
    call elan_sort_overrides
    mov rdx, r14
    mov rdi, r12
.Lrow:
    test rbp, rbp
    jz .Lsuccess
    mov rsi, [r15]
    cmp byte ptr [rsi], 0
    je .Lquoted_key
    mov rcx, rsi
.Lbare_test:
    movzx eax, byte ptr [rcx]
    inc rcx
    test al, al
    jz .Lbare_key
    cmp al, '-'
    je .Lbare_test
    cmp al, '_'
    je .Lbare_test
    lea r8d, [rax-'0']
    cmp r8d, 9
    jbe .Lbare_test
    or al, 32
    sub al, 'a'
    cmp al, 25
    jbe .Lbare_test
.Lquoted_key:
    call .Lstring
    jmp .Lkey_done
.Lbare_key:
    call elan_append_z
.Lkey_done:
    jc .Lfull
    lea rsi, [rip+.Lequals]
    call elan_append_z
    jc .Lfull
    mov rsi, [r15+8]
    call .Lstring
    jc .Lfull
    lea rsi, [rip+.Lnewline]
    call elan_append_z
    jc .Lfull
    add r15, 16
    dec rbp
    jmp .Lrow
.Lsuccess:
    mov rax, rdi
    sub rax, r13
    jmp .Lreturn
.Lfull:
    mov rax, -1
.Lreturn:
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret

/* Sort in-memory entries in place. Insertion sort reuses the existing
 * pairs and leaves already sorted input in linear time. */
.globl elan_sort_overrides
elan_sort_overrides:
    push rbx
    push rbp
    push r15
    mov rbp, [rip+elan_override_count]
    lea r15, [rip+elan_override_entries]
    /* BTreeMap orders keys lexicographically by unsigned UTF-8 bytes. */
    mov ebx, 1
.Linsertion:
    cmp rbx, rbp
    jae .Lsorted
    mov r8, rbx
    shl r8, 4
    add r8, r15
    mov r9, [r8]
    mov r10, [r8+8]
.Lplace:
    cmp r8, r15
    je .Lsave
    mov rsi, r9
    mov rdi, [r8-16]
.Lcompare:
    lodsb
    cmp al, [rdi]
    jb .Lshift
    ja .Lsave
    inc rdi
    test al, al
    jnz .Lcompare
    jmp .Lsave
.Lshift:
    mov rax, [r8-16]
    mov rcx, [r8-8]
    mov [r8], rax
    mov [r8+8], rcx
    sub r8, 16
    jmp .Lplace
.Lsave:
    mov [r8], r9
    mov [r8+8], r10
    inc rbx
    jmp .Linsertion
.Lsorted:
    pop r15
    pop rbp
    pop rbx
    ret

/* Append a TOML basic string; use short escapes first, otherwise uppercase
 * hexadecimal for ASCII control characters. UTF-8 bytes pass unchanged. */
.Lstring:
    mov al, '"'
    call .Lbyte
    jc .Lstring_ret
.Lnext:
    lodsb
    test al, al
    jz .Lclose
    cmp al, '"'
    je .Lshort
    cmp al, 92
    je .Lshort
    cmp al, 0x20
    jb .Lcontrol
    cmp al, 0x7f
    je .Lunicode
.Lliteral:
    call .Lbyte
    jnc .Lnext
.Lstring_ret:
    ret
.Lcontrol:
    lea ecx, [rax-8]
    and ecx, 255
    cmp ecx, 5
    ja .Lunicode
    lea r8, [rip+.Lshorts]
    mov cl, [r8+rcx]
    test cl, cl
    jz .Lunicode
    mov al, cl
.Lshort:
    mov cl, al
    mov al, 92
    call .Lbyte
    jc .Lstring_ret
    mov al, cl
    jmp .Lliteral
.Lunicode:
    lea rcx, [rdi+6]
    cmp rcx, rdx
    jae .Loverflow
    mov dword ptr [rdi], 0x3030755c        /* backslash, u, 0, 0 */
    movzx ecx, al
    and eax, 15
    shr ecx, 4
    lea r8, [rip+.Lhex]
    mov cl, [r8+rcx]
    mov al, [r8+rax]
    mov [rdi+4], cl
    mov [rdi+5], al
    add rdi, 6
    jmp .Lnext
.Lclose:
    mov al, '"'
    call .Lbyte
    jc .Lstring_ret
    mov byte ptr [rdi], 0
    ret
.Lbyte:
    lea r8, [rdi+1]
    cmp r8, rdx
    jae .Loverflow
    stosb
    clc
    ret
.Loverflow:
    stc
    ret
.section .rodata
.Ldefault: .asciz "default_toolchain = "
.Ltelemetry_false: .asciz "\ntelemetry = false\nversion = \""
.Ltelemetry_true: .asciz "\ntelemetry = true\nversion = \""
.Ltwelve: .asciz "12"
.Loverrides: .asciz "\"\n\n[overrides]\n"
.Lequals: .asciz " = "
.Lnewline: .asciz "\n"
.Lshorts: .byte 'b', 't', 'n', 0, 'f', 'r'
.Lhex: .ascii "0123456789ABCDEF"
.section .note.GNU-stack,"",@progbits
