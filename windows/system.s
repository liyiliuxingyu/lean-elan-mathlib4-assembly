# SPDX-License-Identifier: Apache-2.0
# PE32+ process entry and syscall bridge for the project's single-threaded
# commands. Only the host boundary uses the Microsoft x64 calling convention.
.intel_syntax noprefix
.equ PATH_CHARS, 32768
.equ MAX_FD, 2048
.equ FD_BYTES, 32
.equ POOL_BYTES, 1048576
.equ MAX_STRINGS, 65536
.bss
.balign 16
.Lstrings: .skip POOL_BYTES+16
.Lvector: .skip (MAX_STRINGS+4)*8
.Largc: .skip 8
.Lenv: .skip 8
.Lhandles: .skip MAX_FD*FD_BYTES    # HANDLE, search HANDLE, flags, reserved
.Lpath: .skip PATH_CHARS*2
.Lother: .skip PATH_CHARS*2
.Linfo: .skip 640
.Lnbytes: .skip 8
.Lmode: .skip 8
.Loverlap: .skip 32
.Lconsole: .skip 16384*2
.Lhas_home: .skip 1

.section .rdata,"dr"
.Lhome_name: .asciz "ELAN_HOME="
.Llocal: .asciz "home"
.text
# RCX = UTF-16 string, RDX = output, R8D = bytes available. EAX includes NUL.
.Lutf8:
    sub rsp, 72
    mov [rsp+32], rdx
    mov [rsp+40], r8d
    mov qword ptr [rsp+48], 0
    mov qword ptr [rsp+56], 0
    mov r8, rcx
    mov r9d, -1
    mov ecx, 65001
    mov edx, 0x80                   # WC_ERR_INVALID_CHARS
    call WideCharToMultiByte
    add rsp, 72
    ret

# RCX = UTF-8 string, RDX = UTF-16 output, R8D = units available.
.Lwide:
    sub rsp, 56
    mov [rsp+32], rdx
    mov [rsp+40], r8d
    mov r8, rcx
    mov r9d, -1
    mov ecx, 65001
    mov edx, 8                      # MB_ERR_INVALID_CHARS
    call MultiByteToWideChar
    add rsp, 56
    ret

# Convert a startup string into the bounded arena. Return its address in RAX.
.Lappend:
    sub rsp, 40
    lea rax, [rip+.Lvector+MAX_STRINGS*8]
    cmp rdi, rax
    jae .Lstartup_error
    lea r8, [rip+.Lstrings+POOL_BYTES]
    sub r8, rsi
    jbe .Lstartup_error
    mov rdx, rsi
    call .Lutf8
    test eax, eax
    jz .Lstartup_error
    mov [rdi], rsi
    add rdi, 8
    add rsi, rax
    mov rax, [rdi-8]
    add rsp, 40
    ret

.Lslash:
    cmp byte ptr [rax], 92
    jne 1f
    mov byte ptr [rax], '/'
1:  cmp byte ptr [rax], 0
    je 2f
    inc rax
    jmp .Lslash
2:  ret

.globl win_start
win_start:
    and rsp, -16
    sub rsp, 64
    cld
    # Do not show modal system dialogs on invalid inputs or failed launches.
    mov ecx, 0x8001
    call SetErrorMode
    lea rbx, [rip+.Lhandles]
    mov ecx, -10
    call GetStdHandle
    mov [rbx], rax
    mov ecx, -11
    call GetStdHandle
    mov [rbx+FD_BYTES], rax
    mov ecx, -12
    call GetStdHandle
    mov [rbx+2*FD_BYTES], rax
    call GetCommandLineW
    mov rcx, rax
    lea rdx, [rip+.Largc]
    call CommandLineToArgvW
    test rax, rax
    jz .Lstartup_error
    mov r12, rax
    lea rdi, [rip+.Lvector]
    lea rsi, [rip+.Lstrings]
    mov rax, [rip+.Largc]
    stosq
    xor ebx, ebx
.Larg:
    mov rcx, [r12+rbx*8]
    call .Lappend
    test ebx, ebx
    jnz 1f
    call .Lslash
1:  inc ebx
    cmp ebx, [rip+.Largc]
    jb .Larg
    mov rcx, r12
    call LocalFree
    xor eax, eax
    stosq
    mov [rip+.Lenv], rdi
    call GetEnvironmentStringsW
    test rax, rax
    jz .Lstartup_error
    mov r12, rax
    mov rbx, rax
