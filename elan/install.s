/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* Elan 4.2.4 install with an opt-in local release archive source. */
.intel_syntax noprefix
.text
.globl elan_install
/* rdi=Elan home, rsi=toolchain argv, rdx=environment. Does not return. */
elan_install:
    mov r12, rdi
    mov r13, rsi
    mov rbp, rdx
.Lnext:
    call elan_drop_installed_snapshot  /* earlier arguments may have changed installs */
    mov rdi, [r13]
    test rdi, rdi
    jz .Ldone
    call elan_strlen
    mov rsi, rax
    call elan_manage_utf8
    test eax, eax
    jz elan_command_bad_argument
    mov rdi, [r13]
    add r13, 8
    xor esi, esi
    mov rdx, r12
    call elan_select_cached_for_command
    test rax, rax
    jz elan_command_selection_error
    mov r14, rax
    mov ecx, edx
    mov r8, rax
    lea rdi, [rip+.Ldestination]
    lea rdx, [rip+.Ldestination+4096]
    mov rsi, r12
    call elan_toolchain_root
    jc .Llength
    lea rdi, [rip+.Ldestination]
    call elan_toolchain_exists
    test eax, eax
    jnz .Lalready
    mov rdi, r12
    mov rsi, r14
    lea rdx, [rip+.Ldestination]
    call elan_install_archive
    test eax, eax
    jnz .Lalready
    lea rsi, [rip+.Lnewline]
    mov edi, 1
    call elan_manage_write
    mov rsi, r14
    call elan_manage_write
    lea rsi, [rip+.Lbanner]
    call elan_manage_write
    lea rdi, [rip+.Ldestination]
    mov rsi, rbp
    call elan_show_version
    lea rsi, [rip+.Lnewline]
    mov edi, 1
    call elan_manage_write
    jmp .Lnext
.Lalready:
    mov edi, 2
    lea rsi, [rip+.Linfo_name]
    call elan_manage_write
    mov rsi, r14
    call elan_manage_write
    lea rsi, [rip+.Lalready_text]
    call elan_manage_write
    jmp .Lnext
.Ldone:
    xor edi, edi
    mov eax, 60
    syscall
.Llength:
    lea rsi, [rip+.Llength_text]
    jmp .Lfail

/* rdi=home, rsi=resolved descriptor, rdx=canonical installation pathname.
 * Returns 0 on publication, 1 if a concurrent installer won. All failures
 * finish before returning to a launcher. Each attempt owns only its newly
 * created temporary directory. RENAME_NOREPLACE preserves existing files. */
.globl elan_install_archive
elan_install_archive:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    mov r12, rdi
    mov rbp, rdx
    mov rax, [rip+elan_dist_archive_dir]
    test rax, rax
    jz .Lno_source
    cmp byte ptr [rax], 0
    je .Lno_source
    /* A caller can mask its owner's write/search bits. Keep private staging
     * traversable for extraction and rollback, then restore the original
     * process mask before returning to the command or starting the compiler. */
    xor edi, edi
    mov eax, 95                     /* umask */
    syscall
    mov [rip+.Lold_mask], eax
    mov edi, eax
    and edi, 077
    mov eax, 95
    syscall
    mov rdi, rbp
    call elan_strlen
    lea r13, [rbp+rax]
.Lbasename:
    dec r13
    cmp byte ptr [r13], '/'
    jne .Lbasename
    inc r13
    mov rdi, r12
    mov esi, 0x90000                /* RDONLY | DIRECTORY | CLOEXEC */
    mov eax, 2
    syscall
    test rax, rax
    js .Lhome_error
    mov rbx, rax
    mov rdi, rbx
    lea rsi, [rip+.Lchains]
    mov edx, 0777
    call .Lmkdir_open
    test rax, rax
    js .Lhome_error
    mov r14, rax
    mov rdi, rbx
    lea rsi, [rip+.Ltmp]
    mov edx, 0700
    call .Lmkdir_open
    test rax, rax
    js .Lhome_error
    mov r15, rax
    mov rdi, rbx
    mov eax, 3
    syscall
    /* A first-use build can start many proxies at once. Serialize imports
     * before decoding a release so those processes share the finished copy. */
.Llock:
    mov rdi, r14
    mov esi, 2                      /* LOCK_EX, released when the fd closes */
    mov eax, 73
    syscall
    cmp eax, -4
    je .Llock
    test rax, rax
    js .Lhome_error
    mov rdi, rbp
    call elan_toolchain_exists
    test eax, eax
    jz .Lstage_name
    mov r12d, 1
    jmp .Lclose_dirs
.Lstage_name:
    lea rdi, [rip+.Lrandom]
    mov esi, 8
    xor edx, edx
    mov eax, 318                    /* getrandom */
    syscall
    cmp eax, -4
    je .Lstage_name
    test rax, rax
    js .Lhome_error
    cmp eax, 8
    jne .Lstage_name
    mov rax, [rip+.Lrandom]
    lea rdi, [rip+.Ldigits]
    lea rsi, [rip+.Lhex]
    mov ecx, 16
