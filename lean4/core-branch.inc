# SPDX-License-Identifier: Apache-2.0
# RDX = eliminator applied to the motive and all alternatives (and
# parameters if present). RSI = major premise. RCX = exact rule entry.
# Only the proof-erased v5 Prop eliminator lacks rules and stays neutral.
.Lbranch_reduce:
    sub rsp,40
    mov [rsp],rdx
    mov [rsp+8],rcx
    mov rdi,rsi
    call .Lwhnf
    test rax,rax
    jz .Lbr_reduce_done
    mov [rsp+16],rax
    mov rdx,[rsp]
    mov rcx,[rsp+8]
    mov r8,[rcx+J_FAMILY]
    mov qword ptr [rsp+24],0
    cmp qword ptr [rcx+J_KIND],J_VARIANT
    je .Lvx_reduce
    cmp qword ptr [r8+BR_SHAPE],BR_ENUM
    je .Lbr_three
    cmp qword ptr [r8+BR_SHAPE],BR_PAYLOAD
    je .Lbr_payload
    cmp qword ptr [r8+BR_SHAPE],BR_ORDER
    je .Lle_reduce
    cmp qword ptr [r8+BR_RECURSIVE],1
    je .Lpe_reduce
    cmp qword ptr [rcx+J_ARITY],4
    je .Lbr_choose
    # A constructor carries one field after one or two parameters.
    cmp qword ptr [rcx+J_ARITY],5
    je .Lbr_field
    cmp qword ptr [rcx+J_ARITY],6
    jne .Lbr_neutral
.Lbr_field:
    cmp byte ptr [rax+7],5
    jne .Lbr_neutral
    mov rcx,[rax+16]
    mov [rsp+24],rcx
    mov rax,[rax+8]
    cmp qword ptr [r8+BR_PARAMS],3
    je .Lbr_last_param
    cmp byte ptr [rax+7],5
    jne .Lbr_neutral
    mov rax,[rax+8]
.Lbr_last_param:
    cmp byte ptr [rax+7],5
    jne .Lbr_neutral
    mov rax,[rax+8]
    jmp .Lbr_choose
.Lbr_three:
    # rdx = rec M left middle right. Drop the last minor if either
    # of the first two constructors is selected.
    cmp rax,[r8+BR_THIRD]
    je .Lbr_take
    mov rdx,[rdx+8]
    jmp .Lbr_choose
.Lbr_payload:
    # Only the field follows the constructor. Keep the major alive
    # until the selected minor has acquired its own field reference.
    cmp byte ptr [rax+7],5
    jne .Lbr_neutral
    mov rcx,[rax+16]
    mov [rsp+24],rcx
    mov rax,[rax+8]
.Lbr_choose:
    cmp rax,[r8+BR_LEFT]
    jne .Lbr_second
    mov rdx,[rdx+8]
    jmp .Lbr_take
.Lbr_second:
    cmp rax,[r8+BR_RIGHT]
    jne .Lbr_neutral
.Lbr_take:
    mov rdi,[rdx+16]
    mov [rsp],rdi
    call lean_inc
    mov rdi,[rsp+24]
    test rdi,rdi
    jz .Lbr_release_major
    call lean_inc
    mov rdi,[rsp]
    mov rsi,[rsp+24]
    call lean_expr_mk_app
    mov [rsp],rax
    jmp .Lbr_release_major
.Lbr_neutral:
    mov qword ptr [rsp],0
.Lbr_release_major:
    mov rdi,[rsp+16]
    call lean_dec
    mov rax,[rsp]
.Lbr_reduce_done:
    add rsp,40
    ret
