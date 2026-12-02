/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* Elan v4.2.4 Unix multicall dispatch. argv[0] is the invoked name, including
 * when the executable itself was reached through a hard link or symlink. */
.intel_syntax noprefix
.text
.globl elan_parse_proxy_args
/* rdi=argv. Return zero for elan mode, otherwise rax=child argv, rdx=optional
 * explicit toolchain. The first child argument is inspected as UTF-8, while
 * the rest are forwarded as native Unix strings. */
elan_parse_proxy_args:
    push rbx
    push rbp
    mov rbx, rdi
    mov rdi, [rbx]
    test rdi, rdi
    jz .Lno_name
    call .Lutf8
    mov rdi, [rbx]
    call elan_strlen
    lea rsi, [rdi+rax]
.Llast:
    cmp rsi, rdi
    je .Lno_name
    cmp byte ptr [rsi-1], '/'
    jne .Lcomponent
    dec rsi
    jmp .Llast
.Lcomponent:
    mov rbp, rsi
.Lbegin:
    cmp rbp, rdi
    je .Lcomponent_ready
    cmp byte ptr [rbp-1], '/'
    je .Lcomponent_ready
    dec rbp
    jmp .Lbegin
.Lcomponent_ready:
    mov byte ptr [rsi], 0
    cmp byte ptr [rbp], '.'
    jne .Ldispatch
    cmp byte ptr [rbp+1], 0
    jne .Lparent
    mov rsi, rbp                    /* Path::file_name skips a trailing "." */
    jmp .Llast
.Lparent:
    cmp word ptr [rbp+1], '.'
    je .Lno_name
.Ldispatch:
    mov rdi, rbp
    lea rsi, [rip+.Lelan]
    call .Lprefix
    jne .Lproxy
    cmp byte ptr [rdi], 0
    je .Lmanager
    cmp byte ptr [rdi], '.'
    jne .Lcheck_init
    /* file_stem("elan.ext") = "elan", file_stem("elan.x.y") = "elan.x". */
.Lextension:
    inc rdi
    cmp byte ptr [rdi], '.'
    je .Lproxy
    cmp byte ptr [rdi], 0
    jne .Lextension
.Lmanager:
    xor eax, eax
    jmp .Ldone
.Lcheck_init:
    lea rsi, [rip+.Linit]
    call .Lprefix
    je .Linstaller
    lea rdi, [rbp+4]
    lea rsi, [rip+.Lsetup]
    call .Lprefix
    je .Linstaller
.Lproxy:
    xor edx, edx
    mov rdi, [rbx+8]
    test rdi, rdi
    jz .Lchild
    call .Lutf8
    xor edx, edx
    mov rdi, [rbx+8]
    cmp byte ptr [rdi], '+'
    jne .Lchild
    lea rdx, [rdi+1]
    add rbx, 8                      /* reuse selector slot for the program */
.Lchild:
    mov [rbx], rbp
    mov rax, rbx
.Ldone:
    pop rbp
    pop rbx
    ret
/* Compare up to the NUL of the short pattern. ZF is set on a match, with
 * rdi immediately after the matching prefix. */
.Lprefix:
    lodsb
    test al, al
    jz .Lreturn
    cmp al, [rdi]
    jne .Lreturn
    inc rdi
    jmp .Lprefix
.Lreturn:
    ret
.Lutf8:
    call elan_strlen
    mov rsi, rax
    call elan_manage_utf8
    test eax, eax
    jz elan_command_bad_argument
    ret
.Lno_name:
    lea rsi, [rip+.Lno_name_text]
    jmp .Lfail
.Linstaller:
    lea rsi, [rip+.Linstaller_text]
.Lfail:
    mov edi, 2
    call elan_manage_write
    jmp elan_manage_fail
.section .rodata
.Lelan: .asciz "elan"
.Linit: .asciz "-init"
.Lsetup: .asciz "-setup"
.Lno_name_text: .asciz "error: couldn't determine self executable name\n"
.Linstaller_text: .asciz "error: elan self-installation is unavailable in this build\n"
.section .note.GNU-stack,"",@progbits
