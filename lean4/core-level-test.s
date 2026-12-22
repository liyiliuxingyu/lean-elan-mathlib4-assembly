# SPDX-License-Identifier: Apache-2.0
# Test driver. Each line contains two postfix levels. Test both the
# family interner and Sort x : Sort (succ y), then release all objects.
.intel_syntax noprefix
.data
.p2align 3
.Lnames:
# Persistent, distinct numeric Names with identical cached hashes. Supply
# separate copies on alternating uses to exercise structural comparison.
.rept 2
.irp n,1,3,5,7,9,11,13,15
    .long 0
    .word 32
    .byte 2,2
    .quad 1,\n,295
.endr
.endr
.bss
.balign 16
.Lbuf: .skip 4096
.Lresults: .skip 32768
.Lstack: .skip 8192
.text
.globl _start
_start:
    lea rbp,[rip+.Lstack]
    xor r13d,r13d
    xor r14d,r14d
    xor r15d,r15d
.Lread:
    xor eax,eax
    xor edi,edi
    lea rsi,[rip+.Lbuf]
    mov edx,4096
    syscall
    test rax,rax
    js .Lbad
    jz .Leof
    lea rbx,[rip+.Lbuf]
    lea r12,[rbx+rax]
.Lnext:
    cmp rbx,r12
    je .Lread
    movzx eax,byte ptr [rbx]
    inc rbx
    cmp al,10
    je .Lpair
    inc r14d
    cmp r14d,1024
    ja .Lbad
    cmp al,'+'
    je .Lsucc
    cmp al,'m'
    je .Lbinary
    cmp al,'i'
    je .Lbinary
    cmp al,'0'
    je .Lzero
    sub eax,'a'
    cmp eax,7
    ja .Lbad
    mov ecx,r14d
    and ecx,1
    lea eax,[rax+rcx*8]
    shl eax,5
    lea rdi,[rip+.Lnames]
    add rdi,rax
    call lean_level_mk_param
    jmp .Lpush
.Lzero:
    mov eax,1
.Lpush:
    mov [rbp+r15*8],rax
    inc r15d
    jmp .Lnext
.Lsucc:
    test r15d,r15d
    jz .Lbad
    dec r15d
    mov rdi,[rbp+r15*8]
    call lean_level_mk_succ
    jmp .Lpush
.Lbinary:
    cmp r15d,2
    jb .Lbad
    sub r15d,2
    mov rdi,[rbp+r15*8]
    mov rsi,[rbp+r15*8+8]
    cmp al,'m'
    jne .Limax
    call lean_level_mk_max
    jmp .Lpush
.Limax:
    call lean_level_mk_imax
    jmp .Lpush
.Lpair:
    cmp r15d,2
    jne .Lbad
    cmp r13d,32768
    jae .Lbad
    mov rdi,[rbp]
    mov rsi,[rbp+8]
    call asm_core_same_level
    mov r14d,eax
    mov rdi,[rbp]
    call lean_expr_mk_sort
    mov [rbp],rax
    mov rdi,[rbp+8]
    call lean_level_mk_succ
    mov rdi,rax
    call lean_expr_mk_sort
    mov [rbp+8],rax
    mov rsi,rax
    mov rdi,[rbp]
    call asm_core_check
    cmp eax,r14d
    jne .Lbad
    cmp eax,1
    ja .Lbad
    add al,'0'
    lea rcx,[rip+.Lresults]
    mov [rcx+r13],al
    inc r13d
    mov rdi,[rbp]
    call lean_dec
    mov rdi,[rbp+8]
    call lean_dec
    call asm_live_objects
    test rax,rax
    jnz .Lbad
    xor r14d,r14d
    xor r15d,r15d
    jmp .Lnext
.Leof:
    test r14d,r14d
    jnz .Lbad
    lea rbx,[rip+.Lresults]
.Lwrite:
    test r13d,r13d
    jz .Lok
    mov eax,1
    mov edi,1
    mov rsi,rbx
    mov edx,r13d
    syscall
    test rax,rax
    jle .Lbad
    add rbx,rax
    sub r13d,eax
    jmp .Lwrite
.Lbad:
    mov edi,2
    jmp .Lexit
.Lok:
    xor edi,edi
.Lexit:
    mov eax,60
    syscall
.section .note.GNU-stack,"",@progbits
