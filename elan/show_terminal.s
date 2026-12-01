/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* Fetch the bold and normal attributes used by show headers from terminal
 * data on Linux. Output redirected to an ordinary file or pipe stays plain. */
.intel_syntax noprefix
.text
/* rdi=envp; fill elan_show_bold/reset when stdout is a recognized terminal. */
.globl elan_show_terminal
elan_show_terminal:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    mov r12, rdi
    mov edi, 1
    mov esi, 0x5401                 /* TCGETS */
    lea rdx, [rip+.Ldata]
    mov eax, 16
    syscall
    test rax, rax
    js .Ldone
    /* String comparisons stop on the first differing byte, including NUL. */
.Lenv:
    mov r9, [r12]
    test r9, r9
    jz .Lterm
    add r12, 8
    lea r10, [rip+.Lkeys]
.Lenv_key:
    mov rsi, [r10]
    test rsi, rsi
    jz .Lenv
    mov rdi, r9
    mov rcx, [r10+8]
    repe cmpsb
    je .Lsave
    add r10, 24
    jmp .Lenv_key
.Lsave:
    mov rax, [r10+16]
    mov [rax], rdi
    jmp .Lenv
.Lterm:
    mov r13, [rip+.Lterm_name]
    test r13, r13
    jz .Ldone
    mov rdi, r13
    call elan_strlen
    test rax, rax
    jz .Ldone
    mov rsi, rax
    call elan_manage_utf8
    test eax, eax
    jz .Ldone
    mov rsi, r13
.Lname_byte:
    lodsb
    cmp al, '/'
    je .Ldone
    test al, al
    jnz .Lname_byte
    cmp byte ptr [r13], '.'
    je .Ldone
    mov rdi, r13
    call elan_strlen
    mov rsi, rax
    lea rdx, [rip+.Lpos]
    call _ZN4lean9next_utf8EPKcmRm
    mov rsi, r13
    mov rcx, [rip+.Lpos]
    lea rdi, [rip+.Linitial]
    rep movsb
    lea rdi, [rip+.Lhex_end]
    lea rsi, [rip+.Lhex_digits]
.Lhex:
    mov edx, eax
    and edx, 15
    mov dl, [rsi+rdx]
    dec rdi
    mov [rdi], dl
    shr eax, 4
    jne .Lhex
    mov [rip+.Lhex_initial], rdi
    lea rbx, [rip+.Ldirs]
    cmp qword ptr [rip+.Lcustom_dirs], 0
    je .Lprepare
    lea rbx, [rip+.Lno_dirs]       /* TERMINFO_DIRS replaces default list */
    mov qword ptr [rip+.Lhome], 0
.Lprepare:
    mov r14, [rip+.Lcustom]
    test r14, r14
    jz .Lnext_dir
    cmp byte ptr [r14], 0
    jne .Ltry
.Lnext_dir:
    mov rsi, [rip+.Lcustom_dirs]
    test rsi, rsi
    jz .Lhome_dir
    mov rdi, rsi
.Lseparator:
    lodsb
    cmp al, ':'
    je .Lmore_dirs
    test al, al
    jne .Lseparator
    mov qword ptr [rip+.Lcustom_dirs], 0
    jmp .Lcomponent_length
.Lmore_dirs:
    mov [rip+.Lcustom_dirs], rsi
.Lcomponent_length:
    mov rcx, rsi
    sub rcx, rdi
    dec rcx
    lea r14, [rip+.Lsystem]
    jz .Ltry
    cmp rcx, 4095
    ja .Lnext_dir
    mov rsi, rdi
    lea rdi, [rip+.Lbase]
    mov r14, rdi
    rep movsb
    mov byte ptr [rdi], 0
    jmp .Ltry
.Lhome_dir:
    mov rsi, [rip+.Lhome]
    test rsi, rsi
    jz .Lsystem_dir
    mov qword ptr [rip+.Lhome], 0
    cmp byte ptr [rsi], 0
    je .Lsystem_dir
    lea rdi, [rip+.Lbase]
    mov r14, rdi
    lea rdx, [rip+.Lbase+4096]
    call elan_append_z
    jc .Lsystem_dir
    lea rsi, [rip+.Ldot_terminfo]
    call elan_join_component
    jnc .Ltry
.Lsystem_dir:
    mov r14, [rbx]
    add rbx, 8
    test r14, r14
    jz .Lansi_fallback
.Ltry:
    lea rbp, [rip+.Linitial]
.Ltry_initial:
    mov rsi, r14
    lea rdi, [rip+.Lpathname]
    lea rdx, [rip+.Lpathname+4096]
    call elan_append_z
    jc .Lnext_dir
    mov rsi, rbp
    call elan_join_component
    jc .Lnext_dir
    mov rsi, r13
    call elan_join_component
    jc .Lnext_dir
    lea rdi, [rip+.Lpathname]
    mov esi, 0x80800               /* O_CLOEXEC | O_NONBLOCK */
    mov eax, 2
    syscall
    test rax, rax
    jns .Lopened
    cmp rbp, [rip+.Lhex_initial]
    je .Lnext_dir
    mov rbp, [rip+.Lhex_initial]
    jmp .Ltry_initial
.Lopened:
    mov rbp, rax
    xor r12d, r12d
.Lread:
    mov rdi, rbp
    lea rsi, [rip+.Ldata]
    add rsi, r12
    mov edx, 65536
    sub rdx, r12
    xor eax, eax
    syscall
    cmp eax, -4
    je .Lread
    test rax, rax
    js .Linvalid_fd
    jz .Lclose
    add r12, rax
    cmp r12, 65536
    jb .Lread
    jmp .Lclose
.Linvalid_fd:
    xor r12d, r12d
