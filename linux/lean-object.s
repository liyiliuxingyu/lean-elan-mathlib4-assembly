# SPDX-License-Identifier: Apache-2.0
# Linux x86-64 syscall frontend. Read only a regular file and defer creating
# the exclusive output file until the whole object has been decoded.
.intel_syntax noprefix
.equ RC_LISTING,1
.section .rodata
help:
    .ascii "Usage: lean-object INPUT.o NEW.s   (use - for standard output)\n"
    .ascii "       lean-object --image INPUT.o NEW.s   (fixed COFF or ELF image)\n"
    .ascii "       lean-object --listing INPUT.o NEW.txt   (ELF instruction bytes and RELA)\n"
    .ascii "Trusted x64 objects only. Reassemble and compare before use.\n"
# LLVM may still see a label difference as a relocatable expression.
# Use OFFSET for these lengths so both assemblers load immediates.
.equ HELP_N,.-help
option: .asciz "--help"
image_option: .asciz "--image"
list_option:  .asciz "--listing"
.bss
.balign 4
object_listing: .skip 4
image_mode: .skip 1
.section .rodata
bad:
    .ascii "Cannot recover this object. Expected a supported Lean x86-64 ELF module.\n"
.equ BAD_N,.-bad
image_bad: .ascii "Cannot recover image. Expected a supported x64 COFF or ELF object.\n"
.equ IMAGE_BAD_N,.-image_bad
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
    cmp qword ptr [rsp],4
    jne 1f
    mov rdi,[rsp+16]
    lea rsi,[rip+image_option]
    mov ecx,8
    repe cmpsb
    jne .Llist_option
    mov byte ptr [rip+image_mode],1
    jmp .Lwith_option
.Llist_option:
    mov rdi,[rsp+16]
    lea rsi,[rip+list_option]
    mov ecx,10
    repe cmpsb
    jne .Lusage
    mov dword ptr [rip+object_listing],1
.Lwith_option:
    mov r15,[rsp+32]
    mov rdi,[rsp+24]
    jmp .Lopen
1:  cmp qword ptr [rsp],3
    je .Largs
    cmp qword ptr [rsp],2
    jne .Lusage
    mov rdi,[rsp+16]
    lea rsi,[rip+option]
    mov ecx,7
    repe cmpsb
    lea rsi,[rip+help]
    mov edx,OFFSET HELP_N
    mov edi,1
    je .Lwrite
.Lusage:
    lea rsi,[rip+help]
    mov edx,OFFSET HELP_N
    jmp .Lerror
.Largs:
    mov r15,[rsp+24]
    mov rdi,[rsp+16]
.Lopen:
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
    cmp byte ptr [rip+image_mode],0
    je 1f
    cmp r12,20
    jb .Linput
    cmp r12,16777216
    ja .Lspace
    jmp 2f
1:  cmp r12,64
    jb .Linput
2:
    cmp r12,134217728
    ja .Lspace
    # A file of one-byte instructions needs room for a complete row per byte.
    mov r13,r12
    cmp dword ptr [rip+object_listing],0
    je 1f
    shl r13,2
1:  shl r13,5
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
    cmp byte ptr [rip+image_mode],0
    je 1f
    call lean_asm_image_dump
    jmp 2f
1:  call lean_elf_recover_x64
2:  cmp rax,-2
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
    cmp byte ptr [rip+image_mode],0
    lea rsi,[rip+image_bad]
    mov edx,OFFSET IMAGE_BAD_N
    jne .Lerror
    lea rsi,[rip+bad]
    mov edx,OFFSET BAD_N
    jmp .Lerror
.Lspace:
    lea rsi,[rip+full]
    mov edx,OFFSET FULL_N
    jmp .Lerror
.Lfile_error:
    lea rsi,[rip+failed]
    mov edx,OFFSET FAILED_N
.Lerror:
    mov edi,2
    mov eax,1
    syscall
    mov edi,1
.Lexit:
    mov eax,60
    syscall

.include "linux/recover-elf.inc"
.include "linux/listing.inc"
.include "lean4/image-dump.inc"
.section .note.GNU-stack,"",@progbits
