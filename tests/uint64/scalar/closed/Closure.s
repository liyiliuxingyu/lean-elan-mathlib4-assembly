# SPDX-License-Identifier: Apache-2.0
# Test-only single-thread ABI for exactly one unshared binary closure
# with no environment and two immediate arguments. The boxed target
# is taken from the original C module. No target program uses this file.
.intel_syntax noprefix
.section .bss
.balign 16
.Lone:    .skip 24
.Lalloc:  .quad 0
.Lfree:   .quad 0
.Lapply:  .quad 0
.text

.macro first_arg
.ifdef WIN64
    mov rax, rcx
.else
    mov rax, rdi
.endif
.endm

.globl lean_alloc_object
lean_alloc_object:
    first_arg
    cmp rax, 24
    jne .Lbad
    mov rax, [rip+.Lalloc]
    cmp rax, [rip+.Lfree]
    jne .Lbad
    inc qword ptr [rip+.Lalloc]
    lea rax, [rip+.Lone]
    mov qword ptr [rax], 0
    ret

.macro check_header
    lea r10, [rip+.Lone]
    cmp rax, r10
    jne .Lbad
    cmp byte ptr [rax+7], 245
    jne .Lbad
    cmp dword ptr [rax+16], 2
    jne .Lbad
    mov r10, [rip+.Lalloc]
    dec r10
    cmp r10, [rip+.Lfree]
    jne .Lbad
.endm

.globl lean_apply_2
lean_apply_2:
    first_arg
    check_header
    cmp dword ptr [rax], 1
    jb .Lbad
    cmp dword ptr [rax], 3
    ja .Lbad
    mov r11, [rax+8]
    inc qword ptr [rip+.Lapply]
    sub dword ptr [rax], 1
    jnz 1f
    inc qword ptr [rip+.Lfree]
1:
.ifdef WIN64
    test dl, 1
    jz .Lbad
    test r8b, 1
    jz .Lbad
    mov rcx, rdx
    mov rdx, r8
.else
    test sil, 1
    jz .Lbad
    test dl, 1
    jz .Lbad
    mov rdi, rsi
    mov rsi, rdx
.endif
    jmp r11

.globl lean_dec_ref_cold
lean_dec_ref_cold:
    first_arg
    check_header
    cmp dword ptr [rax], 1
    jne .Lbad
    mov dword ptr [rax], 0
    inc qword ptr [rip+.Lfree]
    ret

.globl counts_ok
counts_ok:
    xor eax, eax
    mov rdx, [rip+.Lalloc]
    cmp rdx, [rip+.Lfree]
    jne 1f
    cmp rdx, 32*65536+6
    jne 1f
    mov rcx, [rip+.Lapply]
    cmp rcx, rdx
    jb 1f
    shl rdx, 2
    cmp rcx, rdx
    ja 1f
    mov eax, 1
1:  ret

# Every slice contains only ASCII and all indexes are small naturals.
# Failing fast here catches broken invariants in the fixture.
.irp name,lean_big_usize_to_nat,lean_nat_big_add,lean_nat_big_eq,lean_nat_big_sub,lean_notify_assert,lean_string_utf8_get_fast_cold,lean_string_utf8_next_fast_cold
.globl \name
\name:
.endr
.Lbad:
.ifdef WIN64
    mov ecx, 91
    and rsp, -16
    sub rsp, 32
    call ExitProcess
.else
    mov edi, 91
    mov eax, 60
    syscall
.endif
    ud2
.ifndef WIN64
.section .note.GNU-stack,"",@progbits
.endif
