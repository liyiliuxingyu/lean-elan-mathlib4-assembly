# SPDX-License-Identifier: Apache-2.0
# Call the isolated, relocation-free 36 bytes of Mathlib's Bool.xor3.
# Return the eight output bits as the exit status (expected 0x96).
.intel_syntax noprefix
.text
.ifdef WIN64
.globl win_start
win_start:
    sub rsp,40
.else
.globl _start
_start:
.endif
    xor r12d,r12d
    xor r13d,r13d
.Lcase:
.ifdef WIN64
    mov ecx,r12d
    shr ecx,2
    mov edx,r12d
    shr edx,1
    and edx,1
    mov r8d,r12d
    and r8d,1
.else
    mov edi,r12d
    shr edi,2
    mov esi,r12d
    shr esi,1
    and esi,1
    mov edx,r12d
    and edx,1
.endif
    call .Lxor3
    movzx eax,al
    cmp eax,1
    ja .Lbad
    mov ecx,r12d
    shl eax,cl
    or r13d,eax
    inc r12d
    cmp r12d,8
    jb .Lcase
    jmp .Lexit
.Lbad:
    mov r13d,255
.Lexit:
.ifdef WIN64
    mov ecx,r13d
    call qword ptr [rip+__imp_ExitProcess]
    ud2
.else
    mov edi,r13d
    mov eax,60
    syscall
    ud2
.endif
.balign 16
.Lxor3:
    .incbin "xor3.bin"
.if (.-.Lxor3) != 36
    .error "expected a complete 36-byte Bool.xor3 code section"
.endif
.ifndef WIN64
.section .note.GNU-stack,"",@progbits
.endif
