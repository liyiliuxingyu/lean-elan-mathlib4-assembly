/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* common::lean_version, Elan v4.2.4. The child inherits the caller's
 * environment, runs separately from elan run, and is reaped before its stdout
 * is read. In particular, a compiler filling either pipe can time out. */
.intel_syntax noprefix
.equ NULL_FD, 0
.equ OUT_READ, 4
.equ OUT_WRITE, 8
.equ ERR_READ, 12
.equ ERR_WRITE, 16
.equ STATUS, 20
.equ TIME, 24
.equ LINE_MAP, 40
.equ LINE_CAP, 48
.equ META, 56
.equ FRAME, 200

.text
/* rdi = selected toolchain root, rsi = inherited envp.
 * Print one UTF-8 version line or the corresponding upstream status. */
.globl elan_show_version
.type elan_show_version,@function
elan_show_version:
    push rbp
    push rbx
    push r12
    push r13
    push r14
    push r15
    sub rsp, FRAME
    mov rbp, rsp
    mov r12, rdi
    mov r13, rsi
    mov qword ptr [rbp+NULL_FD], -1
    mov qword ptr [rbp+OUT_WRITE], -1
    mov dword ptr [rbp+ERR_WRITE], -1
    mov qword ptr [rbp+LINE_MAP], 0
    call elan_toolchain_exists
    test eax, eax
    jz .Lnot_installed
    mov rsi, r12
    lea rdi, [rip+.Lpath]
    lea rdx, [rip+.Lpath+4096]
    call elan_append_z
    jc .Lno_lean
    lea rsi, [rip+.Lbin_lean]
    call elan_join_component
    jc .Lno_lean
    lea rdi, [rip+.Lpath]
    lea rsi, [rbp+META]
    mov eax, 4
    syscall
    test rax, rax
    js .Lno_lean
    mov eax, [rsi+24]
    and eax, 0xf000
    cmp eax, 0x8000
    jne .Lno_lean
.ifdef WIN64
    # Run the child via CreateProcessW and read its first line from a
    # private pipe. The Windows helper owns the pipe and process handles.
    lea rdi, [rip+.Lpath]
    lea rsi, [rip+.Largv]
    mov rdx, r13
    mov eax, 0x502
    syscall
    test rax, rax
    js .Lread_error
    mov [rbp+OUT_READ], eax
    mov dword ptr [rbp+STATUS], 0
    jmp .Lterminated
.else
    lea rdi, [rip+.Ldev_null]
    mov esi, 0x80000               /* O_RDONLY | O_CLOEXEC */
    mov eax, 2
    syscall
    test rax, rax
    js .Lread_error
    mov [rbp+NULL_FD], eax
    lea rdi, [rbp+OUT_READ]
    mov eax, 293                   /* pipe2(O_CLOEXEC) */
    syscall
    test rax, rax
    js .Lread_error
    lea rdi, [rbp+ERR_READ]
    mov eax, 293
    syscall
    test rax, rax
    js .Lread_error

    /* Do not clobber a source with dup2 when the manager inherited closed
     * standard descriptors. Duplicate those rare sources above stderr. */
    xor ebx, ebx
.Lmove_standard:
    mov edi, [rbp+rbx*4]
    cmp edi, 2
    ja .Lnext_fd
    mov esi, 1030                  /* F_DUPFD_CLOEXEC */
    mov edx, 3
    mov eax, 72
    syscall
    test rax, rax
    js .Lread_error
    mov [rbp+rbx*4], eax
    mov eax, 3
    syscall
.Lnext_fd:
    inc ebx
    cmp ebx, 5
    jb .Lmove_standard
    mov eax, 57                    /* fork */
    syscall
    test rax, rax
    js .Lread_error
    jz .Lchild
    mov r14d, eax
    lea rdi, [rbp+NULL_FD]
    call .Lclose_slot
    lea rdi, [rbp+OUT_WRITE]
    call .Lclose_slot
    lea rdi, [rbp+ERR_WRITE]
    call .Lclose_slot

    /* Poll wait4 against a monotonic deadline. This also works on Linux
     * kernels which predate pidfd_open. An interrupted sleep is harmless. */
    call .Lnow
    jc .Lclock_error
    mov r15, 10000000000
    add r15, rax
.Lwait:
    mov edi, r14d
    lea rsi, [rbp+STATUS]
    mov edx, 1                     /* WNOHANG */
    xor r10d, r10d
    mov eax, 61
    syscall
    cmp eax, -4
    je .Lwait
    test rax, rax
    js .Lread_error
    jnz .Lterminated
    call .Lnow
    jc .Lclock_error
    cmp rax, r15
    jae .Ltimeout
    lea rdi, [rip+.Lpause]
    xor esi, esi
    mov eax, 35                    /* nanosleep */
    syscall
    jmp .Lwait
.Lclock_error:
    lea r12, [rip+.Lfailed]
    jmp .Lkill
.Ltimeout:
    lea r12, [rip+.Ltimed_out]
.Lkill:
    mov edi, r14d
    mov esi, 9
    mov eax, 62
    syscall
.Lreap:
    mov edi, r14d
    lea rsi, [rbp+STATUS]
    xor edx, edx
    xor r10d, r10d
    mov eax, 61
    syscall
    cmp eax, -4
    je .Lreap
    mov rsi, r12
    jmp .Lmessage

