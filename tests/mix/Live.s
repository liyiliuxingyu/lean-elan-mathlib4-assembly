# SPDX-License-Identifier: Apache-2.0
# Four concrete paths in Lean.PrettyPrinter, ending at two constructors.
# For each path: 256 byte values x four reference-count cases.
.intel_syntax noprefix
.include "Live.inc"
.data
levels:
.ifdef REAL_RUNTIME
    .long 5,0,-5,2
.else
    .long 5,0,7,2
.endif
success: .ascii "PASS 4 paths, 4096 constructor results\n"
.equ success_size, .-success
failure: .ascii "FAIL path 0x"
row_id: .ascii "00000000"
    .ascii " phase 0x"
test_id: .ascii "00000000\n"
.equ failure_size,.-failure
.bss
.balign 16
objects: .skip 5*16
slot: .skip 40
beats: .long 0
requests: .long 0
transferred: .long 0
passed: .long 0
saved: .quad 0
.text
.ifndef REAL_RUNTIME
.globl lean_inc_heartbeat
lean_inc_heartbeat:
    inc dword ptr [rip+beats]
    ret
.globl lean_internal_panic_out_of_memory
.globl lean_dec_ref_cold
lean_internal_panic_out_of_memory:
lean_dec_ref_cold:
    jmp .Lbad
.globl lean_alloc_object
.globl malloc
lean_alloc_object:
malloc:
.ifdef WIN64
    cmp ecx, 24
.else
    cmp edi, 24
.endif
    jne .Lbad
    inc dword ptr [rip+requests]
    lea rax, [rip+slot+8]
    ret
.endif
.ifdef WIN64
.globl win_start
win_start:
    sub rsp, 72
.else
.globl _start
_start:
    sub rsp, 64
.endif
    cld
    mov [rip+saved], rsp
    lea r12, [rip+table]
    xor r13d, r13d
.Lnext:
    xor r14d, r14d
.Lrun:
    mov eax, r14d
    shr eax, 8
    lea rdx, [rip+levels]
    mov ebp, [rdx+rax*4]
    lea rbx, [rip+objects]
    mov [rbx], ebp
    mov [rbx+16], ebp
    mov [rbx+32], ebp
    mov [rbx+48], ebp
    mov [rbx+64], ebp
    mov dword ptr [rip+beats], 0
    mov dword ptr [rip+requests], 0
    mov qword ptr [rip+slot], 81
    mov qword ptr [rip+slot+8], 0
    mov qword ptr [rip+slot+16], 0
    mov qword ptr [rip+slot+24], 0
    mov qword ptr [rip+slot+32], 79
    movzx eax, r14b
    test r13d, 1
    jz 1f
    lea eax, [rax+rax+1]
1:
.ifdef WIN64
    mov rcx, rbx
    mov edx, eax
    lea r8, [rbx+16]
    lea r9, [rbx+32]
    lea rax, [rbx+48]
    mov [rsp+32], rax
    lea rax, [rbx+64]
    mov [rsp+40], rax
    mov qword ptr [rsp+48], 1
.else
    mov rdi, rbx
    mov esi, eax
    lea rdx, [rbx+16]
    lea rcx, [rbx+32]
    lea r8, [rbx+48]
    lea r9, [rbx+64]
    mov qword ptr [rsp], 1
.endif
    call qword ptr [r12+r13*8]
    test rax, rax
    jz .Lbad
    test al, 7
    jnz .Lbad
    cmp qword ptr [rax-8], 16
    jne .Lbad
    cmp dword ptr [rax], 1
    jne .Lbad
    cmp dword ptr [rax+4], 65536
    jne .Lbad
    cmp qword ptr [rax+8], 1
    jne .Lbad
.ifdef REAL_RUNTIME
    mov rcx, rax
    call lean_dec_ref_cold
.else
    lea rdx, [rip+slot+16]
    cmp rdx, rax
    jne .Lbad
    cmp dword ptr [rip+requests], 1
    jne .Lbad
    cmp dword ptr [rip+beats], 1
    jne .Lbad
    cmp qword ptr [rip+slot], 81
    jne .Lbad
    cmp qword ptr [rip+slot+32], 79
    jne .Lbad
.endif
    test r13d, 1
    jz .Lcheck
    test ebp, ebp
    jz .Lcheck
    js 1f
    dec ebp
    jmp .Lcheck
1:  inc ebp
.Lcheck:
    mov ecx, 5
2:  cmp ebp, [rbx]
    jne .Lbad
    add rbx, 16
    loop 2b
    inc dword ptr [rip+passed]
    inc r14d
    cmp r14d, 1024
    jb .Lrun
    inc r13d
    cmp r13d, 4
    jb .Lnext
    cmp dword ptr [rip+passed], 4096
    jne .Lbad
    lea r12, [rip+success]
    mov r13d, success_size
    xor r14d, r14d
    jmp .Lreport
.Lbad:
    mov rsp, [rip+saved]
    mov eax, r13d
    lea rdi, [rip+row_id]
    call .Lhex
    mov eax, r14d
    lea rdi, [rip+test_id]
    call .Lhex
    lea r12, [rip+failure]
    mov r13d, failure_size
    mov r14d, 1
.Lreport:
.ifdef WIN64
    mov ecx, -11
    call GetStdHandle
    mov rbx, rax
.endif
.Loutput:
.ifdef WIN64
    mov rcx, rbx
    mov rdx, r12
    mov r8d, r13d
    lea r9, [rip+transferred]
    mov qword ptr [rsp+32], 0
    call WriteFile
    test eax, eax
    jz .Lio
    mov eax, [rip+transferred]
.else
    mov eax, 1
    mov edi, 1
    mov rsi, r12
    mov edx, r13d
    syscall
    cmp rax, -4
    je .Loutput
.endif
    test rax, rax
    jle .Lio
    add r12, rax
    sub r13d, eax
    ja .Loutput
    je .Lexit
.Lio:
    mov r14d, 2
.Lexit:
.ifdef WIN64
    mov ecx, r14d
    call ExitProcess
.else
    mov edi, r14d
    mov eax, 60
    syscall
.endif
.Lhex:
    mov ecx, 8
1:  rol eax, 4
    mov edx, eax
    and edx, 15
    cmp dl, 10
    jb 2f
    add dl, 39
2:  add dl, 48
    mov [rdi], dl
    inc rdi
    loop 1b
    ret
.ifndef WIN64
.section .note.GNU-stack,"",@progbits
.endif
