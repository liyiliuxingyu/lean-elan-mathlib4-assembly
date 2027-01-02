# SPDX-License-Identifier: Apache-2.0
# Test four distinguishable states. Slots, once tokens, callbacks and
# payloads are shared by accessors that name the same storage.
.intel_syntax noprefix
.include "Plan.inc"
.data
failure: .ascii "FAIL global row 0x"
row_id:  .ascii "00000000"
         .ascii " case 0x"
test_id: .ascii "00000000\n"
.equ failure_size,.-failure
.bss
.balign 16
current:     .quad 0
entry_sp:    .quad 0
one_call:    .long 0
cold_count:  .long 0
transferred: .long 0

.text
.ifdef WIN64
.globl win_start
win_start:
    sub rsp, 584
.else
.globl _start
_start:
    sub rsp, 576
.endif
    cld
    mov [rip+entry_sp], rsp
    lea r12, [rip+table]
.Lrow:
    mov [rip+current], r12
    xor r13d, r13d
.Ltrial:
    mov dword ptr [rip+one_call], 0
    xor r15d, r15d
    mov r10, [r12+8]
    mov r11, [r12+16]
    mov r14, [r12+32]
    cmp qword ptr [r12+48], 1
    je .Laddress
    test r11, r11
    jnz .Lonce
    # An exported pointer can change between calls, including to NULL.
    cmp r13d, 1
    je 1f
    lea r14, [rip+second]
    cmp r13d, 2
    je 1f
    xor r14d, r14d
1:  mov [r10], r14
    jmp .Linvoke
.Laddress:
    mov r14, r10
    jmp .Linvoke
.Lonce:
    cmp r13d, 1
    je .Linvoke                       # warm with the original payload
    cmp r13d, 2
    je 1f
    mov qword ptr [r10], 0
    mov qword ptr [r11], 0
    inc r15d
    jmp .Linvoke
1:  lea r14, [rip+second]
    mov [r10], r14
    # The state is the low DWORD. A nonzero lock is not part of it.
    mov dword ptr [r11+4], 1
.Linvoke:
    mov rdi, rsp
    mov ecx, 68
    mov eax, 3
    rep stosq
    mov ecx, eax
    mov edx, eax
    mov r8d, eax
    mov r9d, eax
    mov esi, eax
    mov edi, eax
    call qword ptr [r12]
    cmp rsp, [rip+entry_sp]
    jne .Lbad
    cmp r12, [rip+current]
    jne .Lbad
    cmp rax, r14
    jne .Lbad
    cmp [rip+one_call], r15d
    jne .Lbad
    mov r10, [r12+8]
    cmp qword ptr [r12+48], 1
    je 1f
    cmp [r10], r14
    jne .Lbad
    mov r11, [r12+16]
    test r11, r11
    jz 2f
    cmp dword ptr [r11], 1
    jne .Lbad
    xor eax, eax
    cmp r13d, 2
    sete al
    cmp [r11+4], eax
    jne .Lbad
    jmp 2f
1:  cmp qword ptr [r10], 0x1234
    jne .Lbad
    cmp qword ptr [r10+8], 0xabcd
    jne .Lbad
2:  inc r13d
    cmp r13d, 4
    jb .Ltrial
    add r12, 56
    lea rax, [rip+table_end]
    cmp r12, rax
    jb .Lrow
    cmp dword ptr [rip+cold_count], EXPECTED_COLD
    jne .Lbad
    lea r12, [rip+success]
    mov r13d, success_size
    xor r14d, r14d
    jmp .Lreport

# A strict test double of the cold routine for this ABI. The Linux
# and Windows probes both verify the callback and the returned object.
.globl lean_obj_once_cold
lean_obj_once_cold:
    mov rax, rsp
    and eax, 15
    cmp eax, 8
    jne .Lbad
    mov r10, [rip+current]
.ifdef WIN64
    cmp [r10+8], rcx
    jne .Lbad
    cmp [r10+16], rdx
    jne .Lbad
    cmp [r10+24], r8
    jne .Lbad
    mov qword ptr [rsp+8], 0
    mov qword ptr [rsp+16], 0
    mov qword ptr [rsp+24], 0
    mov qword ptr [rsp+32], 0
.else
    cmp [r10+8], rdi
    jne .Lbad
    cmp [r10+16], rsi
    jne .Lbad
    cmp [r10+24], rdx
    jne .Lbad
.endif
    cmp qword ptr [r10+48], 2
    jne .Lbad
    mov r11, [r10+16]
    cmp qword ptr [r11], 0
    jne .Lbad
    mov r11, [r10+8]
    cmp qword ptr [r11], 0
    jne .Lbad
    inc dword ptr [rip+cold_count]
    inc dword ptr [rip+one_call]
    sub rsp, 40
    call qword ptr [r10+24]
    add rsp, 40
    mov r10, [rip+current]
    cmp [r10+32], rax
    jne .Lbad
    mov r11, [r10+8]
    mov [r11], rax
    mov r11, [r10+16]
    mov dword ptr [r11], 1
    ret

.Lbad:
    mov rsp, [rip+entry_sp]
    mov r12, [rip+current]
    mov eax, [r12+40]
    lea rdi, [rip+row_id]
    call .Lhex
    mov eax, r13d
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
