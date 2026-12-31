# SPDX-License-Identifier: Apache-2.0
# Reserve a function-sized gap for the instruction rows from lean-slice.
# Assemble only. The template with NOPs must never be executed.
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
    call ExitProcess
    ud2
.else
    mov edi,r13d
    mov eax,60
    syscall
    ud2
.endif
.balign 16
.Lxor3:
.if FN_BYTES < 1
    .error "Define FN_BYTES to the verified symbol length"
.endif
.rept FN_BYTES
    nop
.endr
.ifndef WIN64
.section .note.GNU-stack,"",@progbits
.endif
