/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* Shared settings transaction for the default and override commands. */
.intel_syntax noprefix
.equ CAP, 4096
.equ FILE_CAP, 65536
.text
.globl elan_set_default
/* rdi=absolute Elan home, rsi=original name. Single-shot manager entry. */
elan_set_default:
    mov r12, rsi
    mov r13, rdi
    mov rdi, r12
    call elan_strlen
    mov rsi, rax
    call elan_manage_utf8
    test eax, eax
    jz elan_command_bad_argument
    mov rdi, r12
    xor esi, esi
    mov rdx, r13
    call elan_validate_default
    test rax, rax
    jz elan_command_selection_error

    jmp .Lsettings
/* Setup has already resolved the supplied name. Publish its original spelling
 * through the same transaction, then return so setup can write its env file. */
.globl elan_setup_default
elan_setup_default:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp, 8                    /* jump targets below expect an aligned stack */
    mov byte ptr [rip+.Lsetup], 1
    mov r12, rsi
    mov r13, rdi
    jmp .Lsettings
/* Called from the override manager after resolving the descriptor and path.
 * rdi=absolute home, edx=operation, handled under the same folder lock. */
.globl elan_edit_override_settings
elan_edit_override_settings:
    mov r13, rdi
    mov [rip+.Loperation], edx
.Lsettings:
    lea rdi, [rip+.Lpath]
    lea rdx, [rip+.Lpath+CAP]
    mov rsi, r13
    call elan_append_z
    jc .Ltoo_long
    lea rsi, [rip+.Lfilename]
    call elan_join_component
    jc .Ltoo_long
    /* Follow final-component links, including relative and dangling links.
     * Renaming the target leaves the user's settings symlink in place. */
    mov ebp, 40
.Lfollow:
    lea rdi, [rip+.Lpath]
    lea rsi, [rip+.Llink]
    mov edx, CAP
    mov eax, 89                    /* readlink */
    syscall
    cmp eax, -22                   /* not a symbolic link */
    je .Ldirectory
    cmp eax, -2                    /* first-use or dangling symlink */
    je .Ldirectory
    test rax, rax
    js .Lio
    cmp eax, CAP
    jae .Ltoo_long
    dec ebp
    js .Lloop
    mov byte ptr [rsi+rax], 0
.ifdef WIN64
    cmp byte ptr [rsi+1], ':'
    je .Lcopy_target
.endif
    cmp byte ptr [rsi], '/'
    je .Lcopy_target
    call .Lbasename
.Lcopy_target:
    lea rsi, [rip+.Llink]
    lea rdx, [rip+.Lpath+CAP]
    call elan_append_z
    jc .Ltoo_long
    jmp .Lfollow

.Ldirectory:
    call .Lbasename
    mov r15, rdi                   /* basename after final separator */
    mov byte ptr [r15-1], 0
    lea rdi, [rip+.Lpath]
    cmp byte ptr [rdi], 0
    jne .Lopen_parent
    lea rdi, [rip+.Lroot]
.Lopen_parent:
    mov esi, 0x90000               /* O_DIRECTORY | O_CLOEXEC */
    mov eax, 2
    syscall
    mov byte ptr [r15-1], '/'
    test rax, rax
    js .Lio
    mov r14, rax
.Llock:
    mov rdi, r14
    mov esi, 2                     /* lock parent through read / replace */
    mov eax, 73
    syscall
    cmp eax, -4
    je .Llock
    test rax, rax
    js .Lio
    mov rdi, r14
    mov rsi, r15
    mov edx, 0xa0800               /* O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK | O_RDONLY */
    mov eax, 257                   /* openat; enforce access to original file */
    syscall
    mov [rip+.Lsource], rax
    cmp eax, -2
    je .Lfirst_use
    test rax, rax
    js .Lio
    mov rdi, rax
    lea rsi, [rip+.Lstat]
    mov eax, 5                     /* fstat */
    syscall
    test rax, rax
    js .Lio
    mov eax, [rsi+24]
    and eax, 0xf000
    cmp eax, 0x8000
    jne .Lbad_settings
    mov rdi, [rip+.Lsource]
    lea rsi, [rip+.Linput]
    call elan_read_utf8_fd
    test eax, eax
    js .Lbad_settings
    lea rdi, [rip+.Linput]
    call elan_settings_default
    cmp rax, -1
    je .Lbad_settings
    jmp .Lapply
.Lfirst_use:
    xor eax, eax
