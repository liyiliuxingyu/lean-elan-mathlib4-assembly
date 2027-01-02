# SPDX-License-Identifier: Apache-2.0
# x86-64 integers/pointers only. Native ABI at *every* call boundary.
.intel_syntax noprefix
.ifdef WIN64
    .set STACK_ARGS, 40
    .set REG_ARGS, 4
    .set HOME, 32
.else
    .set STACK_ARGS, 8
    .set REG_ARGS, 6
    .set HOME, 0
.endif

# All public definitions and local workers have their own unwind ranges.
# Reserve at least 32 bytes when calling out. Never use a red zone.
.macro box_enter name, frame=0, saves:vararg
    .text
    .p2align 4
    .globl \name
.ifdef WIN64
    .seh_proc \name
.else
    .type \name,@function
.endif
\name:
.ifndef WIN64
    .cfi_startproc
.endif
    .set pushed,0
    .ifnb \saves
    .irp reg,\saves
        push \reg
        .set pushed,pushed+8
.ifdef WIN64
        .seh_pushreg \reg
.else
        .cfi_adjust_cfa_offset 8
        .cfi_rel_offset \reg,0
.endif
    .endr
    .endif
    .if \frame
        .if (\frame+pushed)%16 != 8 || \frame < 32
            .error "call frame alignment or home area"
        .endif
        sub rsp,\frame
.ifdef WIN64
        .seh_stackalloc \frame
.else
        .cfi_adjust_cfa_offset \frame
.endif
    .endif
.ifdef WIN64
    .seh_endprologue
.endif
.endm
.macro box_end name
.ifdef WIN64
    .seh_endproc
.else
    .cfi_endproc
    .size \name,.-\name
.endif
.endm
.macro box_leave name, frame=0, restores:vararg
    .if \frame
        add rsp,\frame
.ifndef WIN64
        .cfi_adjust_cfa_offset -\frame
.endif
    .endif
    .ifnb \restores
    .irp reg,\restores
        pop \reg
.ifndef WIN64
        .cfi_adjust_cfa_offset -8
        .cfi_restore \reg
.endif
    .endr
    .endif
    ret
    box_end \name
.endm

.macro first dst
.ifdef WIN64
    mov \dst,rcx
.else
    mov \dst,rdi
.endif
.endm
.macro second dst
.ifdef WIN64
    mov \dst,edx
.else
    mov \dst,esi
.endif
.endm
.macro third dst
.ifdef WIN64
    mov \dst,r8
.else
    mov \dst,rdx
.endif
.endm
.macro arg1 src:vararg
.ifdef WIN64
    mov rcx,\src
.else
    mov rdi,\src
.endif
.endm
.macro arg2 src:vararg
.ifdef WIN64
    mov edx,\src
.else
    mov esi,\src
.endif
.endm
.macro arg3 src:vararg
.ifdef WIN64
    mov r8,\src
.else
    mov rdx,\src
.endif
.endm
.macro vector3 where
.ifdef WIN64
    lea r8,\where
.else
    lea rdx,\where
.endif
.endm
.macro pull dst, index, used
    .if \index>=REG_ARGS
        mov \dst,[rsp+\used+STACK_ARGS+(\index-REG_ARGS)*8]
    .elseif \index==0
        first \dst
    .else
.ifdef WIN64
    .if \index==1
        mov \dst,rdx
    .elseif \index==2
        mov \dst,r8
    .else
        mov \dst,r9
    .endif
.else
    .if \index==1
        mov \dst,rsi
    .elseif \index==2
        mov \dst,rdx
    .elseif \index==3
        mov \dst,rcx
    .elseif \index==4
        mov \dst,r8
    .else
        mov \dst,r9
    .endif
.endif
    .endif
.endm

.macro box_stack_note
.ifndef WIN64
    .section .note.GNU-stack,"",@progbits
.endif
.endm
