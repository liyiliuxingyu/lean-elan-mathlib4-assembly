/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* Depth-first removal of a named, installed directory. Descend through
 * O_NOFOLLOW directory descriptors; never open an entry by its target path.
 * Keep each live directory's enumeration cursor in its own page so deeply
 * nested or very wide toolchains need no path concatenation or recursion. */
.intel_syntax noprefix
.equ parent_frame, 0
.equ parent_fd, 8
.equ entry_name, 16
.equ dir_fd, 24
.equ entry_cursor, 32
.equ entry_end, 40
.equ dirents, 48
.equ frame_size, 4096
.text
.globl elan_uninstall_directory
/* rdi=parent directory fd, rsi=basename. Returns 0 or negative errno. */
elan_uninstall_directory:
    push rbx
    push r12
    push r13
    push r14
    push r15
    xor r12d, r12d                  /* deepest open frame */
    mov r13, rdi
    mov r14, rsi
.Lopen:
    mov rdi, r13
    mov rsi, r14
    mov edx, 0xb0000                /* O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC */
    mov eax, 257                    /* openat */
    syscall
    cmp eax, -4
    je .Lopen
    test rax, rax
    js .Lnot_open
    mov r15, rax

    xor edi, edi
    mov esi, frame_size
    mov edx, 3                     /* PROT_READ | PROT_WRITE */
    mov r10d, 0x22                 /* MAP_PRIVATE | MAP_ANONYMOUS */
    mov r8, -1
    xor r9d, r9d
    mov eax, 9
    syscall
    test rax, rax
    js .Lno_frame
    mov [rax+parent_frame], r12
    mov [rax+parent_fd], r13
    mov [rax+entry_name], r14
    mov [rax+dir_fd], r15
    mov r12, rax
.Lread:
    mov rdi, [r12+dir_fd]
    lea rsi, [r12+dirents]
    mov edx, frame_size-dirents
    mov eax, 217                   /* getdents64 */
    syscall
    cmp eax, -4
    je .Lread
    cmp eax, -2
    je .Lrmdir                     /* concurrently unlinked directory */
    test rax, rax
    js .Lerror
    jz .Lrmdir
    add rax, rsi
    mov [r12+entry_end], rax
    mov [r12+entry_cursor], rsi
.Lentry:
    mov rdi, [r12+entry_cursor]
    cmp rdi, [r12+entry_end]
    jae .Lread
    movzx edx, word ptr [rdi+16]    /* linux_dirent64.d_reclen */
    lea rsi, [rdi+rdx]
    mov [r12+entry_cursor], rsi
    lea r14, [rdi+19]
    cmp byte ptr [r14], '.'
    jne .Ltype
    cmp byte ptr [r14+1], 0
    je .Lentry
    cmp word ptr [r14+1], '.'
    je .Lentry
.Ltype:
    mov r13, [r12+dir_fd]
    /* Start by opening as a directory. Never follow a symlink or block on
       a FIFO, even if it replaced the child since getdents64. */
    jmp .Lopen
.Lnot_open:
    test r12, r12
    jz .Lerror                     /* top-level directory changed type */
    cmp eax, -2
    je .Lentry
    cmp eax, -20                   /* ENOTDIR or ELOOP for leaves/links */
    je .Lunlink
    cmp eax, -40
    jne .Lerror
.Lunlink:
    mov rdi, r13
    mov rsi, r14
    xor edx, edx
    mov eax, 263
    syscall
    cmp eax, -2
    je .Lentry                     /* another remover reached this leaf */
    test rax, rax
    js .Lerror
    jmp .Lentry
.Lrmdir:
    mov rdi, [r12+parent_fd]
    mov rsi, [r12+entry_name]
    mov edx, 0x200                 /* AT_REMOVEDIR */
    mov eax, 263
    syscall
    cmp eax, -2
    jne .Lresult
    cmp qword ptr [r12+parent_frame], 0
    je .Lresult
    xor eax, eax
.Lresult:
    mov rbx, rax
    jmp .Lpop
.Lno_frame:
    mov rbx, rax
    mov rdi, r15
    mov eax, 3
    syscall
    jmp .Lunwind
.Lerror:
    mov rbx, rax
.Lunwind:
    test r12, r12
    jz .Lreturn
.Lpop:
    mov rdi, [r12+dir_fd]
    mov eax, 3
    syscall
    mov rdi, r12
    mov r12, [rdi+parent_frame]
    mov esi, frame_size
    mov eax, 11                    /* munmap */
    syscall
    test rbx, rbx
    js .Lunwind
    test r12, r12
    jnz .Lentry
.Lreturn:
    mov rax, rbx
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    ret
.section .note.GNU-stack,"",@progbits
