# SPDX-License-Identifier: Apache-2.0
# Owned, checksum-verified bytes of a pinned LTAR cache entry (Linux x86-64).
.intel_syntax noprefix
.equ STAT,      0                # struct stat, later reused for computed digest
.equ EXPECTED,  144              # decoded expected SHA-256 (32 bytes)
.equ BASENAME,  176              # writable 21-byte name and terminating NUL
.equ FRAME,     200
.text
.globl mathlib_cache_snapshot
.type mathlib_cache_snapshot,@function
# (dirfd, filename[21], hex_digest[64], &ptr, &len).
# Returns 0 on success, -1 on invalid input/I/O, -2 on checksum mismatch.
# Success transfers a nonempty anonymous mmap; release it with munmap(ptr,len).
mathlib_cache_snapshot:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp, FRAME
    mov r12, rcx
    mov r13, r8
    mov r14d, edi
    test r12, r12
    jz .Lcheck_second_out
    mov qword ptr [r12], 0
.Lcheck_second_out:
    test r13, r13
    jz .Lerror
    mov qword ptr [r13], 0
    test r12, r12
    jz .Lerror
    cmp r12, r13
    je .Lerror
    test edi, edi
    js .Lerror
    test rsi, rsi
    jz .Lerror
    test rdx, rdx
    jz .Lerror

    # Neither manifest field is NUL-terminated. Validate the basename before
    # openat so an invalid external caller cannot introduce a path component.
    xor ecx, ecx
.Lname:
    movzx eax, byte ptr [rsi+rcx]
    mov [rsp+BASENAME+rcx], al
    call .Lnibble
    jc .Lerror
    inc ecx
    cmp ecx, 16
    jb .Lname
    cmp dword ptr [rsi+16], 0x61746c2e       # ".lta"
    jne .Lerror
    cmp byte ptr [rsi+20], 'r'
    jne .Lerror
    mov dword ptr [rsp+BASENAME+16], 0x61746c2e
    mov word ptr [rsp+BASENAME+20], 'r'     # includes terminating NUL

    xor ecx, ecx
.Ldigest:
    movzx eax, byte ptr [rdx+rcx*2]
    call .Lnibble
    jc .Lerror
    shl al, 4
    mov r9b, al
    movzx eax, byte ptr [rdx+rcx*2+1]
    call .Lnibble
    jc .Lerror
    or al, r9b
    mov [rsp+EXPECTED+rcx], al
    inc ecx
    cmp ecx, 32
    jb .Ldigest

.Lopen:
    mov eax, 257                        # openat
    mov edi, r14d
    lea rsi, [rsp+BASENAME]
    mov edx, 0x80900                    # O_RDONLY|O_NONBLOCK|O_CLOEXEC|O_NOCTTY
    xor r10d, r10d
    syscall
    cmp rax, -4                         # EINTR
    je .Lopen
    test rax, rax
    js .Lerror
    mov r14d, eax
.Lstat:
    mov eax, 5                          # fstat
    mov edi, r14d
    lea rsi, [rsp+STAT]
    syscall
    cmp rax, -4
    je .Lstat
    test rax, rax
    js .Lclose_error
    mov eax, [rsp+STAT+24]              # st_mode
    and eax, 0xf000
    cmp eax, 0x8000                     # S_IFREG
    jne .Lclose_error
    mov r15, [rsp+STAT+48]              # st_size
    test r15, r15
    jle .Lclose_error                   # an empty file cannot contain an LTAR
    xor edi, edi
    mov rsi, r15
    mov edx, 3                          # PROT_READ|PROT_WRITE
    mov r10d, 0x22                      # MAP_PRIVATE|MAP_ANONYMOUS
    mov r8, -1
    xor r9d, r9d
    mov eax, 9
    syscall
    cmp rax, -4095
    jae .Lclose_error
    mov rbx, rax
    xor ebp, ebp
.Lread:
    xor eax, eax                        # read
    mov edi, r14d
    lea rsi, [rbx+rbp]
    mov rdx, r15
    sub rdx, rbp
    syscall
    cmp rax, -4
    je .Lread
    test rax, rax
    jle .Lread_error                    # EOF before the stat size or I/O error
    add rbp, rax
    cmp rbp, r15
    jb .Lread
.Leof:
    xor eax, eax
    mov edi, r14d
    lea rsi, [rsp+STAT]
    mov edx, 1
    syscall
    cmp rax, -4
    je .Leof
    test rax, rax
    jne .Lread_error                    # file grew, or read failed
    call .Lclose
    test rax, rax
    js .Lio_unmap

    # Hash and then return the very same anonymous mapping. Truncation or
    # replacement of the cache file cannot alter it or cause a later SIGBUS.
    mov rdi, rbx
    mov rsi, r15
    lea rdx, [rsp+STAT]
    call mathlib_sha256
    lea rdi, [rsp+STAT]
    lea rsi, [rsp+EXPECTED]
    mov ecx, 32
    repe cmpsb
    jne .Lmismatch
    mov [r12], rbx
    mov [r13], r15
    xor eax, eax
    jmp .Lreturn

.Lread_error:
    call .Lclose
.Lio_unmap:
    mov rbp, -1
    jmp .Lunmap
.Lmismatch:
    mov rbp, -2
.Lunmap:
    mov rdi, rbx
    mov rsi, r15
    mov eax, 11                         # munmap
    syscall
    mov rax, rbp
    jmp .Lreturn
.Lclose_error:
    call .Lclose
.Lerror:
    mov rax, -1
.Lreturn:
    add rsp, FRAME
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret
.Lclose:
    mov edi, r14d
    mov eax, 3                          # never retry close(2) on Linux
    syscall
    ret

# One ASCII hex character in AL -> value in AL, CF on invalid input.
.Lnibble:
    cmp al, '0'
    jb .Linvalid
    cmp al, '9'
    jbe .Ldigit
    or al, 0x20
    sub al, 'a'
    cmp al, 5
    ja .Linvalid
    add al, 10
    ret
.Ldigit:
    sub al, '0'
    ret
.Linvalid:
    stc
    ret
.size mathlib_cache_snapshot,.-mathlib_cache_snapshot
.section .note.GNU-stack,"",@progbits
