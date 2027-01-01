# SPDX-License-Identifier: Apache-2.0
# Independent runtime probe. Each trial has a complete precomputed trace.
# Only the generated functions under test can call the external labels.
.intel_syntax noprefix
.include "Plan.inc"
.data
failure: .ascii "FAIL closure row 0x"
row_id:  .ascii "00000000"
         .ascii " case 0x"
test_id: .ascii "00000000\n"
.equ failure_size,.-failure
.bss
.balign 16
objects:     .skip 64*2048
capture:     .skip 48
inbound:     .skip 256
cursor:      .quad 0
entry_sp:    .quad 0
header:      .quad 0
transferred: .long 0

.text
# R11 points into the data stream. R10 is the address of the object pool.
.macro value
    mov eax, [r11]
    add r11, 4
    test al, 1
    jnz 99f
    add rax, r10
99:
.endm
.macro snapshot init
    mov ecx, [r11]
    add r11, 4
    test ecx, ecx
    jz 96f
95: mov edx, [r11]
    mov eax, [r11+4]
.if \init
    mov [r10+rdx], eax
.else
    cmp [r10+rdx], eax
    jne .Lbad
.endif
    add r11, 8
    dec ecx
    jnz 95b
96:
.endm
.ifdef WIN64
.globl win_start
win_start:
    sub rsp, 296
.else
.globl _start
_start:
    sub rsp, 288
.endif
    cld
    mov [rip+entry_sp], rsp
    lea r11, [rip+events]
    lea r12, [rip+table]
    xor r13d, r13d
.Lnext:
    xor r14d, r14d
.Ltrial:
    mov [rip+header], r11
    cmp [r11+4], r14d
    jne .Lbad
    mov ebp, [r11+8]
    add r11, 12
    lea r10, [rip+objects]
    snapshot 1
    mov ecx, [r11]
    add r11, 4
    test ecx, ecx
    jz 2f
1:  mov edx, [r11]
    add r11, 4
    value
    mov [r10+rdx], rax
    dec ecx
    jnz 1b
2:  xor ebx, ebx
    lea r15, [rip+inbound]
.Larg:
    cmp ebx, ebp
    jae .Linvoke
    value
    mov [r15+rbx*8], rax
.ifdef WIN64
    mov [rsp+rbx*8], rax
.else
    cmp ebx, 6
    jb 1f
    mov [rsp+rbx*8-48], rax
1:
.endif
    inc ebx
    jmp .Larg
.Linvoke:
    mov [rip+cursor], r11
.ifdef WIN64
    mov rcx, [r15]
    mov rdx, [r15+8]
    mov r8, [r15+16]
    mov r9, [r15+24]
.else
    mov rdi, [r15]
    mov rsi, [r15+8]
    mov rdx, [r15+16]
    mov rcx, [r15+24]
    mov r8, [r15+32]
    mov r9, [r15+40]
.endif
    call qword ptr [r12]
    cmp rsp, [rip+entry_sp]
    jne .Lbad
    mov r8, rax
    mov r11, [rip+cursor]
    lea r10, [rip+objects]
    cmp dword ptr [r11], 255
    jne .Lbad
    add r11, 4
    value
    cmp rax, r8
    jne .Lbad
    snapshot 0
    inc r14d
    cmp r14d, phases
    jb .Ltrial
    add r12, 8
    inc r13d
    cmp r13d, entries
    jb .Lnext
    lea rax, [rip+limit]
    cmp rax, r11
    jne .Lbad
    lea r12, [rip+success]
    mov r13d, success_size
    xor r14d, r14d
    jmp .Lreport

.macro apply n
.globl lean_apply_\n
lean_apply_\n:
    mov eax, \n
    jmp .Lreceive
.endm
.irp arg,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16
    apply \arg
.endr
.globl lean_dec_ref_cold
lean_dec_ref_cold:
    xor eax, eax
.Lreceive:
    mov r11, [rip+cursor]
    cmp [r11], eax
    jne .Lbad
    mov r10, rsp
    and r10d, 15
    cmp r10d, 8
    jne .Lbad
.ifdef WIN64
    mov [rip+capture], rcx
    mov [rip+capture+8], rdx
    mov [rip+capture+16], r8
    mov [rip+capture+24], r9
.else
    mov [rip+capture], rdi
    mov [rip+capture+8], rsi
    mov [rip+capture+16], rdx
    mov [rip+capture+24], rcx
    mov [rip+capture+32], r8
    mov [rip+capture+40], r9
.endif
    mov r9d, eax
    add r11, 4
    lea r10, [rip+objects]
    lea r8, [rip+capture]
    xor ecx, ecx
.Lexpect:
    value
.ifdef WIN64
    cmp ecx, 4
    jb 1f
    cmp rax, [rsp+rcx*8+8]
.else
    cmp ecx, 6
    jb 1f
    cmp rax, [rsp+rcx*8-40]
.endif
    jmp 2f
1:  cmp rax, [r8+rcx*8]
2:  jne .Lbad
    inc ecx
    cmp ecx, r9d
    jbe .Lexpect
    snapshot 0
    test r9d, r9d
    jz .Ldrop
    value
    jmp .Ldone
.Ldrop:
    mov rax, [r8]
    mov dword ptr [rax], 77
    xor eax, eax
.Ldone:
    mov [rip+cursor], r11
.ifdef WIN64
    mov qword ptr [rsp+8], 0
    mov qword ptr [rsp+16], 0
    mov qword ptr [rsp+24], 0
    mov qword ptr [rsp+32], 0
.else
    xor edi, edi
    xor esi, esi
.endif
    xor ecx, ecx
    xor edx, edx
    xor r8d, r8d
    xor r9d, r9d
    xor r10d, r10d
    xor r11d, r11d
    ret

.Lbad:
    mov rsp, [rip+entry_sp]
    mov r12, [rip+header]
    mov eax, [r12]
    lea rdi, [rip+row_id]
    call .Lhex
    mov eax, [r12+4]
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
