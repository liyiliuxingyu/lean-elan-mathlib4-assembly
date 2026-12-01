# SPDX-License-Identifier: Apache-2.0
# Set the capacity of the catalog test's stdout FIFO before the CLI starts.
.intel_syntax noprefix
.text
.globl _start
.type _start,@function
_start:
    mov eax, 72                       # fcntl
    mov edi, 1
    mov esi, 1031                     # F_SETPIPE_SZ
    mov edx, 4096                     # one Linux x86-64 page
    syscall
    cmp eax, 4096
    setne dil
    movzx edi, dil
    mov eax, 60
    syscall
.size _start,.-_start
.section .note.GNU-stack,"",@progbits
