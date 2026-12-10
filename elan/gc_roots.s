/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* Used toolchains in the enumeration order of Elan v4.2.4 gc::analyze_toolchains. */
.intel_syntax noprefix
.equ PATH_CAP, 4096
.equ SETTINGS_CAP, 65536
.text
.globl elan_gc_roots
.type elan_gc_roots,@function
/* (ELAN_HOME, ELAN_TOOLCHAIN or NULL) -> 0 or negative errno.
 * The caller snapshots all results via elan_gc_add before reporting or deleting.
 * Unsupported channels or uninspectable files leave the snapshot incomplete. */
elan_gc_roots:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp, 8
    mov r12, rdi
    mov r13, rsi
    lea rdi, [rip+.Lpath]
    lea rdx, [rip+.Lpath+PATH_CAP]
    mov rsi, r12
    call elan_append_z
    jc .Ltoo_long
    lea rsi, [rip+.Lregistry_name]
    call elan_join_component
    jc .Ltoo_long
    lea rdi, [rip+.Lpath]
    call .Lread_registry
    test rax, rax
    js .Lreturn
    jz .Lsettings                     /* absent file; an empty file has one line */
    mov rbx, rax
    lea r15, [rax+rdx]                /* sentinel byte allocated after contents */
.Lrow:
    mov rbp, rbx
.Lnewline:
    cmp rbx, r15
    je .Lproject
    cmp byte ptr [rbx], 10
    je .Lproject
    inc rbx
    jmp .Lnewline
.Lproject:
    mov byte ptr [rbx], 0
    mov rsi, rbp
    lea rdi, [rip+.Lpath]
    lea rdx, [rip+.Lpath+PATH_CAP]
    call elan_append_z
    jc .Ltoo_long
    /* Path::parent strips trailing separators and current-directory components
     * from the registry root before resolving a relative toolchain name. Keep
     * the user's original spelling for the emitted label. */
    lea r8, [rip+.Lpath]
.Lparent:
    lea rax, [r8+1]
    cmp rdi, rax
    jbe .Llookup
    cmp byte ptr [rdi-1], '/'
    je .Ltrim
    cmp word ptr [rdi-2], 0x2e2f   /* /. */
    jne .Llookup
.Ltrim:
    dec rdi
    mov byte ptr [rdi], 0
    jmp .Lparent
.Llookup:
    mov rdi, r8
    mov rsi, r12
    call elan_select_project_root
    test rax, rax
    jnz .Ladd_project
    cmp ecx, 6
    je .Lproject_channel
    test ecx, ecx                    /* path exceeded supported size */
    jz .Ltoo_long
    cmp ecx, 4                       /* unreadable file or size above reader limit */
    je .Lio
    /* A stale root, invalid descriptor, explicit missing path, empty or
     * invalid UTF-8 project file is skipped by upstream filter_map. */
    jmp .Lnext
.Lproject_channel:
    mov rdi, r8
    mov rsi, r12
    call elan_cached_channel_warn
    test rax, rax
    jle .Lunsupported                /* cannot resolve a registered root safely */
.Ladd_project:
    mov rsi, rax
    mov rdi, rbp
    call elan_gc_add
    test rax, rax
    js .Lreturn
.Lnext:
    cmp rbx, r15
    je .Lsettings
    inc rbx
    jmp .Lrow

.Lsettings:
    mov rdi, r12
    call elan_load_default
    cmp rax, -1
    je .Lsettings_error
    mov r14, rax
    cmp byte ptr [rip+elan_selection_missing_settings], 0
    je .Lsettings_state
    /* The shared selector also reports a directory or FIFO as missing.
     * GC needs an inspectable configuration before classifying installs. */
    lea rdi, [rip+.Lpath]
    lea rdx, [rip+.Lpath+PATH_CAP]
    mov rsi, r12
    call elan_append_z
    jc .Ltoo_long
    lea rsi, [rip+.Lsettings_file]
    call elan_join_component
    jc .Ltoo_long
    lea rdi, [rip+.Lpath]
    lea rsi, [rip+.Lstat]
    mov eax, 6                        /* lstat also detects dangling links */
    syscall
    cmp eax, -2
    jne .Lio
.Lsettings_state:
    mov rdi, r12
    xor esi, esi                      /* create default settings if missing */
    call elan_command_state
    test r14, r14
    jz .Lenvironment
    mov rdi, r14
    mov rsi, r12
    call .Lresolve_offline
    test rax, rax
    js .Lreturn
    jz .Lenvironment
    mov rsi, rax
    lea rdi, [rip+.Ldefault_label]
    call elan_gc_add
    test rax, rax
    js .Lreturn
.Lenvironment:
    test r13, r13
    jz .Loverrides
    cmp byte ptr [r13], 0
    je .Loverrides
    mov rdi, r13
    call elan_strlen
    mov rdi, r13
    mov rsi, rax
    call elan_manage_utf8              /* env::var ignores a non-Unicode value */
    test eax, eax
    jz .Loverrides
    mov rdi, r13
    mov rsi, r12
    call .Lresolve_offline
    test rax, rax
    js .Lreturn
    jz .Loverrides
    mov rsi, rax
    lea rdi, [rip+.Lenv_label]
    call elan_gc_add
    test rax, rax
    js .Lreturn
.Loverrides:
    call elan_sort_overrides
    mov r14, [rip+elan_override_count]
    lea r15, [rip+elan_override_entries]
