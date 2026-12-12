# SPDX-License-Identifier: Apache-2.0
# Definitional reductions on already typed Eq and Iff endpoints only.
# A closure may outlive the computation of its head (e.g. a duplicated
# lambda parameter). Copy a suspended application before consuming its link.
.Lactivate21:
    mov rsi, [rbp+D20_KEY]
    test rsi, rsi
    jz .Lhead_loop20
    cmp rsi, 1
    jne .Lextra_arg21
    mov rdx, [rbp+D20_EXPR]
    jmp .Lsave_key20
.Lextra_arg21:
    cmp r15, rbx
    jae .Lhead_fail20
    mov rdi, r15
    mov ecx, D20_CELL/8
    rep movsq
    mov rcx, [rbp+D20_NEXT]
    mov [r15+D20_NEXT], rcx
    mov [rbp+D20_NEXT], r15
    add r15, D20_CELL
    jmp .Lhead_loop20

# Function eta: compare the body to the other side at the same fresh
# argument. Neither raw binder names nor cached occurrence bits are used.
.Leta_mismatch21:
    cmp al, 6
    jne .Leta_right21
.Leta_left21:
    cmp byte ptr [rdi+7], 6
    jne .Lcompare_no20
    lea rdi, [rsp+D20_A]
    lea rsi, [rsp+D20_B]
    jmp .Leta_apply21
.Leta_right21:
    cmp byte ptr [rdx+7], 6
    jne .Lcompare_no20
    lea rdi, [rsp+D20_B]
    lea rsi, [rsp+D20_A]
.Leta_apply21:
    sub dword ptr [rsp+D20_DEPTH], 1
    js .Lcompare_no20
    lea rax, [r15+2*D20_CELL]
    cmp rax, rbx
    ja .Lcompare_no20
    mov [r15+D20_EXPR], r15
    mov qword ptr [r15+D20_ENV], 0
    mov qword ptr [r15+D20_KEY], 1
    mov rcx, [rdi+D20_ENV]
    mov [r15+D20_NEXT], rcx
    mov [rdi+D20_ENV], r15
    mov rcx, [rdi+D20_EXPR]
    mov rcx, [rcx+24]                    # lambda body
    mov [rdi+D20_EXPR], rcx
    mov qword ptr [rdi+D20_KEY], 0
    mov [r15+D20_CELL+D20_EXPR], r15
    mov qword ptr [r15+D20_CELL+D20_ENV], 0
    mov qword ptr [r15+D20_CELL+D20_KEY], 1
    mov qword ptr [r15+D20_CELL+D20_NEXT], 0
    mov rcx, rsi
.Leta_find_tail21:
    mov rdx, [rcx+D20_NEXT]
    test rdx, rdx
    jz .Leta_append21
    mov rcx, rdx
    jmp .Leta_find_tail21
.Leta_append21:
    add r15, D20_CELL
    mov [rcx+D20_NEXT], r15
    add r15, D20_CELL
    mov [rsp+D20_DEPTH+8], rsi
    call .Lhead20
    test eax, eax
    jz .Lcompare_no20
    mov rdi, [rsp+D20_DEPTH+8]
    mov rax, [rdi+D20_EXPR]
    test rax, rax
    jz .Lheads_ready21                   # already neutral
    sub rax, [r12+VIEW_MAPPING]
    add rax, [r12+VIEW_BASE]
    mov [rdi+D20_EXPR], rax
    call .Lresume21
    test eax, eax
    jnz .Lheads_ready21
    jmp .Lcompare_no20

# Each record names a pinned Init head, universe count, minimum arity,
# then either a delta operation or a constructor and field number.
.equ ID21, 1
.equ CONST21, 2
.equ COMP21, 3
.equ FLIP21, 4
.equ PROJ21, 5
.pushsection .rodata
.macro reduce21 head, levels, args, op, ctor="", fields=0, index=0
    .long 1f - .Lreductions21, 2f - .Lreductions21
    .byte \levels, \args, \op, \fields, \index, 0, 0, 0
    .pushsection .rodata.reductions21,"a",@progbits
1:  .asciz "\head"
2:  .asciz "\ctor"
    .popsection
.endm
.balign 4
.Lreductions21:
    reduce21 id,             1, 2, ID21
    reduce21 Function.const, 2, 4, CONST21
    reduce21 Function.comp,  3, 6, COMP21
    reduce21 flip,           3, 6, FLIP21
    reduce21 Prod.fst,       2, 3, PROJ21, Prod.mk,    4, 2
    reduce21 Prod.snd,       2, 3, PROJ21, Prod.mk,    4, 3
    reduce21 PProd.fst,      2, 3, PROJ21, PProd.mk,   4, 2
    reduce21 PProd.snd,      2, 3, PROJ21, PProd.mk,   4, 3
    reduce21 Sigma.fst,      2, 3, PROJ21, Sigma.mk,   4, 2
    reduce21 Sigma.snd,      2, 3, PROJ21, Sigma.mk,   4, 3
    reduce21 PSigma.fst,     2, 3, PROJ21, PSigma.mk,  4, 2
    reduce21 PSigma.snd,     2, 3, PROJ21, PSigma.mk,  4, 3
    reduce21 Subtype.val,    1, 3, PROJ21, Subtype.mk, 4, 2
    reduce21 Subtype.property,1,3, PROJ21, Subtype.mk, 4, 3
    reduce21 PLift.down,     1, 2, PROJ21, PLift.up,   2, 1
    reduce21 ULift.down,     2, 2, PROJ21, ULift.up,   2, 1
    reduce21 And.left,       0, 3, PROJ21, And.intro,  4, 2
    reduce21 And.right,      0, 3, PROJ21, And.intro,  4, 3
