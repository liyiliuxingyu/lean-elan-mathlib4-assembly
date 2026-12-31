# SPDX-License-Identifier: Apache-2.0
# Link this same test driver to direct objects, GNU-assembled listings
# or the original generated C compiled with the corresponding lean.h.
.intel_syntax noprefix
.include "Plan.inc"
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.balign 8
# Input count, expected count after a retain. Synthetic headers let us
# probe sticky limits without constructing or freeing real shared objects.
counts:
    .long 1,2
    .long 2,3
    .long 127,128
    .long 0x7ffffffe,0x7fffffff
    .long 0x7fffffff,0x80000000
    .long 0,0
    .long 0xffffffff,0xfffffffe
    .long 0xfffffffb,0xfffffffa
    .long 0xa0000000,0x9fffffff
    .long 0x90000001,0x90000000
    .long 0x90000000,0x90000000
    .long 0x8fffffff,0x8fffffff
    .long 0x80000000,0x80000000
.equ cases,(.-counts)/8
    .long 83,83
    .long 97,97
.data
failure: .ascii "FAIL leaf row 0x"
row_id:  .ascii "00000000"
         .ascii " case 0x"
test_id: .ascii "00000000\n"
.equ failure_size,.-failure
.bss
.balign 16
# Lean objects start with a 32-bit count, a 16-bit size, an 8-bit field
# count and an 8-bit tag. No virtual addresses enter the result report.
levels:    .skip 32*2048
fallback:  .skip 2048
payload:   .skip 2048
args:      .skip 512
expected:  .quad 0
passed:    .long 0
transferred: .long 0

.text
.ifdef WIN64
.globl win_start
win_start:
    sub rsp, 536                       # aligned, 64 arg slots incl. shadow
.else
.globl _start
_start:
    sub rsp, 528
.endif
    cld
    lea rax, [rip+fallback]
    mov rdi, rax
    mov ecx, 256
    rep stosq
    mov dword ptr [rip+fallback], 37
    mov dword ptr [rip+fallback+4], 0xff0000
    lea rdi, [rip+payload+8]
    mov ecx, 255
    rep stosq
    mov dword ptr [rip+payload+4], 0xff0000
    lea r12, [rip+table]
    xor r13d, r13d
.Lnext:
    # table entry: address, argument (-1 for box), tagged constant,
    # reference operation, projection depth, up to 32 byte indices.
    xor r14d, r14d
    mov r15d, cases
    cmp dword ptr [r12+16], 2
    je .Lrun
    cmp dword ptr [r12+8], -1
    je .Lrun
    add r15d, 2                        # also return or retain tagged values
.Lrun:
    lea rdi, [rip+args]
    lea rax, [rip+fallback]
    mov ecx, 64
    rep stosq
    lea rsi, [rip+counts]
    mov eax, [rsi+r14*8]
    mov [rip+payload], eax
    cmp dword ptr [r12+16], 0
    je 1f
    mov eax, [rsi+r14*8+4]
1:  mov ebp, eax
    mov ebx, [r12+8]
    cmp ebx, -1
    jne .Lobject
    mov eax, [r12+12]
    mov [rip+expected], rax
    jmp .Lcall
.Lobject:
    lea rdx, [rip+payload]
    cmp r14d, cases
    jb 1f
    mov edx, 1
    je 1f
    mov edx, 0xffffffff
1:  mov [rip+expected], rdx
    # Rebuild from the innermost projection. A wrong load sees fallback.
    mov r8d, [r12+20]
    lea r9, [rip+levels]
.Llayers:
    test r8d, r8d
    jz .Lset
    dec r8d
    mov rdi, r9
    lea rax, [rip+fallback]
    mov ecx, 256
    rep stosq
    mov dword ptr [r9], 45
    mov dword ptr [r9+4], 0xff0000
    movzx eax, byte ptr [r12+24+r8]
    mov [r9+rax*8+8], rdx
    mov rdx, r9
    add r9, 2048
    jmp .Llayers
.Lset:
    lea rax, [rip+args]
    mov [rax+rbx*8], rdx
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
    cmp rax, [rip+expected]
    jne .Lbad
    cmp ebp, [rip+payload]
    jne .Lbad
    cmp dword ptr [rip+fallback], 37
    jne .Lbad
    lea rdi, [rip+levels]
    mov ecx, [r12+20]
1:  test ecx, ecx
    jz 2f
    cmp dword ptr [rdi], 45
    jne .Lbad
    add rdi, 2048
    dec ecx
    jmp 1b
2:  inc dword ptr [rip+passed]
    inc r14d
    cmp r14d, r15d
    jb .Lrun
    add r12, 56
    inc r13d
    cmp r13d, entries
    jb .Lnext
    cmp dword ptr [rip+passed], trials
    jne .Lbad
    lea r12, [rip+success]
    mov r13d, success_size
    xor r14d, r14d
    jmp .Lreport
.Lbad:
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