.Lhex_digit:
    mov edx, eax
    and edx, 15
    mov dl, [rsi+rdx]
    mov [rdi], dl
    inc rdi
    shr rax, 4
    dec ecx
    jnz .Lhex_digit
    mov rdi, r15
    lea rsi, [rip+.Lstage]
    mov edx, 0700
    mov eax, 258                    /* mkdirat; only our new name is owned */
    syscall
    cmp eax, -17
    je .Lstage_name
    test rax, rax
    js .Lhome_error
    mov edx, 0xb0000                /* DIRECTORY | NOFOLLOW | CLOEXEC */
    mov eax, 257
    syscall
    test rax, rax
    js .Lstage_open_error
    mov rbx, rax
    mov rdi, [rip+elan_dist_archive_dir]
    mov rsi, r13
    mov rdx, rbx
    call elan_extract_release_archive
    test rax, rax
    js .Larchive_error
    mov rdi, rbx
    lea rsi, [rip+.Llean]
    lea rdx, [rip+.Lstat]
    xor r10d, r10d
    mov eax, 262                    /* archive symlinks cannot escape staging */
    syscall
    test rax, rax
    js .Lbad_lean
    mov eax, [rdx+24]
    mov ecx, eax
    and ecx, 0xf000
    cmp ecx, 0x8000
    jne .Lbad_lean
    test eax, 0111
    jz .Lbad_lean
    mov rdi, rbx
    mov esi, [rip+.Lold_mask]
    and esi, 077
    not esi
    and esi, 0755
    mov eax, 91                     /* fchmod on the validated root */
    syscall
    test rax, rax
    js .Larchive_error
    mov rdi, r15
    lea rsi, [rip+.Lstage]
    mov rdx, r14
    mov r10, r13
    mov r8d, 1                      /* RENAME_NOREPLACE */
    mov eax, 316
    syscall
    test rax, rax
    js .Lpublish_error
    xor r12d, r12d
.Lclose_fds:
    mov rdi, rbx
    mov eax, 3
    syscall
.Lclose_dirs:
    mov edi, [rip+.Lold_mask]
    mov eax, 95
    syscall
    mov rdi, r15
    mov eax, 3
    syscall
    mov rdi, r14
    mov eax, 3
    syscall
    mov eax, r12d
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret
.Lmkdir_open:
    mov eax, 258
    syscall
    test rax, rax
    jns .Lopen_dir
    cmp eax, -17
    jne .Ldir_return
.Lopen_dir:
    mov edx, 0x90000
    mov eax, 257
    syscall
.Ldir_return:
    ret
.Lno_source:
    lea rdi, [rip+.Lerror_name]
    lea rdx, [rip+.Lsource_text]
    jmp elan_manage_error
.Lstage_open_error:
    mov r12, rax
    mov rdi, r15
    lea rsi, [rip+.Lstage]
    mov edx, 0x200
    mov eax, 263
    syscall
    mov rax, r12
.Lhome_error:
    mov edx, eax
    lea rdi, [rip+.Lstage_error]
    mov rsi, rbp
    jmp elan_manage_io_error
.Lremove_stage:
    mov rdi, r15
    lea rsi, [rip+.Lstage]
    call elan_uninstall_directory
    test rax, rax
    js .Lhome_error
    ret
.Larchive_error:
    mov r12, rax
    call .Lremove_stage
    mov edx, r12d
    lea rdi, [rip+.Larchive_error_text]
    lea rsi, [rip+elan_archive_path]
    jmp elan_manage_io_error
.Lpublish_error:
    mov r12, rax
    call .Lremove_stage
    cmp r12d, -17
    jne .Lpublish_fail
    mov rdi, rbp
    call elan_toolchain_exists
    test eax, eax
    jz .Lpublish_fail
    mov r12d, 1
    jmp .Lclose_fds
.Lpublish_fail:
    mov edx, r12d
    lea rdi, [rip+.Lpublish_text]
    mov rsi, rbp
    jmp elan_manage_io_error
.Lbad_lean:
    call .Lremove_stage
    lea rsi, [rip+.Lbad_lean_text]
.Lfail:
    mov edi, 2
    call elan_manage_write
    jmp elan_manage_fail
.section .rodata
.Lchains: .asciz "toolchains"
.Ltmp: .asciz "tmp"
.ifdef WIN64
.Llean: .asciz "bin/lean.exe"
.else
.Llean: .asciz "bin/lean"
.endif
.Lhex: .ascii "0123456789abcdef"
.Lnewline: .asciz "\n"
.Lbanner: .asciz " installed - "
.Linfo_name: .asciz "info: toolchain '"
.Lalready_text: .asciz "' is already installed\n"
.Lerror_name: .asciz "error: toolchain '"
.Lsource_text: .asciz "' is not installed; set ELAN_DIST_ARCHIVE_DIR to the directory containing the local release archive\n"
.Llength_text: .asciz "error: installation path exceeds 4095 bytes\n"
.Lstage_error: .asciz "error: could not stage installation for '"
.Lpublish_text: .asciz "error: could not publish installation at '"
.Larchive_error_text: .asciz "error: could not install from release archive '"
.Lbad_lean_text: .asciz "error: release archive is missing an executable regular file at bin/lean\n"
.section .data
.Lstage: .ascii "install-"
.Ldigits: .skip 16
.byte 0
.section .bss
.balign 8
.Lrandom: .skip 8
.Lold_mask: .skip 4
.balign 8
.Lstat: .skip 144
.Ldestination: .skip 4096
.section .note.GNU-stack,"",@progbits
