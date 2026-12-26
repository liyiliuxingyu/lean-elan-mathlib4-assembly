# SPDX-License-Identifier: Apache-2.0
# COFF IMAGE_REL_AMD64_REL32. The implicit addend lives in the instruction.
.equ RC_CODE_SIZE,16
.equ RC_RELOC_SIZE,10
.ifndef LEANASM_COFF
.equ LEANASM_COFF,1
.endif

.macro rc_check_kind
    cmp word ptr [rbp+8],4
    jne .Lrc_bad
.endm
.macro rc_expression
    mov eax,[rbp+4]
    call .Lrc_ref
    mov ecx,[rbp]
    movsxd rax,dword ptr [r14+rcx]
    mov edx,[rip+rc_next]
    sub edx,ecx
    sub edx,4
    add rax,rdx
    call .Lrc_delta
.endm
.macro rc_jump_number
    jmp .Lrc_number
.endm

# The full builder may still use its bundled LLVM disassembler.
.macro rc_external_decoder
    sub rsp,56
    mov rcx,[rip+rc_ctx]
    lea rdx,[r14+rbx]
    mov r8,r15
    sub r8,rdx
    mov r9d,ebx
    lea rax,[rip+rc_insn]
    mov byte ptr [rax+2044],0
    mov [rsp+32],rax
    mov qword ptr [rsp+40],2044
    call [rip+rc_dis]
    add rsp,56
.endm

.include "lean4/recover-x64.inc"
