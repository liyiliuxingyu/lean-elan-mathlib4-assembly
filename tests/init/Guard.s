# SPDX-License-Identifier: Apache-2.0
# Count the guards owned by lean-c-init, using five snapshots in a new process.
# Link this test only with the exact selected functions checked by verify_image.py.
.intel_syntax noprefix
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.balign 8
entries:
.include "Entries.inc"
limit:
.equ function_count, (limit-entries)/4
.bss
.balign 16
snapshot: .skip function_count+1

.text
# The snapshot is all ASCII. The process exits on a malformed guard or
# instruction instead of treating arbitrary data as an initializer.
.Lsnapshot:
    lea r8, [rip+entries]
    lea r9, [rip+limit]
    lea r10, [rip+snapshot]
1:  movsxd rax, dword ptr [r8]
    add rax, r8
    # Offset 8, lea rax,[rip+disp32] on both targets.
    cmp word ptr [rax+8], 0x8d48
    jne .Linvalid
    cmp byte ptr [rax+10], 0x05
    jne .Linvalid
    movsxd r11, dword ptr [rax+11]
    movzx edx, byte ptr [rax+r11+15]
    cmp edx, 1
    ja .Linvalid
    add dl, 48
    mov [r10], dl
    add r8, 4
    inc r10
    cmp r8, r9
    jne 1b
    mov byte ptr [r10], 0
.ifdef WIN64
    lea rcx, [rip+snapshot]
.else
    lea rdi, [rip+snapshot]
.endif
    jmp puts
.Linvalid:
    mov eax, -1
    ret

.macro capture
    call .Lsnapshot
    test eax, eax
    js .Lerror
.endm
.macro initialize name
.ifdef WIN64
    mov ecx, 1
.else
    mov edi, 1
.endif
    call \name
    test rax, rax
    jz .Lerror
    test al, 1
    jnz .Lerror
    cmp dword ptr [rax+4], 0x10000
    jne .Lerror
    cmp qword ptr [rax+8], 1
    jne .Lerror
    cmp dword ptr [rax], 1
    jne .Lerror
.ifdef WIN64
    mov rcx, rax
.else
    mov rdi, rax
.endif
    call lean_dec_ref_cold
.endm

.globl main
.ifdef WIN64
.seh_proc main
.else
.type main,@function
.endif
main:
    sub rsp, 56
.ifdef WIN64
    .seh_stackalloc 56
    .seh_endprologue
    mov [rsp+32], ecx
    mov [rsp+40], rdx
    call __main
    mov ecx, [rsp+32]
    mov rdx, [rsp+40]
.endif
    call lean_setup_args
    capture
    call lean_initialize
    capture
    initialize initialize_Init
    initialize initialize_Init
    capture
    initialize initialize_mathlib_Mathlib
    capture
    initialize initialize_mathlib_Mathlib
    capture
    call lean_io_mark_end_initialization
.ifdef WIN64
    xor ecx, ecx
.else
    xor edi, edi
.endif
    call lean_finalize_for_exit_with_code
    xor eax, eax
    jmp .Lreturn
.Lerror:
    mov eax, 1
.Lreturn:
    add rsp, 56
    ret
.ifdef WIN64
.seh_endproc
.else
.size main,.-main
.section .note.GNU-stack,"",@progbits
.endif