.Lenv_loop:
    cmp word ptr [rbx], 0
    je .Lenv_end
    mov rcx, rbx
    call .Lappend
    # Environment keys on Windows are case-insensitive (notably Path).
    mov rdx, rax
.Lkey:
    mov cl, [rdx]
    test cl, cl
    jz .Lkey_done
    cmp cl, '='
    je .Lkey_done
    sub cl, 'a'
    cmp cl, 25
    ja 1f
    and byte ptr [rdx], 0xdf
1:  inc rdx
    jmp .Lkey
.Lkey_done:
    # The portable Elan home is explicit, never the user's default .elan.
    cmp dword ptr [rax], 0x4e414c45  # ELAN
    jne 2f
    cmp dword ptr [rax+4], 0x4d4f485f
    jne 2f
    cmp word ptr [rax+8], 0x3d45
    jne 2f
    mov byte ptr [rip+.Lhas_home], 1
    call .Lslash
2:  add rbx, 2
    cmp word ptr [rbx-2], 0
    jne 2b
    jmp .Lenv_loop
.Lenv_end:
    mov rcx, r12
    call FreeEnvironmentStringsW
    cmp byte ptr [rip+.Lhas_home], 0
    jne .Lready
    xor ecx, ecx
    lea rdx, [rip+.Lpath]
    mov r8d, PATH_CHARS
    call GetModuleFileNameW
    test eax, eax
    jz .Lstartup_error
    cmp eax, PATH_CHARS
    jae .Lstartup_error
    lea rcx, [rip+.Lpath]
    lea rdx, [rcx+rax*2]
1:  cmp rdx, rcx
    jbe .Lstartup_error
    cmp word ptr [rdx-2], 92
    je 2f
    sub rdx, 2
    jmp 1b
2:  mov word ptr [rdx], 0
    lea rax, [rip+.Lstrings+POOL_BYTES-16]
    cmp rsi, rax
    jae .Lstartup_error
    mov rax, [rip+.Lhome_name]
    mov [rsi], rax
    mov word ptr [rsi+8], 0x3d45
    add rsi, 10
    call .Lappend
    sub qword ptr [rdi-8], 10
    call .Lslash
    lea rdx, [rip+.Lstrings+POOL_BYTES-5]
    cmp rax, rdx
    ja .Lstartup_error
    mov edx, [rip+.Llocal]
    mov [rax], edx
    mov byte ptr [rax+4], 0
.Lready:
    xor eax, eax
    stosq
    stosq
    stosq
    # A real downward-growing stack, with argc, argv[], NULL, envp[], NULL.
    # The loader commits enough space up front for the bounded vector.
    lea rsi, [rip+.Lvector]
    mov rcx, rdi
    sub rcx, rsi
    sub rsp, rcx
    and rsp, -16
    mov rdi, rsp
    shr rcx, 3
    rep movsq
    xor ebp, ebp
    jmp _start
.Lstartup_error:
    mov ecx, 2
    call ExitProcess
    ud2