.Lchild:
    mov edi, [rbp+NULL_FD]
    xor esi, esi
    call .Ldup
    mov edi, [rbp+OUT_WRITE]
    mov esi, 1
    call .Ldup
    mov edi, [rbp+ERR_WRITE]
    mov esi, 2
    call .Ldup
    lea rdi, [rip+.Lpath]
    lea rsi, [rip+.Largv]
    mov rdx, r13
    mov eax, 59
    syscall
.Lchild_fail:
    mov edi, 127
    mov eax, 60
    syscall
.Ldup:
    mov eax, 33
    syscall
    cmp eax, -4
    je .Ldup
    test rax, rax
    js .Lchild_fail
    ret

.endif
.Lterminated:
    cmp dword ptr [rbp+STATUS], 0
    jne .Lread_error
    /* Accumulate only to the first LF. There is no artificial line-length
     * cap. mmap/mremap avoids both stack growth and runtime dependencies. */
    mov esi, 4096
    mov [rbp+LINE_CAP], rsi
    xor edi, edi
    mov edx, 3
    mov r10d, 0x22
    mov r8, -1
    xor r9d, r9d
    mov eax, 9
    syscall
    cmp rax, -4095
    jae .Lread_error
    mov [rbp+LINE_MAP], rax
    xor r12d, r12d                 /* bytes already scanned */
.Lread:
    mov rdx, [rbp+LINE_CAP]
    sub rdx, r12
    jnz .Lread_chunk
    mov rdi, [rbp+LINE_MAP]
    mov rsi, r12
    mov rdx, rsi
    add rdx, rdx
    jc .Lread_error
    mov r10d, 1                    /* MREMAP_MAYMOVE */
    mov eax, 25
    syscall
    cmp rax, -4095
    jae .Lread_error
    mov [rbp+LINE_MAP], rax
    mov [rbp+LINE_CAP], rdx
    sub rdx, r12
.Lread_chunk:
    mov edi, [rbp+OUT_READ]
    mov rsi, [rbp+LINE_MAP]
    add rsi, r12
    xor eax, eax
    syscall
    cmp eax, -4
    je .Lread
    test rax, rax
    js .Lread_error
    jz .Lfirst_line
    add r12, rax
    mov rcx, rax
    mov rdi, rsi
    mov al, 10
    repne scasb
    jne .Lread
    sub r12, rcx
    dec r12
.Lfirst_line:
    mov rbx, [rbp+LINE_MAP]
.Ltrim:
    test r12, r12
    jz .Lnewline
    cmp byte ptr [rbx+r12-1], 13
    jne .Lvalidate
    dec r12
    jmp .Ltrim
.Lvalidate:
    mov rdi, rbx
    mov rsi, r12
    call elan_manage_utf8
    test eax, eax
    jz .Lread_error
    /* BufRead::read_line accepts embedded NUL; use its length for stdout. */
    mov rsi, rbx
    mov rdx, r12
    mov edi, 1
.Lwrite_bytes:
    mov eax, 1
    syscall
    cmp eax, -4
    je .Lwrite_bytes
    test rax, rax
    jle elan_manage_fail
    add rsi, rax
    sub rdx, rax
    jnz .Lwrite_bytes
.Lnewline:
    lea rsi, [rip+.Leol]
    jmp .Lmessage
.Lnot_installed:
    lea rsi, [rip+.Linstall_later]
    jmp .Lmessage
.Lno_lean:
    lea rsi, [rip+.Lmissing]
    jmp .Lmessage
.Lread_error:
    lea rsi, [rip+.Lfailed]
.Lmessage:
    mov edi, 1
    call elan_manage_write
    mov rdi, [rbp+LINE_MAP]
    test rdi, rdi
    jz .Lcleanup
    mov rsi, [rbp+LINE_CAP]
    mov eax, 11                    /* munmap */
    syscall
.Lcleanup:
    xor ebx, ebx
.Lclose_fds:
    lea rdi, [rbp+rbx*4]
    call .Lclose_slot
    inc ebx
    cmp ebx, 5
    jb .Lclose_fds
    add rsp, FRAME
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    pop rbp
    ret
.size elan_show_version, .-elan_show_version

/* dword fd slot, marked unused after close */
.Lclose_slot:
    mov eax, [rdi]
    test eax, eax
    js .Lclosed
    mov dword ptr [rdi], -1
    mov edi, eax
    mov eax, 3
    syscall
.Lclosed:
    ret

/* RAX = monotonic nanoseconds, CF on error */
.Lnow:
    mov edi, 1
    lea rsi, [rbp+TIME]
    mov eax, 228
    syscall
    test rax, rax
    js .Lclock_failed
    imul rax, [rsi], 1000000000
    add rax, [rsi+8]
    clc
    ret
.Lclock_failed:
    stc
    ret

.section .rodata
.ifdef WIN64
.Lbin_lean: .asciz "bin/lean.exe"
.else
.Lbin_lean: .asciz "bin/lean"
.endif
.Ldev_null: .asciz "/dev/null"
.Loption: .asciz "--version"
.Linstall_later: .asciz "(toolchain will be installed on first use)\n"
.Lmissing: .asciz "(lean does not exist)\n"
.Lfailed: .asciz "(error reading lean version)\n"
.Ltimed_out: .asciz "(timeout reading lean version)\n"
.Leol: .asciz "\n"
.balign 8
.Largv: .quad .Lpath,.Loption,0
.Lpause: .quad 0, 2000000
.section .bss
.balign 8
.Lpath: .skip 4096
.section .note.GNU-stack,"",@progbits
