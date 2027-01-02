# SPDX-License-Identifier: Apache-2.0
# Invoke every accessor twice after real module initialization. Table
# entries store signed offsets relative to their own field, including
# references to the original static data now reachable under aliases.
.intel_syntax noprefix
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.balign 8
.include "Globals.inc"
pass:  .asciz "PASS 15011 global accessors, 30022 calls"
error: .asciz "FAIL after the preceding entries"
.bss
.balign 16
trace: .skip 15012
.text

.macro loadptr dst,off
    movsxd \dst, dword ptr [r12+\off]
    add \dst, r12
    add \dst, \off
.endm
.macro arg1 reg
.ifdef WIN64
    mov rcx, \reg
.else
    mov rdi, \reg
.endif
.endm
.globl main
.ifdef WIN64
.seh_proc main
.else
.type main,@function
.endif
main:
    push r12
.ifdef WIN64
    .seh_pushreg r12
.endif
    push r13
.ifdef WIN64
    .seh_pushreg r13
.endif
    push r14
.ifdef WIN64
    .seh_pushreg r14
.endif
    push r15
.ifdef WIN64
    .seh_pushreg r15
.endif
    sub rsp, 584
.ifdef WIN64
    .seh_stackalloc 584
    .seh_endprologue
    mov [rsp+32], ecx
    mov [rsp+40], rdx
    call __main
    mov ecx, [rsp+32]
    mov rdx, [rsp+40]
.endif
    call lean_setup_args
    call lean_initialize
    lea r12, [rip+roots]
    lea r13, [rip+trace]
.Linit:
    loadptr r11,0
    arg1 1
    call r11
    test rax, rax
    jz .Lfail
    test al, 1
    jnz .Lfail
    cmp dword ptr [rax+4], 0x10000
    jne .Lfail
    cmp qword ptr [rax+8], 1
    jne .Lfail
    cmp dword ptr [rax], 1
    jne .Lfail
    arg1 rax
    call lean_dec_ref_cold
    mov byte ptr [r13], '+'
    inc r13
    add r12, 4
    lea rax, [rip+roots_end]
    cmp r12, rax
    jne .Linit
    call lean_io_mark_end_initialization
    lea r12, [rip+rows]
    lea r13, [rip+trace]
    mov byte ptr [r13], 0
.Lrow:
    mov r15d, 'L'
    cmp dword ptr [r12+12], 0
    je .Lfirst
    mov r15d, 'V'
    cmp dword ptr [r12+12], 1
    je .Lfirst
    loadptr r10,8
    mov r15d, [r10]
    cmp r15d, 1
    ja .Lfail
    add r15d, '0'
.Lfirst:
    xor r14d, r14d
.Lcall:
    # These exact bodies never dereference or consume their parameters.
    # Pass lean_box(0) in all integer slots and all possible stack slots.
    mov ecx, 64
    mov eax, 1
1:  mov [rsp+rcx*8-8], rax
    loop 1b
    mov ecx, eax
    mov edx, eax
    mov r8d, eax
    mov r9d, eax
.ifndef WIN64
    mov edi, eax
    mov esi, eax
.endif
    loadptr r11,0
    call r11
    test rax, rax
    jz .Lfail
    loadptr r10,4
    cmp dword ptr [r12+12], 1
    je 1f
    mov r10, [r10]
1:  cmp r10, rax
    jne .Lfail
    cmp dword ptr [r12+12], 2
    jne 2f
    loadptr r10,8
    cmp dword ptr [r10], 1
    jne .Lfail
2:  test r14, r14
    jnz 3f
    mov r14, rax
    jmp .Lcall
3:  cmp r14, rax
    jne .Lfail
    mov [r13], r15b
    inc r13
    mov byte ptr [r13], 0
    add r12, 16
    lea rax, [rip+rows_end]
    cmp r12, rax
    jne .Lrow
    lea rax, [rip+trace]
    arg1 rax
    call puts
    lea rax, [rip+pass]
    arg1 rax
    call puts
    xor r14d, r14d
    jmp .Lexit
.Lfail:
    lea rax, [rip+trace]
    arg1 rax
    call puts
    lea rax, [rip+error]
    arg1 rax
    call puts
    mov r14d, 1
.Lexit:
    arg1 r14
    call lean_finalize_for_exit_with_code
    mov eax, r14d
    add rsp, 584
    pop r15
    pop r14
    pop r13
    pop r12
    ret
.ifdef WIN64
.seh_endproc
.else
.size main,.-main
.section .note.GNU-stack,"",@progbits
.endif