.Loverride:
    test r14, r14
    jz .Ldone
    mov rsi, [r15]
    lea rdi, [rip+.Llabel]
    lea rdx, [rip+.Llabel+SETTINGS_CAP+12]
    call elan_append_z
    jc .Ltoo_long
    lea rsi, [rip+.Loverride_suffix]
    call elan_append_z
    jc .Ltoo_long
    lea rdi, [rip+.Llabel]
    mov rsi, [r15+8]                  /* TOML stores resolved descriptors */
    call elan_gc_add
    test rax, rax
    js .Lreturn
    add r15, 16
    dec r14
    jmp .Loverride
.Ldone:
    xor eax, eax
.Lreturn:
    /* A single exit releases the registry snapshot on success and failure. */
    mov rsi, [rip+.Lmap_len]
    test rsi, rsi
    jz .Lret
    mov rbx, rax
    mov rdi, [rip+.Lmapping]
    mov eax, 11
    syscall
    mov qword ptr [rip+.Lmap_len], 0
    mov rax, rbx
.Lret:
    add rsp, 8
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret
.Lsettings_error:
    mov rdi, r12
    jmp elan_manage_settings_error
.Lunsupported:
    mov rax, -95
    jmp .Lreturn
.Ltoo_long:
    mov rax, -36
    jmp .Lreturn
.Lio:
    mov rax, -5
    jmp .Lreturn
.size elan_gc_roots,.-elan_gc_roots

/* GC resolves environment/default channels without a network warning. */
.Lresolve_offline:
    push rbx
    mov rbx, rsi
    mov rdx, rsi
    xor esi, esi
    call elan_select_for_command
    test rax, rax
    jnz .Lreturn_fixed
    cmp ecx, 6
    jne elan_command_selection_error
    mov rdi, r8                       /* raw floating descriptor from selector */
    mov rsi, rbx
    pop rbx
    jmp elan_cached_channel
.Lreturn_fixed:
    pop rbx
    ret

/* Read a regular, NUL-free UTF-8 registry into a writable snapshot, locking
 * against concurrent additions by elan_command_state. Return address + size
 * (rax,rdx), NULL if absent, or a negative errno. The outer frame owns mmap. */
.Lread_registry:
    push rbx
    push rbp
    push r14
    mov esi, 0x80800                 /* O_RDONLY | O_CLOEXEC | O_NONBLOCK */
.Lopen:
    mov eax, 2
    syscall
    cmp eax, -4
    je .Lopen
    cmp eax, -2
    je .Labsent
    test rax, rax
    js .Lregistry_return
    mov ebx, eax
.Llock:
    mov edi, ebx
    mov esi, 1                       /* LOCK_SH */
    mov eax, 73
    syscall
    cmp eax, -4
    je .Llock
    test rax, rax
    js .Lclose
    mov edi, ebx
    lea rsi, [rip+.Lstat]
    mov eax, 5
    syscall
    test rax, rax
    js .Lclose
    mov eax, [rsi+24]
    and eax, 0xf000
    cmp eax, 0x8000
    jne .Linvalid_file
    mov r14, [rsi+48]                 /* one extra byte for split-line sentinel */
    test r14, r14
    js .Linvalid_file
    xor edi, edi
    lea rsi, [r14+1]
    mov edx, 3
    mov r10d, 0x22
    mov r8, -1
    xor r9d, r9d
    mov eax, 9
    syscall
    cmp rax, -4095
    jae .Lclose
    mov [rip+.Lmapping], rax
    mov [rip+.Lmap_len], rsi
    xor ebp, ebp
.Lread:
    mov edi, ebx
    mov rsi, [rip+.Lmapping]
    add rsi, rbp
    mov rdx, [rip+.Lmap_len]
    sub rdx, rbp
    xor eax, eax
    syscall
    cmp eax, -4
    je .Lread
    test rax, rax
    js .Lclose
    jz .Lread_done
    add rbp, rax
    cmp rbp, r14
    jbe .Lread
    jmp .Lchanged
.Lread_done:
    cmp rbp, r14
    jne .Lchanged
    mov rdi, [rip+.Lmapping]
    mov rcx, rbp
    jrcxz .Lutf8
    xor eax, eax
    repne scasb
    je .Linvalid_file
.Lutf8:
    mov rdi, [rip+.Lmapping]
    mov rsi, rbp
    call elan_manage_utf8
    test eax, eax
    jz .Linvalid_file
    mov rax, [rip+.Lmapping]
    jmp .Lclose
.Lchanged:
    mov rax, -11
    jmp .Lclose
.Linvalid_file:
    mov rax, -22
.Lclose:
    mov rbp, rax
    mov edi, ebx
    mov eax, 3
    syscall
    mov rax, rbp
    mov rdx, r14
    jmp .Lregistry_return
.Labsent:
    xor eax, eax
.Lregistry_return:
    pop r14
    pop rbp
    pop rbx
    ret

.section .rodata
.Lsettings_file: .asciz "settings.toml"
.Lregistry_name: .asciz "known-projects"
.Ldefault_label: .asciz "default toolchain"
.Lenv_label: .asciz "ELAN_TOOLCHAIN"
.Loverride_suffix: .asciz " (override)"
.section .bss
.balign 8
.balign 8
.Lmapping: .skip 8
.Lmap_len: .skip 8
.Lstat: .skip 144
.Lpath: .skip PATH_CAP
.Llabel: .skip SETTINGS_CAP+12
.section .note.GNU-stack,"",@progbits
