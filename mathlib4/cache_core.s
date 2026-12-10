# SPDX-License-Identifier: Apache-2.0
.intel_syntax noprefix
.equ SYS_read,   0
.equ SYS_close,  3
.equ SYS_fstat,  5
.equ SYS_openat, 257
.equ EINTR, -4
.equ HEADER_BYTES, 96

.text
.globl mathlib_cache_check_core
.hidden mathlib_cache_check_core
.type mathlib_cache_check_core, @function
# rdi = open toolchain library directory fd, rsi = validated relative import
# path (NUL-terminated). Return 0 for a pinned regular file, 1 otherwise.
mathlib_cache_check_core:
    push rbx
    sub rsp, 144                     # Linux x86-64 stat; reuse for the header
    mov edx, 0x80800                 # O_RDONLY | O_NONBLOCK | O_CLOEXEC
    xor r10d, r10d
.Lopen:
    mov eax, SYS_openat
    syscall
    cmp rax, EINTR
    je .Lopen
    test rax, rax
    js .Lfailed
    mov ebx, eax
    mov edi, ebx
    mov rsi, rsp
.Lstat:
    mov eax, SYS_fstat
    syscall
    cmp rax, EINTR
    je .Lstat
    test rax, rax
    js .Linvalid
    mov eax, [rsp + 24]              # stat.st_mode
    and eax, 0xf000
    cmp eax, 0x8000                  # S_IFREG
    jne .Linvalid
    cmp qword ptr [rsp + 48], HEADER_BYTES  # stat.st_size
    jl .Linvalid
    mov edx, HEADER_BYTES
.Lread:
    mov eax, SYS_read
    syscall
    cmp rax, EINTR
    je .Lread
    test rax, rax
    jle .Linvalid
    add rsi, rax
    sub rdx, rax
    jnz .Lread

    mov rdi, rsp
    mov esi, HEADER_BYTES
    call mathlib_olean_valid_header
    test eax, eax
    jz .Linvalid
    # The distributed compiler's core modules use "4.19.0-pre"; release
    # fixtures can carry "4.19.0" with the same pinned commit and layout.
    cmp dword ptr [rsp + 7], 0x39312e34   # "4.19"
    jne .Linvalid
    cmp word ptr [rsp + 11], 0x302e       # ".0"
    jne .Linvalid
    cmp byte ptr [rsp + 13], 0
    je .Lvalid
    cmp dword ptr [rsp + 13], 0x6572702d  # "-pre"
    jne .Linvalid
    cmp byte ptr [rsp + 17], 0
    jne .Linvalid
.Lvalid:
    xor r8d, r8d
    jmp .Lclose
.Linvalid:
    mov r8d, 1
.Lclose:
    mov edi, ebx
    mov eax, SYS_close
    syscall                          # Linux releases the descriptor on EINTR
    test rax, rax
    js .Lfailed
    mov eax, r8d
    jmp .Lreturn
.Lfailed:
    mov eax, 1
.Lreturn:
    add rsp, 144
    pop rbx
    ret
.size mathlib_cache_check_core, . - mathlib_cache_check_core
.section .note.GNU-stack,"",@progbits
