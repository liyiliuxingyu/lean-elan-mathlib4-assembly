/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* Elan v4.2.4 directory overrides. Pure Linux x86-64. */
.intel_syntax noprefix
.equ CAP, 4096
.equ LIST, 1
.equ SET, 2
.equ UNSET_CWD, 3
.equ UNSET_PATH, 4
.equ UNSET_MISSING, 5
.equ MAX_ENTRIES, 2048

.text
/* rdi=Elan home, rsi=optional name/path, edx=operation. Never returns. */
.globl elan_override_main
elan_override_main:
    mov r12, rdi
    mov ebp, edx
    mov [rip+.Largument], rsi
    cmp ebp, SET
    jne .Lcurrent
    mov rdi, rsi
    xor esi, esi
    mov rdx, r12
    call elan_select_cached_for_command   /* resolve the explicit name, do not install */
    test rax, rax
    jz elan_command_selection_error
    mov [rip+.Ldescriptor], rax
.Lcurrent:
    cmp ebp, SET
    je .Lgetcwd
    cmp ebp, UNSET_CWD
    jne .Lsettings
.Lgetcwd:
    lea rdi, [rip+.Lcwd]
    mov esi, CAP
    mov eax, 79
    syscall
    test rax, rax
    js .Lcwd_error
    cmp ebp, UNSET_CWD
    jne .Lcwd_display
    /* Upstream unset converts current_dir with to_str().unwrap(). */
    lea rsi, [rax-1]
    call elan_manage_utf8
    test eax, eax
    jz .Linvalid_cwd
    lea rdi, [rip+.Lcwd]
    jmp .Lsave_cwd
.Lcwd_display:
    call .Ldisplay_path
    mov rdi, rax
.Lsave_cwd:
    mov [rip+.Largument], rdi
.Lsettings:
    mov rdi, r12
    mov edx, ebp
    jmp elan_edit_override_settings

/* Called under the settings transaction's lock. Return EAX=1 for a write,
 * 0 for a read. Reports for unset and list are emitted after any publication. */
.globl elan_override_apply
elan_override_apply:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    mov ebp, edi
    cmp ebp, LIST
    je .Lsort_only
    cmp ebp, SET
    je .Lset
    cmp ebp, UNSET_MISSING
    je .Lcollect
    mov rdi, [rip+.Largument]
    mov [rip+.Lrequests], rdi
    mov qword ptr [rip+.Lrequest_count], 1
    jmp .Lremove_all
.Lset:
    mov rdi, [rip+.Largument]      /* getcwd already returned the physical path */
    call .Lentry
    jc .Lset_value
    cmp qword ptr [rip+elan_override_count], MAX_ENTRIES
    jae .Ltoo_many
    mov rcx, [rip+.Largument]
    mov [rax], rcx
    inc qword ptr [rip+elan_override_count]
.Lset_value:
    mov rcx, [rip+.Ldescriptor]
    mov [rax+8], rcx
    /* add_override notifies before SettingsFile::write_settings. */
    mov edi, 2
    lea rsi, [rip+.Loverride]
    call elan_manage_write
    mov rsi, [rip+.Largument]
    call elan_manage_write
    lea rsi, [rip+.Lset_to]
    call elan_manage_write
    mov rsi, [rip+.Ldescriptor]
    call elan_manage_write
    lea rsi, [rip+.Lquote]
    call elan_manage_write
    jmp .Lchanged
.Lcollect:
    call elan_sort_overrides
    lea r12, [rip+elan_override_entries]
    mov r13, [rip+elan_override_count]
    lea r14, [rip+.Lrequests]
    xor ebx, ebx
.Lscan:
    test r13, r13
    jz .Lcollected
    mov rdi, [r12]
    call .Lis_dir
    test eax, eax
    jnz .Ladvance
    mov rax, [r12]
    mov [r14+rbx*8], rax
    inc rbx
.Ladvance:
    add r12, 16
    dec r13
    jmp .Lscan
.Lcollected:
    mov [rip+.Lrequest_count], rbx
    test rbx, rbx
    jz .Lread
.Lremove_all:
    xor ebx, ebx
    lea r12, [rip+.Lrequests]
    lea r13, [rip+.Lremoved]
