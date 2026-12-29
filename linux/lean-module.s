# SPDX-License-Identifier: Apache-2.0
# Linux x86-64 host for the bounded module archive reader. No libc.
.intel_syntax noprefix
.include "lean4/module-index.inc"

.section .rodata
ml_help: .asciz "--help"
ml_find: .asciz "--find"
ml_all: .asciz "--verify-all"
ml_verify: .asciz "--verify"
ml_extract: .asciz "--extract"
ml_theorem: .asciz "--theorem"
ml_proofs: .asciz "--proofs"
ml_prefix: .asciz "--prefix"
ml_src: .asciz "Code.s"
ml_obj: .asciz "Module.o"
ml_list: .asciz "Listing.txt"

.bss
.balign 16
ml_stat: .skip 144
ml_path: .skip 8
ml_fd: .skip 4

.text
.globl _start
_start:
    cld
    mov r12,[rsp]
    cmp r12,2
    jne .Lml_options
    mov rsi,[rsp+16]
    lea rdi,[rip+ml_help]
    mov ecx,7
    repe cmpsb
    jne ma_fail
    lea rdi,[rip+ma_intro]
    mov esi,OFFSET MA_INTRO_N
    call ma_print
    jmp ma_ok
.Lml_options:
    cmp r12,3
    jne 1f
    mov rsi,[rsp+16]
    lea rdi,[rip+ml_all]
    mov ecx,13
    repe cmpsb
    jne ma_fail
    mov dword ptr [rip+ma_mode],4
    jmp .Lml_open
1:  cmp r12,5
    je .Lml_extract
    cmp r12,4
    jne ma_fail
    mov eax,1
    mov rsi,[rsp+16]
    lea rdi,[rip+ml_find]
    mov ecx,7
    repe cmpsb
    je .Lml_input
    mov eax,5
    mov rsi,[rsp+16]
    lea rdi,[rip+ml_theorem]
    mov ecx,10
    repe cmpsb
    je .Lml_input
    mov eax,6
    mov rsi,[rsp+16]
    lea rdi,[rip+ml_proofs]
    mov ecx,9
    repe cmpsb
    je .Lml_input
    mov eax,7
    mov rsi,[rsp+16]
    lea rdi,[rip+ml_prefix]
    mov ecx,9
    repe cmpsb
    je .Lml_input
    mov eax,2
    mov rsi,[rsp+16]
    lea rdi,[rip+ml_verify]
    mov ecx,9
    repe cmpsb
    jne ma_fail
    jmp .Lml_input
.Lml_extract:
    mov rsi,[rsp+16]
    lea rdi,[rip+ml_extract]
    mov ecx,10
    repe cmpsb
    jne ma_fail
    mov rax,[rsp+40]
    mov [rip+ml_path],rax
    mov eax,3
.Lml_input:
    mov [rip+ma_mode],eax
    mov rsi,[rsp+32]
    lea rdi,[rip+ma_query]
    mov ecx,1024
1:  lodsb
    stosb
    test al,al
    jz 2f
    dec ecx
    jnz 1b
    jmp ma_fail
2:
.Lml_open:
    mov eax,257
    mov edi,-100
    mov rsi,[rsp+24]
    mov edx,0xa0800                 # read only, O_NONBLOCK for non-regular inputs
    xor r10d,r10d
    syscall
    test rax,rax
    js ma_fail
    mov [rip+ml_fd],eax
    mov edi,eax
    lea rsi,[rip+ml_stat]
    mov eax,5
    syscall
    test rax,rax
    jne ma_fail
    mov eax,[rip+ml_stat+24]
    and eax,0xf000
    cmp eax,0x8000
    jne ma_fail
    mov rax,[rip+ml_stat+48]
    mov [rip+ma_size],rax
    jmp ma_process

# Internal API in SysV registers. Reject a short, truncated or unreadable file.
ma_read_at:
    mov r10,rdi
    mov edi,[rip+ml_fd]
    xchg rsi,rdx
1:  mov eax,17
    syscall
    cmp rax,-4
    je 1b
    test rax,rax
    jle ma_fail
    add rsi,rax
    add r10,rax
    sub rdx,rax
    jnz 1b
    ret

ma_alloc:
    mov esi,edi
    mov eax,9
    xor edi,edi
    mov edx,3
    mov r10d,0x22
    mov r8,-1
    xor r9d,r9d
    syscall
    cmp rax,-4095
    jae ma_fail
    ret

ma_print:
    mov rdx,rsi
    mov rsi,rdi
    mov edi,1
.Lml_write:
    mov eax,1
    syscall
    cmp rax,-4
    je .Lml_write
    test rax,rax
    jle ma_fail
    add rsi,rax
    sub rdx,rax
    jnz .Lml_write
    ret

.macro ml_save name,n
    mov eax,257
    mov edi,r12d
    lea rsi,[rip+\name]
    mov edx,0xa00c1
    mov r10d,384
    syscall
    test rax,rax
    js ma_fail
    mov edi,eax
    mov rsi,[rip+ma_data+8*\n]
    mov edx,[rip+ma_bytes+4*\n]
    call .Lml_write
    mov eax,3
    syscall
    test rax,rax
    jne ma_fail
.endm
ma_save:
    push r12
    mov eax,258
    mov edi,-100
    mov rsi,[rip+ml_path]
    mov edx,448
    syscall
    test rax,rax
    jne ma_fail
    mov eax,257
    mov edi,-100
    mov rsi,[rip+ml_path]
    mov edx,0xb0000
    xor r10d,r10d
    syscall
    test rax,rax
    js ma_fail
    mov r12d,eax
    ml_save ml_src,0
    ml_save ml_obj,1
    ml_save ml_list,2
    mov edi,r12d
    mov eax,3
    syscall
    test rax,rax
    jne ma_fail
    pop r12
    ret

ma_fail:
    lea rdi,[rip+ma_problem]
    mov esi,OFFSET MA_PROBLEM_N
mp_invalid:
    mov ebx,1
    jmp .Lml_error
mp_not_found:
    mov ebx,2
.Lml_error:
    mov rdx,rsi
    mov rsi,rdi
    mov edi,2
    mov eax,1
    syscall
    mov edi,ebx
    jmp .Lml_exit
ma_ok:
    xor edi,edi
.Lml_exit:
    mov eax,60
    syscall
    ud2
.section .note.GNU-stack,"",@progbits
