/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* Elan 4.2.4 elan_mode::toolchain_remove and Toolchain::remove on Linux. */
.intel_syntax noprefix
.text
/* rdi=Elan home, rsi=NULL-terminated argv of positional names; exits. */
.globl elan_uninstall
elan_uninstall:
    mov r12, rdi
    mov r13, rsi
.Lnext:
    call elan_drop_installed_snapshot  /* earlier arguments may have changed installs */
    mov rdi, [r13]
    test rdi, rdi
    jz .Ldone
    add r13, 8
    call elan_strlen
    mov rsi, rax
    call elan_manage_utf8
    test eax, eax
    jz elan_command_bad_argument
    mov rdi, [r13-8]
    xor esi, esi
    mov rdx, r12
    call elan_select_cached_for_command
    test rax, rax
    jz elan_command_selection_error
    mov rdi, r12
    mov rsi, rax
    call elan_remove_resolved
    jmp .Lnext

/* Remove the exact descriptor supplied by lookup or by the installed list.
 * Re-resolving a plain installed name here could select a different release. */
.globl elan_remove_resolved
elan_remove_resolved:
    push rbx
    push rbp
    push r12
    push r14
    push r15
    mov r12, rdi
    mov r15, rsi
    cmp edx, 3
    je .Lpath_toolchain
    mov r8, r15
    mov ecx, edx
    lea rdi, [rip+.Lpath]
    lea rdx, [rip+.Lpath+4096]
    mov rsi, r12
    call elan_toolchain_root
    jc .Ltoo_long

    /* Split the generated filename from the Elan-managed parent. Named
       descriptors are emitted by elan_toolchain_root as one encoded component. */
.Lbasename:
    dec rdi
    cmp byte ptr [rdi], '/'
    jne .Lbasename
    lea rbp, [rdi+1]
    mov byte ptr [rdi], 0
    lea rdi, [rip+.Lpath]
    mov esi, 0x290000               /* O_PATH | O_DIRECTORY | O_CLOEXEC */
    mov eax, 2
    syscall
    mov byte ptr [rbp-1], '/'
    mov r14, rax
    test rax, rax
    js .Lparent_unavailable
    mov rdi, rax
    mov rsi, rbp
    lea rdx, [rip+.Lstat]
    mov r10d, 0x100                 /* AT_SYMLINK_NOFOLLOW */
    mov eax, 262                    /* newfstatat */
    syscall
    jmp .Lcheck_type
.Lparent_unavailable:
    /* An exhausted descriptor table still permits lstat and unlink on a
       linked toolchain. A directory that exists must report the open error. */
    lea rdi, [rip+.Lpath]
    lea rsi, [rip+.Lstat]
    mov eax, 6                     /* lstat */
    syscall
.Lcheck_type:
    test rax, rax
    js .Lmissing
    mov ebx, [rip+.Lstat+24]
    and ebx, 0xf000
    cmp ebx, 0xa000
    je .Linstalled
    cmp ebx, 0x4000
    jne .Lmissing                   /* top-level regular/special files survive */
.Linstalled:
    lea rsi, [rip+.Luninstalling]
    lea rdx, [rip+.Lend_quote]
    call .Lnotice
    mov rdi, r14
    mov rsi, rbp
    cmp ebx, 0x4000
    je .Ldirectory
    test r14, r14
    jns .Ldrop_link
    mov rdi, -100                  /* AT_FDCWD, already-absolute installation path */
    lea rsi, [rip+.Lpath]
.Ldrop_link:
    xor edx, edx                    /* dropping the symlink never opens its target */
    mov eax, 263                    /* unlinkat */
    syscall
    jmp .Lremoved
.Ldirectory:
    mov rax, r14
    test r14, r14
    js .Lremoved
    call elan_uninstall_directory
.Lremoved:
    mov rbx, rax
    call .Lclose_parent
    lea rdi, [rip+.Lpath]
    call elan_toolchain_exists
    test eax, eax
    jnz .Lcheck_error
    lea rsi, [rip+.Ltoolchain]
    lea rdx, [rip+.Luninstalled]
    call .Lnotice
.Lcheck_error:
    test rbx, rbx
    jns .Lreturn
    mov edx, ebx
    lea rdi, [rip+.Lremove_error]
    lea rsi, [rip+.Lpath]
    jmp elan_manage_io_error
.Lmissing:
    call .Lclose_parent
.Lmissing_notice:
    lea rsi, [rip+.Lmissing_text]
    lea rdx, [rip+.Lend_quote]
    call .Lnotice
.Lreturn:
    pop r15
    pop r14
    pop r12
    pop rbp
    pop rbx
    ret
.Lclose_parent:
    test r14, r14
    js .Lclosed
    mov rdi, r14
    mov eax, 3
    syscall
.Lclosed:
    ret
.Lnotice:
    push rdx
    mov edi, 2
    call elan_manage_write
    mov rsi, r15
    call elan_manage_write
    pop rsi
    jmp elan_manage_write
.Lpath_toolchain:
    lea rsi, [rip+.Lpath_error]
    jmp .Lfail
.Ltoo_long:
    lea rsi, [rip+.Llength_error]
.Lfail:
    mov edi, 2
    call elan_manage_write
    jmp elan_manage_fail
.Ldone:
    xor edi, edi
    mov eax, 60
    syscall
.section .rodata
.Lmissing_text: .asciz "info: no toolchain installed for '"
.Luninstalling: .asciz "info: uninstalling toolchain '"
.Ltoolchain: .asciz "info: toolchain '"
.Lend_quote: .asciz "'\n"
.Luninstalled: .asciz "' uninstalled\n"
.Lpath_error: .asciz "error: cannot remove a path toolchain, remove the directory manually instead\n"
.Llength_error: .asciz "error: toolchain path exceeds 4095 bytes\n"
.Lremove_error: .asciz "error: could not remove 'install' directory: '"
.section .bss
.balign 8
.Lstat: .skip 144
.Lpath: .skip 4096
.section .note.GNU-stack,"",@progbits
