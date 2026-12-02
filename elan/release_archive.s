/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* Load a named local release, decode Zstandard with the project's assembly
 * codec and pass the complete tar bytes to the isolated extraction directory. */
.intel_syntax noprefix
.text
.globl elan_extract_release_archive
/* rdi=archive directory, rsi=encoded toolchain basename, rdx=staging fd.
 * Return zero or negative errno. elan_archive_path retains the path tried. */
elan_extract_release_archive:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp, 168                    /* stat, output pointer, output length */
    mov r15, rdx
    mov rbp, rsi
    mov rsi, rdi
    lea rdi, [rip+elan_archive_path]
    lea rdx, [rip+elan_archive_path+4096]
    call elan_append_z
    jc .Llong
    mov rsi, rbp
    call elan_join_component
    jc .Llong
    lea rsi, [rip+.Ltar]
    call elan_append_z
    jc .Llong
    mov rbp, rdi
    lea rsi, [rip+.Lzst]
    call elan_append_z
    jc .Llong
    call .Lopen
    cmp rax, -2
    jne .Lopened
    mov byte ptr [rbp], 0
    xor ebp, ebp                    /* uncompressed fallback */
    call .Lopen
.Lopened:
    test rax, rax
    js .Lreturn
    mov r12, rax
    mov rdi, rax
    mov rsi, rsp
    mov eax, 5
    syscall
    test rax, rax
    js .Lclose_error
    mov eax, [rsp+24]
    and eax, 0xf000
    cmp eax, 0x8000
    jne .Linvalid_fd
    mov r14, [rsp+48]
    test r14, r14
    jle .Linvalid_fd
    /* A private byte snapshot avoids SIGBUS on concurrent file truncation. */
    xor edi, edi
    mov rsi, r14
    mov edx, 3
    mov r10d, 0x22
    mov r8, -1
    xor r9d, r9d
    mov eax, 9
    syscall
    test rax, rax
    js .Lclose_error
    mov r13, rax
    mov rsi, rax
    mov rdx, r14
.Lread:
    mov rdi, r12
    xor eax, eax
    syscall
    cmp eax, -4
    je .Lread
    test rax, rax
    js .Lread_error
    jz .Lshort
    add rsi, rax
    sub rdx, rax
    jne .Lread
    call .Lclose
    test rbp, rbp
    jz .Ltar_input
    mov rdi, r13
    mov rsi, r14
    xor edx, edx
    xor ecx, ecx
    lea r8, [rsp+144]
    lea r9, [rsp+152]
    call mathlib_ltar_zstd_stream
    test eax, eax
    mov ebx, -22
    jnz .Lfree
    mov rdi, r13
    mov rsi, r14
    mov eax, 11
    syscall
    mov r13, [rsp+144]
    mov r14, [rsp+152]
.Ltar_input:
    mov rdi, r15
    mov rsi, r13
    mov rdx, r14
    call elan_extract_release_tar
    mov ebx, eax
.Lfree:
    mov rdi, r13
    mov rsi, r14
    test rsi, rsi
    jnz .Lunmap
    inc esi
.Lunmap:
    mov eax, 11
    syscall
    movsxd rax, ebx
    jmp .Lreturn
.Lshort:
    mov rax, -22
.Lread_error:
    mov ebx, eax
    call .Lclose
    jmp .Lfree
.Linvalid_fd:
    mov rax, -22
.Lclose_error:
    mov rbx, rax
    call .Lclose
    mov rax, rbx
    jmp .Lreturn
.Llong:
    mov byte ptr [rip+elan_archive_path+4095], 0
    mov rax, -36
.Lreturn:
    add rsp, 168
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret
.Lopen:
    lea rdi, [rip+elan_archive_path]
    mov esi, 0x80800                /* RDONLY | CLOEXEC | NONBLOCK */
    mov eax, 2
    syscall
    cmp eax, -4
    je .Lopen
    ret
.Lclose:
    mov rdi, r12
    mov eax, 3
    syscall
    ret
.section .rodata
.Ltar: .asciz ".tar"
.Lzst: .asciz ".zst"
.section .bss
.globl elan_archive_path
elan_archive_path: .skip 4096
.section .note.GNU-stack,"",@progbits
