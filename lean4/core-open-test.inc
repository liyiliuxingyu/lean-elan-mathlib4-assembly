# SPDX-License-Identifier: Apache-2.0
# An indirect dependency. Compare these two sets of binder types:
#   (A : Prop) (P : (A -> A -> A) -> Prop) (x : P first) (f : P second -> Prop)
#   (A : Type) (P : (A -> A -> A) -> Prop) (x : P first) (f : P second -> Prop)
# Here first and second are the two projections written as lambdas. The
# body (f x) refers directly only to f and x. Their two domains and the
# type of P are identical objects. A decides whether the projections
# agree by proof irrelevance. A key with just the first three domains
# would accept the second occurrence of this ill-typed application.
.macro ot_var n
    mov edi,2*(\n)+1
    call lean_expr_mk_bvar
.endm
.macro ot_prop
    mov edi,1
    call lean_expr_mk_sort
.endm
.macro ot_bind kind,domain,body
    mov rsi,[rsp+\domain]
    mov rdx,[rsp+\body]
    mov edi,1
    xor ecx,ecx
    call lean_expr_mk_\kind
.endm
# RAX is the body. Take a new reference to the saved domain.
.macro ot_wrap kind,slot
    mov [rsp+88],rax
    mov rdi,[rsp+\slot]
    call lean_inc
    ot_bind \kind,\slot,88
.endm
.macro ot_projection skip,result
    ot_var \result
    mov [rsp+88],rax
    ot_var \skip+2
    mov [rsp+96],rax
    ot_bind lambda,96,88
    mov [rsp+88],rax
    ot_var \skip+1
    mov [rsp+96],rax
    ot_bind lambda,96,88
    mov [rsp+88],rax
    ot_var \skip
    mov rdi,rax
    mov rsi,[rsp+88]
    call lean_expr_mk_app
.endm
.Lprefix_case:
    sub rsp,104
    ot_prop
    mov [rsp],rax
    mov edi,1
    call lean_level_mk_succ
    mov rdi,rax
    call lean_expr_mk_sort
    mov [rsp+8],rax
    # (A -> A -> A) -> Prop
    ot_var 2
    mov [rsp+88],rax
    ot_var 1
    mov [rsp+96],rax
    ot_bind forall,96,88
    mov [rsp+88],rax
    ot_var 0
    mov [rsp+96],rax
    ot_bind forall,96,88
    mov [rsp+96],rax
    ot_prop
    mov [rsp+88],rax
    ot_bind forall,96,88
    mov [rsp+16],rax
    ot_projection 0,1
    mov [rsp+24],rax
    ot_projection 1,0
    mov [rsp+96],rax
    ot_prop
    mov [rsp+88],rax
    ot_bind forall,96,88
    mov [rsp+32],rax
    ot_var 1
    mov [rsp+88],rax
    ot_var 0
    mov rdi,rax
    mov rsi,[rsp+88]
    call lean_expr_mk_app
    mov [rsp+40],rax
    .irp top,0,8
        mov rdi,[rsp+40]
        call lean_inc
        mov rax,[rsp+40]
        ot_wrap lambda,32
        ot_wrap lambda,24
        ot_wrap lambda,16
        ot_wrap lambda,\top
        mov [rsp+48+\top],rax
        ot_prop
        ot_wrap forall,32
        ot_wrap forall,24
        ot_wrap forall,16
        ot_wrap forall,\top
        mov [rsp+64+\top],rax
    .endr
    .irp off,0,8,16,24,32,40
        mov rdi,[rsp+\off]
        call lean_dec
    .endr
    # Verify the positive occurrence, independently of the compound test.
    mov rdi,[rsp+48]
    mov rsi,[rsp+64]
    call asm_core_check
    cmp eax,1
    jne .Lfail
    mov rdi,[rsp+56]
    mov rsi,[rsp+72]
    call asm_core_check
    test eax,eax
    jnz .Lfail
    mov rdi,[rsp+48]
    mov rsi,[rsp+56]
    mov rdx,[rsp+64]
    mov rcx,[rsp+72]
    call .Lapply_checked
    test eax,eax
    jnz .Lfail
    call asm_live_objects
    test rax,rax
    jnz .Lfail
    add rsp,104
    ret
.purgem ot_var
.purgem ot_prop
.purgem ot_bind
.purgem ot_wrap
.purgem ot_projection