# Preserve all input registers, flags and the volatile XMM registers. Calls
# in the original assembly may have any stack alignment. Reserve shadow space,
# arguments for up to 12 host parameters and scratch before dispatch.
.globl win_syscall
win_syscall:
    pushfq
    push rbp
    mov rbp, rsp
    push rbx
    push rdi
    push rsi
    push r12
    push r13
    push r14
    push r15
    push rcx
    push rdx
    push r8
    push r9
    push r10
    push r11
    and rsp, -16
    sub rsp, 288
    movdqa [rsp+192], xmm0
    movdqa [rsp+208], xmm1
    movdqa [rsp+224], xmm2
    movdqa [rsp+240], xmm3
    movdqa [rsp+256], xmm4
    movdqa [rsp+272], xmm5
    cld
    mov r12, rdx
    mov r13, r10
    mov r14, r8
    mov r15, r9
    # Arguments 1..6 now live in RDI, RSI, R12, R13, R14, R15.
    cmp eax, 1
    je .Lwrite
    test eax, eax
    je .Lread
    cmp eax, 2
    je .Lopen
    cmp eax, 3
    je .Lclose
    cmp eax, 4
    je .Lstat
    cmp eax, 5
    je .Lfstat
    cmp eax, 6
    je .Llstat
    cmp eax, 9
    je .Lmap
    cmp eax, 11
    je .Lunmap
    cmp eax, 14                     # no Linux signals or POSIX permission bits
    je .Lzero
    cmp eax, 20
    je .Lwritev
    cmp eax, 25
    je .Lremap
    cmp eax, 32
    je .Ldup
    cmp eax, 40
    je .Lsendfile
    cmp eax, 59
    je .Lexecve
    cmp eax, 60
    je .Lexit
    cmp eax, 72
    je .Ldup
    cmp eax, 73
    je .Llock
    cmp eax, 74
    je .Lsync
    cmp eax, 79
    je .Lgetcwd
    cmp eax, 83
    je .Lmkdir
    cmp eax, 87
    je .Lunlink
    cmp eax, 88
    je .Lsymlink
    cmp eax, 89
    je .Lreadlink
    cmp eax, 91
    je .Lzero
    cmp eax, 93
    je .Lzero
    cmp eax, 95
    je .Lzero
    cmp eax, 196                    # no POSIX extended attributes
    je .Lzero
    cmp eax, 217
    je .Lgetdents
    cmp eax, 231
    je .Lexit
    cmp eax, 257
    je .Lopenat
    cmp eax, 258
    je .Lmkdirat
    cmp eax, 262
    je .Lfstatat
    cmp eax, 263
    je .Lunlinkat
    cmp eax, 264
    je .Lrenameat
    cmp eax, 265
    je .Llinkat
    cmp eax, 266
    je .Lsymlinkat
    cmp eax, 316
    je .Lrenameat2
    cmp eax, 318
    je .Lrandom
    cmp eax, 0x500
    je .Lopen_self
    cmp eax, 0x501
    je .Lfd_path
    cmp eax, 0x502
    je .Lversion
    cmp eax, 0x503
    je .Lfullpath
    cmp eax, 0x504
    je .Lreplace_file
    cmp eax, 0x505
    je .Lstdout_console
    jmp .Lunsupported

.Lexit:
    mov ecx, edi
    call ExitProcess
    ud2
.Lstdout_console:
    mov rcx, [rip+.Lhandles+FD_BYTES]
    lea rdx, [rip+.Lmode]
    call GetConsoleMode
    jmp .Lreturn
.Lunsupported:
    mov rax, -38
    jmp .Lreturn
.Lbadfd:
    mov rax, -9
    jmp .Lreturn
.Linvalid:
    mov rax, -22
    jmp .Lreturn
.Lnomem:
    mov rax, -12
    jmp .Lreturn
.Lio:
    mov rax, -5
    jmp .Lreturn
.Ldenied:
    mov rax, -13
    jmp .Lreturn
.Ltoolong:
    mov rax, -36
    jmp .Lreturn
.Lmissing:
    mov rax, -2
    jmp .Lreturn
.Lexists:
    mov rax, -17
    jmp .Lreturn
.Lerror:
    call GetLastError
    cmp eax, 2
    je .Lmissing
    cmp eax, 3
    je .Lmissing
    cmp eax, 5
    je .Ldenied
    cmp eax, 80
    je .Lexists
    cmp eax, 183
    je .Lexists
    cmp eax, 206
    je .Ltoolong
    cmp eax, 267
    je .Lnotdir
    cmp eax, 112
    je .Lnospace
    jmp .Lio
.Lnotdir:
    mov rax, -20
    jmp .Lreturn
.Lnospace:
    mov rax, -28
    jmp .Lreturn
.Lbool:
    test eax, eax
    jz .Lerror
.Lzero:
    xor eax, eax
.Lreturn:
    movdqa xmm0, [rsp+192]
    movdqa xmm1, [rsp+208]
    movdqa xmm2, [rsp+224]
    movdqa xmm3, [rsp+240]
    movdqa xmm4, [rsp+256]
    movdqa xmm5, [rsp+272]
    lea rsp, [rbp-104]
    pop r11
    pop r10
    pop r9
    pop r8
    pop rdx
    pop rcx
    pop r15
    pop r14
    pop r13
    pop r12
    pop rsi
    pop rdi
    pop rbx
    pop rbp
    popfq
    ret

.include "memory.inc"
.include "files.inc"
.include "directory.inc"
.include "process.inc"