.Lapply:
    mov edi, [rip+.Loperation]
    test edi, edi
    jz .Lwrite_access
    mov r12, rax                   /* keep any default when managing overrides */
    call elan_override_apply
    test eax, eax
    jnz .Lwrite_access
    cmp qword ptr [rip+.Lsource], 0
    jns .Lnotice_after_commit      /* read-only operation on existing metadata */
.Lwrite_access:
    cmp qword ptr [rip+.Lsource], 0
    js .Lformat
    mov rdi, r14
    mov rsi, r15
    mov edx, 0xa0801               /* O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK | O_WRONLY */
    mov eax, 257
    syscall
    test rax, rax
    js .Lio
    mov rdi, rax
    mov eax, 3
    syscall
.Lformat:
    mov rdi, r12
    lea rsi, [rip+.Loutput]
    lea rdx, [rip+.Loutput+FILE_CAP+1]
    call elan_format_settings
    test rax, rax
    js .Llarge
    mov rbp, rax
    /* Publish a complete file by same-directory rename. An unpredictable
     * private name plus O_EXCL prevents overwriting unfinished transactions. */
.Ltemp:
    lea rdi, [rip+.Lrandom]
    mov esi, 8
    xor edx, edx
    mov eax, 318                   /* getrandom */
    syscall
    cmp eax, -4
    je .Ltemp
    test rax, rax
    js .Lio
    cmp eax, 8
    jne .Ltemp
    lea rdi, [rip+.Ldigits]
    lea rsi, [rip+.Lhex]
    mov rax, [rip+.Lrandom]
    mov ecx, 16
.Lhex_digit:
    mov edx, eax
    and edx, 15
    mov dl, [rsi+rdx]
    mov [rdi], dl
    inc rdi
    shr rax, 4
    dec ecx
    jne .Lhex_digit
    mov rdi, r14
    lea rsi, [rip+.Ltempname]
    mov edx, 0x800c1               /* O_CREAT | O_EXCL | O_CLOEXEC | O_WRONLY */
    mov r10d, 0666
    cmp qword ptr [rip+.Lsource], 0
    js .Lopen_temp
    mov r10d, 0600
.Lopen_temp:
    mov eax, 257
    syscall
    cmp eax, -17
    je .Ltemp
    test rax, rax
    js .Lio
    mov rbx, rax
    mov rdi, rbx
    lea rsi, [rip+.Loutput]
    mov rdx, rbp
.Lwrite:
    mov eax, 1
    syscall
    cmp eax, -4
    je .Lwrite
    test rax, rax
    js .Lrollback
    jz .Lshort_write
    add rsi, rax
    sub rdx, rax
    jne .Lwrite
    cmp qword ptr [rip+.Lsource], 0
    js .Lflush
.ifdef WIN64
    /* Finish with the reader while the parent lock is still held.
     * ReplaceFileW will merge existing Windows file metadata. */
    mov rdi, [rip+.Lsource]
    mov eax, 3
    syscall
    test rax, rax
    js .Lrollback
.else
    mov rdi, rbx
    mov esi, [rip+.Lstat+28]        /* uid, gid */
    mov edx, [rip+.Lstat+32]
    mov eax, 93                    /* fchown before fchmod (set-ID bits) */
    syscall
    test rax, rax
    js .Lrollback
    mov esi, [rip+.Lstat+24]
    and esi, 07777
    mov eax, 91
    syscall
    test rax, rax
    js .Lrollback
    call .Lcopy_xattrs
    test rax, rax
    js .Lrollback
.endif
.Lflush:
    mov rdi, rbx
    mov eax, 74                    /* fsync(temp) before publication */
    syscall
    cmp eax, -4
    je .Lflush
    test rax, rax
    js .Lrollback
    mov rdi, rbx
    mov eax, 3
    syscall
    test rax, rax
    js .Lrollback
    mov rdi, r14
    lea rsi, [rip+.Ltempname]
    mov rdx, r14
    mov r10, r15
    mov eax, 264                   /* renameat */
.ifdef WIN64
    cmp qword ptr [rip+.Lsource], 0
    js 1f
    mov eax, 0x504                 /* replace existing settings atomically */
1:
.endif
    syscall
    test rax, rax
    js .Lrollback
.Lnotice_after_commit:
    mov edi, [rip+.Loperation]
    test edi, edi
    jz .Ldefault_notice
    call elan_override_report
    jmp .Lsuccess
.Ldefault_notice:
    mov edi, 2
    lea rsi, [rip+.Lnotice]
    call elan_manage_write
    mov rsi, r12
    call elan_manage_write
    lea rsi, [rip+.Lquote]
    call elan_manage_write
