# SPDX-License-Identifier: Apache-2.0
# Invalid API arguments. Each case must exit with its documented code.
.include "boxed-abi.inc"
.text
.ifdef WIN64
box_enter win_start,40
    call asm_invalid
    ud2
box_end win_start
.else
.globl _start
_start:
    call asm_invalid
    ud2
.endif

box_enter asm_invalid,40
    lea r10,[rip+asm_invalid]
    mov qword ptr [rsp+32],1
.if CASE==1
    arg1 0
    call asm_box_alloc
.elseif CASE==2
    arg1 524313
    call asm_box_alloc
.elseif CASE==3
    arg1 244
    arg2 1
    arg3 0
    call lean_alloc_ctor
.elseif CASE==4
    arg1 0
    arg2 256
    arg3 0
    call lean_alloc_ctor
.elseif CASE==5
    arg1 0
    arg2 0
    arg3 1024
    call lean_alloc_ctor
.elseif CASE==6
    arg1 0
    arg2 1
    arg3 0
    call lean_alloc_closure
.elseif CASE==7
    arg1 r10
    arg2 65536
    arg3 1
    call lean_alloc_closure
.elseif CASE==8
    arg1 r10
    arg2 1
    arg3 1
    call lean_alloc_closure
.elseif CASE==9
    arg1 r10
    arg2 33
    vector3 [rsp+32]
    call asm_box_invoke
.elseif CASE==10
    arg1 1
    arg2 16
    vector3 [rsp+32]
    call lean_apply_m
.elseif CASE==11
    arg1 1
    arg2 0
    vector3 [rsp+32]
    call lean_apply_n
.elseif CASE==12
    arg1 1
    arg2 1
    arg3 0
    call lean_apply_n
.elseif CASE==13
    arg1 0
    arg2 1
    vector3 [rsp+32]
    call lean_apply_n
.elseif CASE==14
    arg1 0
    arg2 0
    arg3 0
    call lean_alloc_ctor
    arg1 rax
    arg2 1
    vector3 [rsp+32]
    call lean_apply_n
.elseif CASE==15
    arg1 0
    arg2 0
    arg3 0
    call lean_alloc_ctor
    mov byte ptr [rax+7],246
    arg1 rax
    call lean_dec
.else
    .error "unknown case"
.endif
    arg1 1
    call asm_box_fault
    ud2
box_end asm_invalid
box_stack_note
