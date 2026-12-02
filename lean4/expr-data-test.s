# SPDX-License-Identifier: Apache-2.0
# Standalone model test. Runtime calls are represented by deterministic stubs.
.intel_syntax noprefix
.section .bss
.balign 8
.Lbox: .skip 16
.Lheartbeats: .skip 8
.Lcold_drops: .skip 8
.section .data
.balign 8
.Lowned: .quad 0x0000001000000002, 0x12345678ff000001
.section .rodata
.Lwords:
    .quad 0
    .quad 0xffffffffffffffff
    .quad 0x12345678ff000001
    .quad 0x00000abcdeadc0de
.Lexpected:
    .long 0, 0, 0, 0, 0, 0, 0
    .long 0xffffffff, 255, 0xfffff, 1, 1, 1, 1
    .long 0xff000001, 120, 0x12345, 0, 1, 1, 0
    .long 0xdeadc0de, 188, 0, 0, 1, 0, 1
.Loperations:
    .quad l_Lean_Expr_Data_hash
    .quad l_Lean_Expr_Data_approxDepth
    .quad l_Lean_Expr_Data_looseBVarRange
    .quad l_Lean_Expr_Data_hasFVar
    .quad l_Lean_Expr_Data_hasExprMVar
    .quad l_Lean_Expr_Data_hasLevelMVar
    .quad l_Lean_Expr_Data_hasLevelParam
.Lapp_inputs:
    .quad 0, 0, 0x0000000100000000
    .quad 0x12345678ff000001, 0xfedcba9802000010, 0xfedcbe99fd000011
    .quad -1, 0, -1
    .quad 0x00000fff00000001, 0x0000100100000002, 0x00001fff00000003

.text
.globl _start
_start:
    lea r12, [rip+.Lwords]
    lea r13, [rip+.Lexpected]
    xor ebx, ebx
.Lword:
    xor r14d, r14d
.Lproject:
    mov rdi, [r12+rbx*8]
    lea rax, [rip+.Loperations]
    call [rax+r14*8]
    mov ecx, ebx
    imul ecx, ecx, 7
    add ecx, r14d
    cmp eax, [r13+rcx*4]
    jne .Lfail
    inc r14d
    cmp r14d, 7
    jb .Lproject
    inc ebx
    cmp ebx, 4
    jb .Lword

    mov edi, 55
    mov esi, 55
    call l_Lean_instBEqData__1
    test al, al
    jz .Lfail
    mov esi, 56
    call l_Lean_instBEqData__1
    test al, al
    jnz .Lfail

    lea rbx, [rip+.Lapp_inputs]
    xor r12d, r12d
.Lapp:
    mov rdi, [rbx]
    mov rsi, [rbx+8]
    call l_Lean_Expr_mkAppData
    mov rcx, [rbx+16]
    cmp [rax+8], rcx
    jne .Lfail
    cmp qword ptr [rip+.Lheartbeats], 1
    jne .Lfail
    mov qword ptr [rip+.Lheartbeats], 0
    add rbx, 24
    inc r12d
    cmp r12d, 4
    jb .Lapp

    # An immediate boxed projection consumes one shared reference.
    lea rdi, [rip+.Lowned]
    call l_Lean_Expr_Data_hasExprMVar___boxed
    cmp rax, 3
    jne .Lfail
    cmp dword ptr [rip+.Lowned], 1
    jne .Lfail
    xor edi, edi
    mov eax, 60
    syscall
.Lfail:
    mov edi, 1
    mov eax, 60
    syscall

.globl lean_uint64_mix_hash
lean_uint64_mix_hash:
    mov rax, rdi
    xor rax, rsi
    ret
.globl lean_inc_heartbeat
lean_inc_heartbeat:
    inc qword ptr [rip+.Lheartbeats]
    ret
.globl lean_alloc_object
lean_alloc_object:
    lea rax, [rip+.Lbox]
    ret
.globl lean_dec_ref_cold
lean_dec_ref_cold:
    inc qword ptr [rip+.Lcold_drops]
    ret
.section .note.GNU-stack,"",@progbits