.Lreductions_end21:
.purgem reduce21
.popsection

# Only the actual canonical component spelling is compared. Callers may
# encounter long user names; leave those opaque.
.Lconstant_head21:
    cmp qword ptr [rbp+D20_NEXT], 0
    je .Lhead_ready20
    sub rsp, 144
    mov [rsp+32], rax                    # original mapped constant
    mov rsi, [rax+8]
    mov rdi, r12
    mov rdx, rsp
    mov ecx, 32
    call mathlib_olean_name_format
    test eax, eax
    js .Lopaque21
    lea r8, [rip+.Lreductions21]
    mov r9, r8
.Lfind_rule21:
    movsxd rsi, dword ptr [r9]
    add rsi, r8
    mov rdi, rsp
    call .Lsame_name
    je .Lrule21
    add r9, 16
    lea rax, [rip+.Lreductions_end21]
    cmp r9, rax
    jb .Lfind_rule21
.Lopaque21:
    mov rax, [rsp+32]
    add rsp, 144
    jmp .Lhead_ready20
.Lrule21:
    mov [rsp+40], r9
    mov rax, [rsp+32]
    mov rsi, [rax+16]
    movzx ecx, byte ptr [r9+8]
.Llevel21:
    test ecx, ecx
    jz .Lend_levels21
    mov [rsp+48], ecx
    mov rdi, r12
    mov edx, 24
    call mathlib_olean_object
    test rax, rax
    jz .Lbad_delta21
    cmp dword ptr [rax+4], 0x01020018
    jne .Lbad_delta21
    mov rsi, [rax+16]
    mov ecx, [rsp+48]
    dec ecx
    jmp .Llevel21
.Lend_levels21:
    cmp rsi, 1
    jne .Lbad_delta21
    mov r9, [rsp+40]
    movzx ecx, byte ptr [r9+9]
    mov rax, [rbp+D20_NEXT]
    xor edx, edx
.Larguments21:
    test rax, rax
    jz .Lopaque21                        # not fully applied
    mov [rsp+56+rdx*8], rax
    mov rax, [rax+D20_NEXT]
    inc edx
    cmp edx, ecx
    jb .Larguments21
    mov [rsp+104], rax                   # any further arguments
    movzx edx, byte ptr [r9+10]
    cmp edx, PROJ21
    je .Lproject21
    mov rcx, [rsp+64]
    cmp edx, ID21
    je .Lreduce_to21
    mov rcx, [rsp+72]
    cmp edx, CONST21
    je .Lreduce_to21
    mov rcx, [rsp+80]                    # f
    mov r8, [rsp+88]                     # g or y
    mov r9, [rsp+96]                     # x
    cmp edx, FLIP21
    je .Lflip21
    # f (g x). An already suspended g requires a second suspension;
    # conservatively keep the composition opaque in that case.
    cmp qword ptr [r8+D20_KEY], 0
    jne .Lopaque21
    mov [r8+D20_KEY], r9
    mov [r8+D20_NEXT], rax
    mov [rsp+104], r8
    jmp .Lreduce_to21
.Lflip21:
    mov [r8+D20_NEXT], rax
    mov [r9+D20_NEXT], r8
    mov [rsp+104], r9
    jmp .Lreduce_to21
.Lproject21:
    # Reduce the major premise under its own environment. The field may
    # itself be an applied function with pending arguments from the caller.
    mov rax, [rsp+48+rcx*8]
    mov rsi, rax
    lea rdi, [rsp+112]
    mov ecx, D20_CELL/8
    rep movsq
    lea rdi, [rsp+112]
    call .Lhead20
    test eax, eax
    jz .Lbad_delta21
    mov rax, [rsp+112+D20_EXPR]
    test rax, rax
    jz .Lopaque21
    cmp byte ptr [rax+7], 4
    jne .Lopaque21
    mov rcx, [rsp+32]
    mov rcx, [rcx+16]
    cmp [rax+16], rcx                    # identical universe arguments
    jne .Lopaque21
    mov rsi, [rax+8]
    mov rdi, r12
    mov rdx, rsp
    mov ecx, 32
    call mathlib_olean_name_format
    test eax, eax
    js .Lopaque21
    mov r9, [rsp+40]
    movsxd rsi, dword ptr [r9+4]
    lea rdi, [rip+.Lreductions21]
    add rsi, rdi
    mov rdi, rsp
    call .Lsame_name
    jne .Lopaque21
    movzx edx, byte ptr [r9+11]
    movzx esi, byte ptr [r9+12]
    mov rax, [rsp+112+D20_NEXT]
    xor edi, edi
.Lfield21:
    test rax, rax
    jz .Lopaque21
    cmp edi, esi
    cmove rcx, rax
    mov rax, [rax+D20_NEXT]
    inc edi
    cmp edi, edx
    jb .Lfield21
    test rax, rax
    jnz .Lopaque21
.Lreduce_to21:
    mov rax, [rsp+104]
    mov [rbp+D20_NEXT], rax
    add rsp, 144
    jmp .Lbound20
.Lbad_delta21:
    add rsp, 144
    jmp .Lhead_fail20
