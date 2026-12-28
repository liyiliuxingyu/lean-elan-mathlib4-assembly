# SPDX-License-Identifier: Apache-2.0
# Static ELF64 frontend for trusted .s text from lean-object. Linux system
# calls only. Never execute the input, or replace a previous output file.
.intel_syntax noprefix
.include "linux/elf-assemble.inc"
.include "lean4/image-build.inc"
.bss
check_mode: .skip 1
image_mode: .skip 1
line_buffer:.skip 16

.section .rodata
help:
    .ascii "Usage: lean-assemble INPUT.s NEW.o\n"
    .ascii "       lean-assemble --check INPUT.s ORIGINAL.o\n"
    .ascii "Only trusted canonical assembly from lean-object is supported.\n"
# LLVM may still see a label difference as a relocatable expression.
# Use OFFSET for these lengths so both assemblers load immediates.
.equ HELP_N,.-help
option: .asciz "--help"
compare:.asciz "--check"
bad:
    .ascii "Cannot read this input. Use a nonempty regular file up to 128 MiB.\n"
.equ BAD_N,.-bad
invalid:
    .ascii "Unsupported lean-object source or unresolved fixup near line "
.equ INVALID_N,.-invalid
full:
    .ascii "Assembler limit exceeded or out of memory.\n"
.equ FULL_N,.-full
failed:
    .ascii "Cannot write the output. Use a new, writable file name.\n"
.equ FAILED_N,.-failed
different:
    .ascii "MISMATCH: assembled ELF differs from the reference.\n"
.equ DIFFERENT_N,.-different
same:
    .ascii "MATCH: assembled ELF is identical to the reference.\n"
.equ SAME_N,.-same
image_same:
    .ascii "MATCH: identical object image.\n"
.equ IMAGE_SAME_N,.-image_same
image_different:
    .ascii "MISMATCH: object image differs from the reference.\n"
.equ IMAGE_DIFF_N,.-image_different

.text
.globl _start
_start:
    cld
    cmp qword ptr [rsp],3
    je .Largs
    cmp qword ptr [rsp],4
    je .Lcheck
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
.Lcheck:
    mov rdi,[rsp+16]
    lea rsi,[rip+compare]
    mov ecx,8
    repe cmpsb
    jne .Lusage
    mov byte ptr [rip+check_mode],1
    mov rdi,[rsp+24]
    mov r15,[rsp+32]
    jmp .Lsource
.Largs:
    mov rdi,[rsp+16]
    mov r15,[rsp+24]
.Lsource:
    call .Lread_file
    mov r12,rax
    mov rsi,rax
    mov rdi,rax
    lea r8,[rax+rdx]
    cmp edx,3
    jb .Lnormalize
    cmp word ptr [rsi],0xbbef
    jne .Lnormalize
    cmp byte ptr [rsi+2],0xbf
    jne .Lnormalize
    add rsi,3
.Lnormalize:
    cmp rsi,r8
    jae .Lassemble
    lodsb
    cmp al,13
    jne 1f
    cmp rsi,r8
    jae 1f
    cmp byte ptr [rsi],10
    je .Lnormalize
1:  stosb
    jmp .Lnormalize
.Lassemble:
    sub rdi,r12
    mov r13,rdi
    lea rsi,[rdi+rdi+65536]
    mov eax,CA_MAX_INPUT
    cmp rsi,rax
    cmova rsi,rax
    call .Lalloc
    mov r14,rax
    mov rcx,rsi
    mov rdx,rax
    mov rsi,r13
    mov rdi,r12
    cmp rsi,8
    jb 1f
    movabs rax,0x34366567616d692e     # .image64
    cmp [rdi],rax
    jne 1f
    mov byte ptr [rip+image_mode],1
    call lean_asm_image_build
    jmp 2f
1:  call lean_asm_elf_x64
2:  cmp rax,-2
    je .Lspace
    test rax,rax
    jle .Linvalid
    mov r13,rax
    mov rdi,r15
    cmp byte ptr [rip+check_mode],0
    jne .Lverify
    mov esi,0x800c1                 # O_CLOEXEC | O_EXCL | O_CREAT | O_WRONLY
    mov edx,384                     # 0600, subject to umask
    mov eax,2
    syscall
    test rax,rax
    js .Lfile_error
    mov edi,eax
    mov rsi,r14
    mov rdx,r13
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
.Lverify:
    call .Lread_file
    cmp rdx,r13
    jne .Lmismatch
    mov rsi,rax
    mov rdi,r14
    mov rcx,rdx
    repe cmpsb
    jne .Lmismatch
    lea rsi,[rip+image_same]
    mov edx,OFFSET IMAGE_SAME_N
    cmp byte ptr [rip+image_mode],0
    jne 1f
    lea rsi,[rip+same]
    mov edx,OFFSET SAME_N
1:  mov edi,1
    jmp .Lwrite
.Lmismatch:
    lea rsi,[rip+image_different]
    mov edx,OFFSET IMAGE_DIFF_N
    cmp byte ptr [rip+image_mode],0
    jne .Lerror
    lea rsi,[rip+different]
    mov edx,OFFSET DIFFERENT_N
    jmp .Lerror

# RDI input path. Return RAX pointer, RDX length, preserving R12-R15.
.Lread_file:
    mov esi,0x80800                 # O_RDONLY | O_NONBLOCK | O_CLOEXEC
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
    mov rbp,[rsp+48]
    add rsp,160
    test rbp,rbp
    jz .Linput
    cmp rbp,CA_MAX_INPUT
    ja .Linput
    mov rsi,rbp
    call .Lalloc
    mov rsi,rax
    mov rdx,rbp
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
    mov rax,rsi
    sub rax,rbp
    mov rdx,rbp
    ret
.Lalloc:
    xor edi,edi
    mov edx,3                       # PROT_READ | PROT_WRITE
    mov r10d,0x22                   # MAP_PRIVATE | MAP_ANONYMOUS
    mov r8,-1
    xor r9d,r9d
    mov eax,9
    syscall
    cmp rax,-4095
    jae .Lspace
    ret

.Linvalid:
    lea rsi,[rip+invalid]
    mov edx,OFFSET INVALID_N
    mov edi,2
    mov eax,1
    syscall
    mov eax,[rip+lean_asm_error_line]
    lea r8,[rip+line_buffer+16]
    lea rsi,[r8-1]
    mov byte ptr [rsi],10
    mov ecx,10
1:  xor edx,edx
    div ecx
    add dl,48
    dec rsi
    mov [rsi],dl
    test eax,eax
    jnz 1b
    mov rdx,r8
    sub rdx,rsi
    jmp .Lerror
.Linput:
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
.section .note.GNU-stack,"",@progbits