.Lclose:
    mov rdi, rbp
    mov eax, 3
    syscall
    cmp r12, 12
    jb .Ldone
    lea rdi, [rip+.Ldata]
    movzx eax, word ptr [rdi]
    mov ecx, 2
    cmp eax, 0x011a
    je .Llayout
    cmp eax, 0x021e
    jne .Ldone
    mov ecx, 4
.Llayout:
    movzx eax, word ptr [rdi+2]     /* names, booleans, then align to 2 */
    movzx edx, word ptr [rdi+4]
    lea eax, [rax+rdx+13]
    and eax, -2
    movzx edx, word ptr [rdi+6]     /* 16- or 32-bit numeric capabilities */
    imul edx, ecx
    add eax, edx
    movzx edx, word ptr [rdi+8]     /* count of string offset entries */
    cmp edx, 39
    jbe .Ldone
    lea ecx, [rax+rdx*2]
    movzx edx, word ptr [rdi+10]    /* bytes in string table */
    lea r8d, [rcx+rdx]
    cmp r8, r12
    ja .Ldone
    lea r14, [rdi+rax]              /* offsets */
    lea r13, [rdi+rcx]              /* strings */
    lea r12, [r13+rdx]              /* one-past-end */
    mov edi, 27                     /* enter_bold_mode */
    lea rsi, [rip+.Lbold]
    call .Lcapability
    mov [rip+elan_show_bold], rax
    mov edi, 39                     /* exit_attribute_mode */
    lea rsi, [rip+.Lreset]
    call .Lcapability
    mov [rip+elan_show_reset], rax
    jmp .Ldone
.Lansi_fallback:
    lea rbx, [rip+.Lprefixes]
.Lprefix:
    mov rsi, [rbx]
    test rsi, rsi
    jz .Ldone
    mov rdi, r13
.Lprefix_byte:
    lodsb
    test al, al
    jz .Lansi
    scasb
    je .Lprefix_byte
    add rbx, 8
    jmp .Lprefix
.Lansi:
    lea rax, [rip+.Lansi_bold]
    mov [rip+elan_show_bold], rax
    lea rax, [rip+.Lansi_reset]
    mov [rip+elan_show_reset], rax
.Ldone:
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret
/* Literal unparameterized attribute, skipping terminfo padding directives. */
.Lcapability:
    movsx rax, word ptr [r14+rdi*2]
    test rax, rax
    js .Labsent
    add rax, r13
    mov r8, rsi
    lea rcx, [rsi+255]
.Lbyte:
    cmp rax, r12
    jae .Labsent
    cmp rsi, rcx
    jae .Labsent
    mov dl, [rax]
    inc rax
    cmp dl, '$'
    jne .Lliteral
    cmp rax, r12
    jae .Labsent
    cmp byte ptr [rax], '<'
    jne .Lliteral
.Lskip:
    cmp rax, r12
    jae .Labsent
    mov dl, [rax]
    inc rax
    test dl, dl
    jz .Labsent
    cmp dl, '>'
    jne .Lskip
    jmp .Lbyte
.Lliteral:
    mov [rsi], dl
    inc rsi
    test dl, dl
    jnz .Lbyte
    mov rax, r8
    ret
.Labsent:
    xor eax, eax
    ret
.section .rodata
.Lterm_key: .ascii "TERM="
.Linfo_key: .ascii "TERMINFO="
.Ldirs_key: .ascii "TERMINFO_DIRS="
.Lhome_key: .ascii "HOME="
.Ldot_terminfo: .asciz ".terminfo"
.Lhex_digits: .ascii "0123456789abcdef"
.Lansi_bold: .asciz "\033[1m"
.Lansi_reset: .asciz "\033[0m"
.balign 8
.Lkeys:
    .quad .Lterm_key,5,.Lterm_name, .Linfo_key,9,.Lcustom
    .quad .Ldirs_key,14,.Lcustom_dirs, .Lhome_key,5,.Lhome, 0

.Lsystem: .asciz "/usr/share/terminfo"
.Llib: .asciz "/lib/terminfo"
.Letc: .asciz "/etc/terminfo"
.balign 8
.Ldirs: .quad .Letc,.Llib,.Lsystem,0
.Lno_dirs: .quad 0
.Lprefixes: .quad .Lpre_Eterm, .Lpre_ansi, .Lpre_eterm, .Lpre_iterm, .Lpre_konsole, .Lpre_linux, .Lpre_mrxvt, .Lpre_msyscon, .Lpre_rxvt, .Lpre_screen, .Lpre_tmux, .Lpre_xterm, 0
.Lpre_Eterm: .asciz "Eterm"
.Lpre_ansi: .asciz "ansi"
.Lpre_eterm: .asciz "eterm"
.Lpre_iterm: .asciz "iterm"
.Lpre_konsole: .asciz "konsole"
.Lpre_linux: .asciz "linux"
.Lpre_mrxvt: .asciz "mrxvt"
.Lpre_msyscon: .asciz "msyscon"
.Lpre_rxvt: .asciz "rxvt"
.Lpre_screen: .asciz "screen"
.Lpre_tmux: .asciz "tmux"
.Lpre_xterm: .asciz "xterm"
.section .bss
.balign 8
.globl elan_show_bold, elan_show_reset
elan_show_bold: .skip 8
elan_show_reset: .skip 8
.Lpos: .skip 8
.Lhex_initial: .skip 8
.Lterm_name: .skip 8
.Lcustom: .skip 8
.Lcustom_dirs: .skip 8
.Lhome: .skip 8
.Lbase: .skip 4096
.Linitial: .skip 5
.Lhex_space: .skip 8
.Lhex_end: .skip 1
.Lpathname: .skip 4096
.Ldata: .skip 65536
.Lbold: .skip 256
.Lreset: .skip 256
.section .note.GNU-stack,"",@progbits