.Lremove:
    mov rdi, [r12+rbx*8]
    call .Lcanonical_key
    mov rdi, rax
    call .Lentry
    setc [r13+rbx]
    jnc .Lnext
    /* The request snapshot owns key pointers into the TOML text, so they
     * stay valid while the pair array shrinks. Keep other keys in order. */
    lea rdi, [rip+elan_override_entries]
    mov rcx, [rip+elan_override_count]
    dec rcx
    mov [rip+elan_override_count], rcx
    shl rcx, 4
    add rcx, rdi
    sub rcx, rax
    shr rcx, 3
    mov rdi, rax
    lea rsi, [rax+16]
    rep movsq
.Lnext:
    inc rbx
    cmp rbx, [rip+.Lrequest_count]
    jb .Lremove
.Lchanged:
    mov eax, 1
    jmp .Lapply_done
.Lsort_only:
    call elan_sort_overrides
.Lread:
    xor eax, eax
.Lapply_done:
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret

/* A settings path key is canonical when the input exists, verbatim otherwise.
 * O_PATH follows symlinks without opening files/devices for I/O or reading a
 * directory. procfs exposes the kernel's absolute path for that descriptor. */
.Lcanonical_key:
    push rbx
    mov rbx, rdi
    mov esi, 0x280000              /* O_PATH | O_CLOEXEC */
    mov eax, 2
    syscall
    test rax, rax
    js .Lverbatim
    mov r9, rax
.ifdef WIN64
    mov rdi, rax
    lea rsi, [rip+.Lcanonical]
    mov edx, CAP
    mov eax, 0x501                  /* GetFinalPathNameByHandleW */
.else
    lea rsi, [rip+.Lfd_end]
    mov byte ptr [rsi], 0
    mov r8d, 10
.Lfd_digits:
    xor edx, edx
    div r8d
    add dl, '0'
    dec rsi
    mov [rsi], dl
    test eax, eax
    jnz .Lfd_digits
    lea rdi, [rip+.Lfd_digits_start]
    lea rdx, [rip+.Lfd_end+1]
    call elan_append_z
    lea rdi, [rip+.Lproc_fd]
    lea rsi, [rip+.Lcanonical]
    mov edx, CAP
    mov eax, 89
.endif
    syscall
    mov r10, rax
    mov rdi, r9
    mov eax, 3
    syscall
    cmp r10, CAP
    jae .Lwarn                     /* negative errno or overflow */
    mov byte ptr [rsi+r10], 0
    mov rdi, rsi
    pop rbx
    jmp .Ldisplay_path
.Lwarn:
    mov edi, 2
    lea rsi, [rip+.Lcanonical_warning]
    call elan_manage_write
    mov rsi, rbx
    call elan_manage_write
    lea rsi, [rip+.Lquote]
    call elan_manage_write
.Lverbatim:
    mov rax, rbx
    pop rbx
    ret

/* Rust Path::display emits U+FFFD once per ill-formed UTF-8 subsequence.
 * Source is a bounded kernel path; each raw byte needs at most three bytes. */
.globl elan_display_path
elan_display_path:
.Ldisplay_path:
    push rbx
    push r12
    push r13
    push r14
    sub rsp, 8
    mov r12, rdi
    call elan_strlen
    mov r13, rax
    lea r14, [rip+.Ldisplay_buffer]
    mov qword ptr [rsp], 0
.Lutf8_char:
    mov rbx, [rsp]
    cmp rbx, r13
    jae .Lutf8_done
    mov rdi, r12
    mov rsi, r13
    mov rdx, rsp
    call _ZN4lean17validate_utf8_oneEPKhmRm
    lea rsi, [r12+rbx]
    test eax, eax
    jz .Lreplacement
    mov rcx, [rsp]
    sub rcx, rbx
    mov rdi, r14
    rep movsb
    mov r14, rdi
    jmp .Lutf8_char
.Lreplacement:
    mov word ptr [r14], 0xbfef
    mov byte ptr [r14+2], 0xbd
    add r14, 3
    inc rbx
    movzx eax, byte ptr [rsi]
    cmp eax, 0xe0
    jb .Lconsumed
    cmp eax, 0xf4
    ja .Lconsumed
    movzx ecx, byte ptr [rsi+1]
    lea edx, [rcx-0x80]
    cmp edx, 0x3f
    ja .Lconsumed
    cmp eax, 0xe0
    jne .Lsurrogate
    cmp ecx, 0xa0
    jb .Lconsumed
