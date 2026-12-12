/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* Offline branch of Elan v4.2.4 toolchain::resolve_toolchain_desc_ext. */
.intel_syntax noprefix
.equ PATH_CAP,4096
.text
/* Show, GC and channel lookups within one command share the same
 * sorted installation snapshot. Mutation commands discard it between arguments. */
.globl elan_installed_snapshot
elan_installed_snapshot:
    cmp byte ptr [rip+.Llisted], 0
    jne .Lcached
    sub rsp, 8
    call elan_collect_toolchains
    add rsp, 8
    mov [rip+.Linventory], rax
    mov byte ptr [rip+.Llisted], 1
.Lcached:
    mov rax, [rip+.Linventory]
    ret

/* A mutation may change the winner of a later channel argument. Release the
 * old list after the previous argument's descriptor is no longer in use. */
.globl elan_drop_installed_snapshot
elan_drop_installed_snapshot:
    cmp byte ptr [rip+.Llisted], 0
    je .Ldropped
    mov byte ptr [rip+.Llisted], 0
    mov qword ptr [rip+.Linventory], 0
    jmp elan_release_toolchain_list
.Ldropped:
    ret

/* As the underlying selectors, with the manager's installed-release fallback. */
.globl elan_select_cached_for_command
elan_select_cached_for_command:
    mov ecx, 1                       /* suppress override notice, as in the manager */
.globl elan_select_cached_for_proxy
elan_select_cached_for_proxy:
    push rdx                         /* home */
    call elan_select_for_proxy
    pop rdi
    test rax, rax
    jnz .Lselected
    cmp ecx, 6                       /* selector has already checked links and paths */
    jne .Lselected
    push rdx
    push rsi
    sub rsp, 8
    mov rsi, rdi
    mov rdi, r8
    call elan_cached_channel_warn
    add rsp, 8
    pop rsi
    pop rdx
    test rax, rax
    jg .Lremote
    xor eax, eax                     /* retain the selector's offline error span */
    mov ecx, 6
.Lselected:
    ret
.Lremote:
    mov edx, 2
    ret

/* (raw floating descriptor, home) -> installed descriptor, zero or errno.
 * edx=1 only for a custom beta origin, for dump-state's precise error. */
.globl elan_cached_channel_warn
elan_cached_channel_warn:
    push rbx
    call elan_cached_channel
    test rax, rax
    jle .Lwarned
    mov rbx, rax
    mov edi, 2
    lea rsi, [rip+.Lwarning]
    call elan_manage_write
    mov rsi, rbx
    call elan_manage_write
    lea rsi, [rip+.Lend_warning]
    call elan_manage_write
    mov rax, rbx
.Lwarned:
    pop rbx
    ret

.globl elan_cached_channel
elan_cached_channel:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    mov r12, rdi
    mov r13, rsi
    mov rdi, r12
    call elan_strlen
    mov rsi, rax
    lea rdx, [rip+.Ldesc]
    mov rdi, r12
    call elan_parse_resolved
    cmp eax, 2
    jne .Lchannel
    mov r12, [rip+.Ldesc+24]            /* remote release name */
.Lchannel:
    movzx r14d, byte ptr [r12]
    cmp r14b, 'l'                       /* lean-toolchain */
    je .Lnetwork
    cmp r14b, 'b'                       /* beta with non-default origin is unsupported upstream */
    jne .Lscan_installed
    cmp dword ptr [rip+.Ldesc], 2
    jne .Lscan_installed
    mov rcx, [rip+.Ldesc+16]
    cmp ecx, 16
    je .Lofficial_origin
    cmp ecx, 24
    jne .Lno_channel
.Lofficial_origin:
    mov rsi, [rip+.Ldesc+8]
    lea rdi, [rip+.Lofficial]
    repe cmpsb
    jne .Lno_channel
.Lscan_installed:
    lea rdi, [rip+.Lpath]
    lea rdx, [rip+.Lpath+PATH_CAP]
    mov rsi, r13
    call elan_append_z
    jc .Lchannel_path_long
    lea rsi, [rip+.Ltoolchains]
    call elan_join_component
    jc .Lchannel_path_long
    lea rdi, [rip+.Lpath]
    call elan_installed_snapshot
    mov rbx, rax
    xor ebp, ebp                        /* winner's NUL-terminated descriptor */
.Linstalled:
    test rbx, rbx
    jz .Lwinner
    mov r13, [rbx+16]
    mov rdi, r13
    call elan_strlen
    mov rsi, rax
    mov rdi, r13
    lea rdx, [rip+.Ldesc]
    call elan_parse_resolved
    cmp eax, 2                          /* only remote descriptors participate */
    jne .Lnext_installed
    mov r12, [rip+.Ldesc+24]
    cmp r14b, 'n'
    je .Lnightly
.Ltrim_v:
    cmp byte ptr [r12], 'v'
    jne .Lversion
    inc r12
    jmp .Ltrim_v
.Lversion:
    mov rdi, r12
    lea rsi, [rip+.Lkey]
    call elan_gc_semver_key
    test eax, eax
    jz .Lnext_installed
    cmp r14b, 's'                       /* stable iff prerelease is empty */
    sete dl
    cmp dl, [rip+.Lkey+24]
    jne .Lnext_installed
    mov r8, rax
    lea r9, [rip+.Lkey]
    jmp .Lcompare
.Lnightly:
    cmp qword ptr [rip+.Ldesc+32], 8
    jb .Lnext_installed
    lea rdi, [rip+.Lnightly_prefix]
    mov rsi, r12
    mov ecx, 8
    repe cmpsb
    jne .Lnext_installed
    mov r9, r12
    mov r8, [rip+.Ldesc+32]
    inc r8                               /* include NUL for prefix ordering */
.Lcompare:
    test rbp, rbp
    jz .Lnew_best
    mov rsi, r9
    lea rdi, [rip+.Lbest_key]
    mov rcx, r8
    cmp rcx, [rip+.Lbest_len]
    cmova rcx, [rip+.Lbest_len]
    repe cmpsb
    jb .Lnext_installed
    ja .Lnew_best
    cmp r8, [rip+.Lbest_len]
    jb .Lnext_installed
.Lnew_best:
    mov rbp, r13                         /* last in stable sort wins ties */
    mov [rip+.Lbest_len], r8
    lea rdi, [rip+.Lbest_key]
    mov rsi, r9
    mov rcx, r8
    rep movsb
.Lnext_installed:
    mov rbx, [rbx]
    jmp .Linstalled
.Lwinner:
    mov rax, rbp
    jmp .Lresolved
.Lno_channel:
    xor eax, eax
    mov edx, 1
    jmp .Lreturn
.Lnetwork:
    mov rax, -95
    jmp .Lresolved
.Lchannel_path_long:
    mov rax, -36
.Lresolved:
    xor edx, edx
.Lreturn:
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret

.section .rodata
.Lwarning: .asciz "warning: failed to query latest release, using existing version '"
.Lend_warning: .asciz "'\n"
.Lofficial: .ascii "leanprover/lean4-nightly"
.Lnightly_prefix: .ascii "nightly-"
.Ltoolchains: .asciz "toolchains"
.section .bss
.balign 8
.Linventory: .skip 8
.Lbest_len: .skip 8
.Ldesc: .skip 40
.Lbest_key: .skip 800
.Lkey: .skip 800
.Llisted: .skip 1
.Lpath: .skip PATH_CAP
.section .note.GNU-stack,"",@progbits
