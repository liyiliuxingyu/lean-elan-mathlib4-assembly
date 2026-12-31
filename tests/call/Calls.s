# SPDX-License-Identifier: Apache-2.0
# One trusted assembly driver for a block of pointer-call definitions.
# Plan.inc supplies the table and one instrumented label per distinct
# external function. This driver tests the caller, not the external body.
.intel_syntax noprefix
.include "Plan.inc"
.data
counts: .long 5,0,1,-5,0x90000000,5
.equ cases,6
failure: .ascii "FAIL call row 0x"
row_id:  .ascii "00000000"
         .ascii " case 0x"
test_id: .ascii "00000000\n"
.equ failure_size,.-failure
.bss
.balign 16
args:        .skip 512
objects:     .skip 512
want:        .skip 256
capture:     .skip 48
payload:     .quad 0
entry_sp:    .quad 0
record:      .quad 0
phase:       .long 0
called:      .long 0
released:    .long 0
passed:      .long 0
transferred: .long 0

.text
.ifdef WIN64
.globl win_start
win_start:
    sub rsp, 536
.else
.globl _start
_start:
    sub rsp, 528
.endif
    cld
    mov [rip+entry_sp], rsp
    lea r12, [rip+table]
    xor r13d, r13d
.Lnext:
    mov [rip+record], r12
    xor r14d, r14d
.Lrun:
    mov [rip+phase], r14d
    mov dword ptr [rip+called], 0
    mov dword ptr [rip+released], 0
    mov dword ptr [rip+payload], 23
    lea rdi, [rip+objects]
    lea rsi, [rip+args]
    lea rdx, [rip+want]
    lea rax, [rip+counts]
    mov eax, [rax+r14*4]
    xor ecx, ecx
1:  lea r8, [rdi+rcx*8]
    mov [rsi+rcx*8], r8
    mov [r8], eax
    mov [rdx+rcx*4], eax
    inc ecx
    cmp ecx, 64
    jb 1b
    movzx ebp, byte ptr [r12+13]
    xor ecx, ecx
.Ldrop_plan:
    cmp ecx, ebp
    jae .Lcall
    movzx eax, byte ptr [r12+80+rcx]
    cmp r14d, 5
    jne 1f
    cmp eax, 64
    jae 2f
    lea r8d, [rax+rax+1]                # scalar arguments of lean_dec
    mov [rsi+rax*8], r8
    jmp 4f
1:  test r14d, r14d
    jz 2f
    cmp r14d, 1
    je 4f                                # permanent objects
    and eax, 63
    mov dword ptr [rdx+rax*4], 77       # expected mark from cold handler
    jmp 4f
2:  and eax, 63
    dec dword ptr [rdx+rax*4]           # positive fast path
4:  inc ecx
    jmp .Ldrop_plan
.Lcall:
.ifdef WIN64
    lea rsi, [rip+args+32]
    lea rdi, [rsp+32]
    mov ecx, 60
    rep movsq
    mov rcx, [rip+args]
    mov rdx, [rip+args+8]
    mov r8, [rip+args+16]
    mov r9, [rip+args+24]
.else
    lea rsi, [rip+args+48]
    mov rdi, rsp
    mov ecx, 58
    rep movsq
    mov rdi, [rip+args]
    mov rsi, [rip+args+8]
    mov rdx, [rip+args+16]
    mov rcx, [rip+args+24]
    mov r8, [rip+args+32]
    mov r9, [rip+args+40]
.endif
    call qword ptr [r12]
    lea rcx, [rip+payload]
    cmp rax, rcx
    jne .Lbad
    cmp dword ptr [rax], 23
    jne .Lbad
    cmp dword ptr [rip+called], 1
    jne .Lbad
    xor eax, eax
    cmp r14d, 2
    jb 1f
    cmp r14d, 4
    ja 1f
    mov eax, ebp
1:  cmp eax, [rip+released]
    jne .Lbad
    lea rdx, [rip+objects]
    lea rdi, [rip+want]
    xor ecx, ecx
2:  mov eax, [rdx+rcx*8]
    cmp eax, [rdi+rcx*4]
    jne .Lbad
    inc ecx
    cmp ecx, 64
    jb 2b
    inc dword ptr [rip+passed]
    inc r14d
    cmp r14d, cases
    jb .Lrun
    add r12, 152
    inc r13d
    cmp r13d, entries
    jb .Lnext
    cmp dword ptr [rip+passed], entries*cases
    jne .Lbad
    lea r12, [rip+success]
    mov r13d, success_size
    xor r14d, r14d
    jmp .Lreport

# The per-name shim sets R10D and jumps here. Use only ABI volatile
# registers, even if a C compiler has saved its caller's registers.
.Ltarget:
    mov rax, rsp
    and eax, 15
    cmp eax, 8
    jne .Lbad
    mov r11, [rip+record]
    cmp r10d, [r11+8]
    jne .Lbad
    inc dword ptr [rip+called]
    cmp dword ptr [rip+called], 1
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
    movzx ecx, byte ptr [r11+12]
    xor r10d, r10d
.Lreceived:
    cmp r10d, ecx
    jae .Ltarget_ok
    movzx eax, byte ptr [r11+r10+16]
    lea rdx, [rip+args]
    mov r8, [rdx+rax*8]
.ifdef WIN64
    cmp r10d, 4
    jb 1f
    mov r9, [rsp+r10*8+8]
.else
    cmp r10d, 6
    jb 1f
    mov r9, [rsp+r10*8-40]
.endif
    jmp 2f
1:  lea rax, [rip+capture]
    mov r9, [rax+r10*8]
2:  cmp r8, r9
    jne .Lbad
    inc r10d
    jmp .Lreceived
.Ltarget_ok:
    # A genuine callee may overwrite every volatile register, plus all
    # shadow slots on Windows. The wrapper must keep its own saved values.
.ifdef WIN64
    mov qword ptr [rsp+8], 0
    mov qword ptr [rsp+16], 0
    mov qword ptr [rsp+24], 0
    mov qword ptr [rsp+32], 0
.endif
    lea rax, [rip+payload]
    jmp .Lvolatile

.globl lean_dec_ref_cold
lean_dec_ref_cold:
    mov rax, rsp
    and eax, 15
    cmp eax, 8
    jne .Lbad
    cmp dword ptr [rip+called], 1
    jne .Lbad
    mov eax, [rip+phase]
    sub eax, 2
    cmp eax, 2
    ja .Lbad
    mov r11, [rip+record]
    mov edx, [rip+released]
    movzx eax, byte ptr [r11+13]
    cmp edx, eax
    jae .Lbad
    movzx eax, byte ptr [r11+rdx+80]
    and eax, 63
    lea rdx, [rip+objects]
    lea rax, [rdx+rax*8]
.ifdef WIN64
    cmp rax, rcx
.else
    cmp rax, rdi
.endif
    jne .Lbad
    mov edx, [rip+phase]
    lea r8, [rip+counts]
    mov ecx, [r8+rdx*4]
    cmp ecx, [rax]
    jne .Lbad
    mov dword ptr [rax], 77
    inc dword ptr [rip+released]
    xor eax, eax
.Lvolatile:
    xor ecx, ecx
    xor edx, edx
    xor r8d, r8d
    xor r9d, r9d
    xor r10d, r10d
    xor r11d, r11d
.ifndef WIN64
    xor edi, edi
    xor esi, esi
.endif
    ret
.Lbad:
    mov rsp, [rip+entry_sp]
    mov r12, [rip+record]
    mov r13d, [r12+144]
    mov r14d, [rip+phase]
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