.Lsurrogate:
    cmp eax, 0xed
    jne .Lplane
    cmp ecx, 0xa0
    jae .Lconsumed
.Lplane:
    cmp eax, 0xf0
    jne .Lscalar_limit
    cmp ecx, 0x90
    jb .Lconsumed
.Lscalar_limit:
    cmp eax, 0xf4
    jne .Lsecond_ok
    cmp ecx, 0x90
    jae .Lconsumed
.Lsecond_ok:
    inc rbx
    cmp eax, 0xf0
    jb .Lconsumed
    movzx ecx, byte ptr [rsi+2]
    sub ecx, 0x80
    cmp ecx, 0x3f
    ja .Lconsumed
    inc rbx
.Lconsumed:
    mov [rsp], rbx
    jmp .Lutf8_char
.Lutf8_done:
    mov byte ptr [r14], 0
    lea rax, [rip+.Ldisplay_buffer]
    add rsp, 8
    pop r14
    pop r13
    pop r12
    pop rbx
    ret

/* rdi=key, rax=entry (or first free slot), CF=found. */
.Lentry:
    mov r8, rdi
    mov rcx, [rip+elan_override_count]
    lea rdx, [rip+elan_override_entries]
.Lentry_next:
    test rcx, rcx
    jz .Lmissing
    mov rsi, [rdx]
    mov rdi, r8
.Lbyte:
    lodsb
    cmp al, [rdi]
    jne .Lskip
    inc rdi
    test al, al
    jnz .Lbyte
    mov rax, rdx
    stc
    ret
.Lskip:
    add rdx, 16
    dec rcx
    jmp .Lentry_next
.Lmissing:
    mov rax, rdx
    clc
    ret
.Lis_dir:
    lea rsi, [rip+.Lstat]
    mov eax, 4
    syscall
    test rax, rax
    js .Lnot_dir
    mov eax, [rsi+24]
    and eax, 0xf000
    cmp eax, 0x4000
    sete al
    movzx eax, al
    ret
.Lnot_dir:
    xor eax, eax
    ret

/* rdi=operation, printed after a successful settings operation. */
.globl elan_override_report
elan_override_report:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    mov ebp, edi
    cmp ebp, LIST
    je .Llist
    cmp ebp, SET
    je .Lreport_done
    mov edi, 2
    cmp qword ptr [rip+.Lrequest_count], 0
    jne .Lnotices
    lea rsi, [rip+.Lnone_missing]
    call elan_manage_write
    jmp .Lreport_done
.Lnotices:
    lea r12, [rip+.Lrequests]
    lea r13, [rip+.Lremoved]
    xor ebx, ebx
.Lnotice:
    mov edi, 2
    lea rsi, [rip+.Lno_override]
    lea rax, [rip+.Loverride]
    cmp byte ptr [r13+rbx], 0
    cmovne rsi, rax
    call elan_manage_write
    mov rsi, [r12+rbx*8]
    call elan_manage_write
    lea rsi, [rip+.Lquote]
    lea rax, [rip+.Lremoved_text]
    cmp byte ptr [r13+rbx], 0
    cmovne rsi, rax
    call elan_manage_write
    inc rbx
    cmp rbx, [rip+.Lrequest_count]
    jb .Lnotice
    cmp ebp, UNSET_CWD
    jne .Lreport_done
    cmp byte ptr [r13], 0
    jne .Lreport_done
    lea rsi, [rip+.Lpath_hint]
    call elan_manage_write
    jmp .Lreport_done
.Llist:
    lea r12, [rip+elan_override_entries]
    mov r13, [rip+elan_override_count]
    test r13, r13
    jnz .Lrows
    mov edi, 1
    lea rsi, [rip+.Lempty]
    call elan_manage_write
    jmp .Lreport_done
.Lrows:
    xor ebp, ebp                   /* any missing directory */
.Lrow:
    mov rbx, [r12]
    mov rdi, rbx
    call .Lis_dir
    mov r14d, eax
    mov rsi, rbx
    /* format_path_for_display removes the first four bytes when the
     * Windows extended-path marker occurs anywhere in the string. */
