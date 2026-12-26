# SPDX-License-Identifier: Apache-2.0
# Linux x86-64 syscall frontend. Read only a regular file and defer creating
# the exclusive output file until the whole object has been decoded.
.intel_syntax noprefix
.section .rodata
help:
    .ascii "Usage: lean-object INPUT.o NEW.s   (use - for standard output)\n"
    .ascii "Trusted Lean x86-64 ELF only. Reassemble and compare before use.\n"
.equ HELP_N,.-help
option: .asciz "--help"
bad:
    .ascii "Cannot recover this object. Expected a supported Lean x86-64 ELF module.\n"
.equ BAD_N,.-bad
full:
    .ascii "Recovery exceeded the size limit or memory is unavailable.\n"
.equ FULL_N,.-full
failed:
    .ascii "Cannot write the output. Use a new, writable file name.\n"
.equ FAILED_N,.-failed

.text
.globl _start
_start:
    cld
    cmp qword ptr [rsp],3
    je .Largs
    cmp qword ptr [rsp],2
    jne .Lusage
    mov rdi,[rsp+16]
    lea rsi,[rip+option]
    mov ecx,7
    repe cmpsb
    lea rsi,[rip+help]
    mov edx,HELP_N
    mov edi,1
    je .Lwrite
.Lusage:
    lea rsi,[rip+help]
    mov edx,HELP_N
    jmp .Lerror
.Largs:
    mov r15,[rsp+24]
    mov rdi,[rsp+16]
    mov esi,0x80800                  # O_RDONLY | O_NONBLOCK | O_CLOEXEC
    xor edx,edx
    mov eax,2
    syscall
    test rax,rax
    js .Linput
    mov ebx,eax
    sub rsp,160
    mov edi,ebx
    mov rsi,rsp
    mov eax,5                       # fstat
    syscall
    test rax,rax
    js .Linput
    mov eax,[rsp+24]
    and eax,0xf000
    cmp eax,0x8000
    jne .Linput
    mov r12,[rsp+48]
    add rsp,160
    cmp r12,64
    jb .Linput
    cmp r12,134217728
    ja .Lspace
    mov r13,r12
    shl r13,5
    add r13,65536
    mov eax,536870912
    cmp r13,rax
    cmova r13,rax
    lea rsi,[r13+r12*2]            # input, marks, output
    xor edi,edi
    mov edx,3                       # PROT_READ | PROT_WRITE
    mov r10d,0x22                   # MAP_PRIVATE | MAP_ANONYMOUS
    mov r8,-1
    xor r9d,r9d
    mov eax,9
    syscall
    cmp rax,-4095
    jae .Lspace
    mov r14,rax
    mov rsi,rax
    mov rdx,r12
    mov edi,ebx
.Lread:
    xor eax,eax
    syscall
    cmp rax,-4
    je .Lread
    test rax,rax
    jle .Linput
    add rsi,rax
    sub rdx,rax
    jnz .Lread
    mov eax,3
    syscall
    mov rdi,r14
    mov rsi,r12
    lea r8,[r14+r12]
    lea rdx,[r8+r12]
    mov rcx,r13
    call lean_elf_recover_x64
    cmp rax,-2
    je .Lspace
    test rax,rax
    jle .Linput
    mov rbp,rax
    mov ebx,1
    cmp byte ptr [r15],45
    jne 1f
    cmp byte ptr [r15+1],0
    je .Loutput
1:  mov rdi,r15
    mov esi,0x800c1                 # O_CLOEXEC | O_EXCL | O_CREAT | O_WRONLY
    mov edx,384                     # 0600, subject to umask
    mov eax,2
    syscall
    test rax,rax
    js .Lfile_error
    mov ebx,eax
.Loutput:
    mov edi,ebx
    lea rsi,[r14+r12*2]
    mov rdx,rbp
.Lwrite:
    mov eax,1
    syscall
    cmp rax,-4
    je .Lwrite
    test rax,rax
    jle .Lfile_error
    add rsi,rax
    sub rdx,rax
    jnz .Lwrite
    mov eax,3
    syscall
    test rax,rax
    js .Lfile_error
    xor edi,edi
    jmp .Lexit
.Linput:
    lea rsi,[rip+bad]
    mov edx,BAD_N
    jmp .Lerror
.Lspace:
    lea rsi,[rip+full]
    mov edx,FULL_N
    jmp .Lerror
.Lfile_error:
    lea rsi,[rip+failed]
    mov edx,FAILED_N
.Lerror:
    mov edi,2
    mov eax,1
    syscall
    mov edi,1
.Lexit:
    mov eax,60
    syscall

.include "linux/recover-elf.inc"
.section .note.GNU-stack,"",@progbits