.Lsuccess:
    cmp byte ptr [rip+.Lsetup], 0
    je .Lexit
    add rsp, 8
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret
.Lexit:
    xor edi, edi
    mov eax, 60
    syscall

/* Return address of final pathname component. Input .Lpath is absolute. */
.Lbasename:
    lea rdi, [rip+.Lpath]
    call elan_strlen
    add rdi, rax
.Lprevious:
    cmp byte ptr [rdi-1], '/'
    je .Lbase_done
    dec rdi
    jmp .Lprevious
.Lbase_done:
    ret

/* Copy existing xattrs, e.g. access ACLs and user metadata. Linux limits
 * both a value and the entire name list to 64 KiB. Refuse an update when an
 * attribute cannot be preserved. Other descriptors stay valid through exit. */
.Lcopy_xattrs:
    push rbp
    /* A temporary file can inherit an ACL even if the old file did not.
     * Remove that new ACL before restoring the source's attributes. */
    mov rdi, rbx
    lea rsi, [rip+.Lacl]
    mov eax, 199                   /* fremovexattr */
    syscall
    cmp eax, -61                   /* ENODATA */
    je .Lattrs
    cmp eax, -95                   /* ACLs can be absent on an xattr-capable FS */
    je .Lattrs
    test rax, rax
    js .Lattr_ret
.Lattrs:
    mov rdi, [rip+.Lsource]
    lea rsi, [rip+.Lxnames]
    mov edx, FILE_CAP
    mov eax, 196                   /* flistxattr */
    syscall
    cmp eax, -95                   /* unsupported by this filesystem */
    je .Lattr_ok
    test rax, rax
    jle .Lattr_ret
    lea rbp, [rsi+rax]
.Lattr:
    mov rdi, [rip+.Lsource]
    lea rdx, [rip+.Lxvalue]
    mov r10d, FILE_CAP
    mov eax, 193                   /* fgetxattr */
    syscall
    test rax, rax
    js .Lattr_ret
    mov r10, rax
    mov rdi, rbx
    xor r8d, r8d
    mov eax, 190                   /* fsetxattr */
    syscall
    test rax, rax
    js .Lattr_ret
.Lnext_name:
    lodsb
    test al, al
    jnz .Lnext_name
    cmp rsi, rbp
    jb .Lattr
.Lattr_ok:
    xor eax, eax
.Lattr_ret:
    pop rbp
    ret

.Lshort_write:
    mov eax, -5
.Lrollback:
    mov ebp, eax
    mov rdi, r14
    lea rsi, [rip+.Ltempname]
    xor edx, edx
    mov eax, 263                   /* unlinkat */
    syscall
    mov eax, ebp
.Lio:
    mov edx, eax
    lea rdi, [rip+.Lwrite_err]
    lea rsi, [rip+.Lpath]
    jmp elan_manage_io_error
.Ltoo_long:
    mov eax, -36
    jmp .Lio
.Lloop:
    mov eax, -40
    jmp .Lio
.Llarge:
    lea rsi, [rip+.Llarge_text]
    jmp .Lfail
.Lbad_settings:
    mov rsi, [rip+elan_settings_invalid_desc]
    test rsi, rsi
    jz .Lbad_general
    lea rdi, [rip+.Linvalid]
    lea rdx, [rip+.Lquote]
    jmp elan_manage_error
.Lbad_general:
    lea rsi, [rip+.Lbad_text]
.Lfail:
    mov edi, 2
    call elan_manage_write
    jmp elan_manage_fail
.section .rodata
.Lfilename: .asciz "settings.toml"
.Lroot: .asciz "/"
.Lacl: .asciz "system.posix_acl_access"
.Lhex: .ascii "0123456789abcdef"
.Linvalid: .asciz "error: invalid toolchain name: '"
.Lnotice: .asciz "info: default toolchain set to '"
.Lquote: .asciz "'\n"
.Lwrite_err: .asciz "error: could not write settings file: '"
.Lbad_text: .asciz "error: error parsing settings\n"
.Llarge_text: .asciz "error: settings exceed 65536 bytes\n"
.section .data
.Ltempname: .ascii ".elan-settings-"
.Ldigits: .asciz "0000000000000000"
.section .bss
.balign 8
.Loperation: .skip 8
.Lrandom: .skip 8
.Lsource: .skip 8
.Lstat: .skip 144
.Lpath: .skip CAP
.Llink: .skip CAP
.Linput: .skip FILE_CAP+1
.Loutput: .skip FILE_CAP+1
.Lxnames: .skip FILE_CAP
.Lxvalue: .skip FILE_CAP
.Lsetup: .skip 1
.section .note.GNU-stack,"",@progbits