.Lfind_marker:
    lodsb
    test al, al
    jz .Ldisplay
    cmp al, 92
    jne .Lfind_marker
    cmp byte ptr [rsi], 92
    jne .Lfind_marker
    cmp byte ptr [rsi+1], '?'
    jne .Lfind_marker
    cmp byte ptr [rsi+2], 92
    jne .Lfind_marker
    add rbx, 4
    mov al, [rbx]
    and al, 0xc0
    cmp al, 0x80
    je .Linvalid_slice
.Ldisplay:
    mov edi, 1
    mov rsi, rbx
    call elan_manage_write
    mov rsi, rbx
    xor ebx, ebx
.Lwidth:
    lodsb
    test al, al
    jz .Lwidth_done
    and al, 0xc0
    cmp al, 0x80                   /* Rust pads in Unicode scalar values */
    je .Lwidth
    inc ebx
    jmp .Lwidth
.Lwidth_done:
    test r14d, r14d
    jnz .Lpad
    mov ebp, 1
    lea rsi, [rip+.Lnot_directory]
    call elan_manage_write
    add ebx, OFFSET FLAT:.Lsuffix_len
.Lpad:
    cmp ebx, 40
    jae .Ldescriptor_column
    lea rsi, [rip+.Lspaces]
    add rsi, rbx
    call elan_manage_write
.Ldescriptor_column:
    lea rsi, [rip+.Ltab]
    call elan_manage_write
    mov rsi, [r12+8]
    call elan_manage_write
    lea rsi, [rip+.Lnewline]
    call elan_manage_write
    add r12, 16
    dec r13
    jnz .Lrow
    test ebp, ebp
    jz .Lreport_done
    lea rsi, [rip+.Lnewline]
    call elan_manage_write
    mov edi, 2
    lea rsi, [rip+.Lcleanup_hint]
    call elan_manage_write
.Lreport_done:
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret
.Ltoo_many:
    lea rsi, [rip+.Lcapacity]
    jmp .Lfail
.Lcwd_error:
    lea rsi, [rip+.Lcwd_failed]
.Lfail:
    mov edi, 2
    call elan_manage_write
    jmp elan_manage_fail
.Linvalid_cwd:
    lea rsi, [rip+.Lcwd_utf8]
    jmp .Lpanic
.Linvalid_slice:
    lea rsi, [rip+.Lslice_failed]
.Lpanic:
    mov edi, 2
    call elan_manage_write
    mov edi, 101
    mov eax, 60
    syscall

.section .rodata
.Lspaces: .fill 40,1,32
    .byte 0
.Lnot_directory: .asciz " (not a directory)"
.equ .Lsuffix_len, .-.Lnot_directory-1
.Lempty: .asciz "no overrides\n"
.Loverride: .asciz "info: override toolchain for '"
.Lno_override: .asciz "info: no override toolchain for '"
.Lset_to: .asciz "' set to '"
.Lquote: .asciz "'\n"
.Lremoved_text: .asciz "' removed\n"
.Ltab: .asciz "\t"
.Lnewline: .asciz "\n"
.Lnone_missing: .asciz "info: no nonexistent paths detected\n"
.Lpath_hint: .asciz "info: you may use `--path <path>` option to remove override toolchain for a specific path\n"
.Lcleanup_hint: .asciz "info: you may remove overrides for non-existent directories with\n`elan override unset --nonexistent`\n"
.Lcanonical_warning: .asciz "warning: could not canonicalize path: '"
.Lcapacity: .asciz "error: settings contain too many directory overrides\n"
.Lcwd_failed: .asciz "error: could not determine the current directory\n"
.Lcwd_utf8: .asciz "error: current directory is not UTF-8\n"
.Lslice_failed: .asciz "error: path display offset is not a UTF-8 character boundary\n"
.section .data
.Lproc_fd: .ascii "/proc/self/fd/"
.Lfd_digits_start: .skip 12
.Lfd_end: .byte 0
.section .bss
.balign 8
.Largument: .skip 8
.Ldescriptor: .skip 8
.Lrequest_count: .skip 8
.Lrequests: .skip MAX_ENTRIES*8
.Lremoved: .skip MAX_ENTRIES
.Lcwd: .skip CAP
.Ldisplay_buffer: .skip CAP*3
.Lcanonical: .skip CAP
.Lstat: .skip 144
.section .note.GNU-stack,"",@progbits
