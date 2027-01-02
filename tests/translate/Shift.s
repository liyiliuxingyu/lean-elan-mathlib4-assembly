# SPDX-License-Identifier: Apache-2.0
# Independently run Mathlib.Algebra.Group.Translate's unmodified
# lp_mathlib_translate___redArg on exact small Lean Int values.
.include "boxed-abi.inc"
.set BOXED_ALLOW_FLUSH,1
.include "Console.inc"
.include "Numbers.inc"

.data
.Ldefaults:
    .long 3,13,5,2,-4,7,0,0,23170,-23170
.Lfirst: .asciz "a = "
.Lnext: .asciz ", x = "
.Lresult: .asciz ", (x-a)^2 = "
.Lminus: .asciz "-"
.Lnl: .asciz "\n"
.bss
.balign 8
.Lposition: .zero 8
.Lsubtractions: .zero 8
.Lsquares: .zero 8
.text
console_entry asm_translate_main

# Lean 4.39 uses lean_box((unsigned)n) for small signed Int on x86-64.
# Use 32-bit arithmetic after unboxing and zero-extend before tagging.
box_enter asm_int_sub
    first rax
    pull r10,1,0
    shr rax,1
    shr r10,1
    sub eax,r10d
    lea rax,[rax*2+1]
    inc qword ptr [rip+.Lsubtractions]
box_leave asm_int_sub

box_enter asm_int_square
    first rax
    shr rax,1
    imul eax,eax
    lea rax,[rax*2+1]
    inc qword ptr [rip+.Lsquares]
box_leave asm_int_square

box_enter asm_show_int,32,rbx
    first rbx
    mov ebx,ebx
    test ebx,ebx
    jns .Lpositive
    say .Lminus
    neg ebx
.Lpositive:
    number rbx
box_leave asm_show_int,32,rbx

# Incoming a and x are signed integers, not yet tagged. Populate only
# the field read by the tested function. This projection is private to
# this driver. It is never handed to a general AddCommGroup consumer.
box_enter asm_shift_pair,32,rbx,r12,r13,r14,r15
    first r12
    mov r12d,r12d
    second r13d
    lea eax,[r12+23170]
    cmp eax,46340
    ja .Lbad_range
    lea eax,[r13+23170]
    cmp eax,46340
    ja .Lbad_range
    arg1 0
    arg2 3
    arg3 0
    call lean_alloc_ctor
    mov r14,rax
    lea r10,[rip+asm_int_sub]
    arg1 r10
    arg2 2
    arg3 0
    call lean_alloc_closure
    mov [r14+24],rax
    lea r10,[rip+asm_int_square]
    arg1 r10
    arg2 1
    arg3 0
    call lean_alloc_closure
    # translate instance a f x. The order in the callbacks is Sub x a,
    # then f (x - a). Only this call provides the result we print.
.ifdef WIN64
    mov rcx,r14
    lea rdx,[r12*2+1]
    mov r8,rax
    lea r9,[r13*2+1]
.else
    mov rdi,r14
    lea rsi,[r12*2+1]
    mov rdx,rax
    lea rcx,[r13*2+1]
.endif
    call lp_mathlib_translate___redArg
    test al,1
    jz .Lbad_value
    shr rax,1
    mov r15,rax
    # Independent signed 64-bit check. With both arguments bounded by
    # 23170 in magnitude, the result fits signed 32 bits.
    movsxd rbx,r13d
    movsxd r10,r12d
    sub rbx,r10
    imul rbx,rbx
    cmp r15,rbx
    jne .Lbad_value
    inc qword ptr [rip+.Lposition]
    mov r10,[rip+.Lposition]
    cmp r10,[rip+.Lsubtractions]
    jne .Lbad_value
    cmp r10,[rip+.Lsquares]
    jne .Lbad_value
    lea r10,[r10+r10*2]
    cmp r10,[rip+asm_box_status+16]
    jne .Lbad_value
    cmp r10,[rip+asm_box_status+24]
    jne .Lbad_value
    mov r10,[rip+asm_box_status]
    or r10,[rip+asm_box_status+8]
    jnz .Lbad_value
    say .Lfirst
    arg1 r12
    call asm_show_int
    say .Lnext
    arg1 r13
    call asm_show_int
    say .Lresult
    number r15
    say .Lnl
    finish -1
    jmp .Lchecked
.Lbad_value:
    arg1 1
    call asm_box_fault
.Lbad_range:
    arg1 2
    call asm_box_fault
.Lchecked:
box_leave asm_shift_pair,32,r15,r14,r13,r12,rbx

box_enter asm_translate_main,32,rbx,r12,r13
    call asm_numbers_init
    call asm_read_int
    test edx,edx
    jz .Lexamples
.Lpair:
    cmp edx,1
    jne .Lusage
    mov ebx,eax
    call asm_read_int
    cmp edx,1
    jne .Lusage
    arg1 rbx
    arg2 eax
    call asm_shift_pair
    call asm_read_int
    test edx,edx
    jnz .Lpair
    jmp .Ldone
.Lexamples:
    lea r12,[rip+.Ldefaults]
    mov ebx,5
.Lexample:
    mov r13d,[r12]
    arg1 r13
    arg2 [r12+4]
    call asm_shift_pair
    add r12,8
    dec ebx
    jnz .Lexample
.Ldone:
    arg1 0
    call asm_box_fault
.Lusage:
    arg1 2
    call asm_box_fault
box_end asm_translate_main
box_stack_note
