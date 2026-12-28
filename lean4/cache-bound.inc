# SPDX-License-Identifier: Apache-2.0
# R : D -> Type. One constructor at n : D with fields x : D, h : F x n.
# D is a checked closed type. F can be an application, such as a comparison
# projection specialised to D and its instance. Never infer F from a label.
.section .rodata
.Lbound_type:
    .byte IX_PI,IX_DATA,IX_TYPE0
.Lbound_ctor:
    .byte IX_PI,IX_DATA,IX_PI,IX_DATA
    .byte IX_PI,IX_APP,IX_APP,IX_BOUND_TEST,0,1, IX_APP,IX_BRANCH,2
.macro bound_cases binder
    .byte \binder,IX_DATA
    .byte \binder,IX_PI,IX_APP,IX_BRANCH,0,IX_V
    .byte \binder,IX_PI,IX_DATA,IX_PI,IX_APP,IX_APP,IX_BOUND_TEST,0,2
    .byte IX_APP,2,IX_APP,IX_APP,IX_APP,IX_FIRST,3,1,0
.endm
.Lbound_elim:
    bound_cases IX_PI
    .byte IX_PI,IX_APP,IX_BRANCH,2,IX_APP,2,0
.Lbound_rhs:
    bound_cases IX_LAM
    .byte IX_LAM,IX_DATA,IX_LAM,IX_APP,IX_APP,IX_BOUND_TEST,0,3,IX_APP,IX_APP,2,1,0

.bss
.balign 8
.Lchecking_relation: .skip 8
.text
# Entered from .Lix_expr with the same 40-byte frame. Only the constructor
# can establish the binding. Require the identical serialized expression
# in each later occurrence, within this one module view. A second copy is
# conservatively unsupported. The stored kernel expression is independent
# of the file and stays alive as part of the checked constructor type.
.Lbound_test:
    mov rdi,[r12+BR_PRED]
    test rdi,rdi
    jz .Lbound_bind
    cmp [r12+BR_PRED_NAME],rsi
    jne .Lix_expr_fail
    jmp .Lix_retain
.Lbound_bind:
    lea rdi,[r13+XI_LOCAL]
    cmp r12,rdi
    jne .Lix_expr_fail
    cmp qword ptr [r12+BR_DATA],0
    je .Lix_expr_fail
    cmp qword ptr [rip+.Lchecking_relation],0
    jne .Lix_expr_fail
    mov [r12+BR_PRED_NAME],rsi
    mov ecx,6
    call .Lbound_closed
    test eax,eax
    jz .Lix_expr_fail
    mov rdi,[r12+BR_PRED_NAME]
    mov esi,128
    mov qword ptr [rip+.Lchecking_relation],1
    call .Lexpression
    mov qword ptr [rip+.Lchecking_relation],0
    test rax,rax
    jz .Lix_expr_fail
    mov [rsp+16],rax
    # .Ldc_check checks the closed candidate in an empty local context.
    # Two identical domains are required. The result must be Prop.
    mov dword ptr [rsp+8],IX_PRED
    mov edi,1
    call lean_expr_mk_sort
    .rept 2
        mov [rsp],rax
        mov rdi,[r12+BR_DATA]
        call lean_inc
        mov rsi,[r12+BR_DATA]
        mov rdx,[rsp]
        mov edi,1
        xor ecx,ecx
        call lean_expr_mk_forall
    .endr
    jmp .Ldc_check

# The enclosing declaration has no universe parameters. Even when called
# from the eliminator (which has a motive level), never let that level
# escape into F. Accept a small tree of applications to constants only.
# Each leaf has either no levels, one zero or one successor of zero.
# .Lexpression then checks the actual names, contexts and dependencies.
.Lbound_closed:
    test ecx,ecx
    jz .Lix_null
    sub rsp,24
    dec ecx
    mov [rsp+8],ecx
    mov rdi,r14
    mov edx,32
    call mathlib_olean_object
    test rax,rax
    jz .Lbound_done
    cmp dword ptr [rax+4],0x04020020
    je .Lbound_const
    cmp dword ptr [rax+4],0x05020020
    jne .Lbound_bad
    mov rsi,[rax+8]
    mov rax,[rax+16]
    mov [rsp],rax
    mov ecx,[rsp+8]
    call .Lbound_closed
    test eax,eax
    jz .Lbound_bad
    mov ecx,[rsp+8]
    mov rsi,[rsp]
    add rsp,24
    jmp .Lbound_closed
.Lbound_const:
    mov rsi,[rax+16]
    cmp rsi,1
    je .Lbound_good
    mov rdi,r14
    mov edx,24
    call mathlib_olean_object
    test rax,rax
    jz .Lbound_done
    cmp dword ptr [rax+4],0x01020018
    jne .Lbound_bad
    cmp qword ptr [rax+16],1
    jne .Lbound_bad
    mov rsi,[rax+8]
    cmp rsi,1
    je .Lbound_good
    mov rdi,r14
    mov edx,24
    call mathlib_olean_object
    test rax,rax
    jz .Lbound_done
    cmp dword ptr [rax+4],0x01010018
    jne .Lbound_bad
    cmp qword ptr [rax+8],1
    jne .Lbound_bad
.Lbound_good:
    mov eax,1
    jmp .Lbound_done
.Lbound_bad:
    xor eax,eax
.Lbound_done:
    add rsp,24
    ret
