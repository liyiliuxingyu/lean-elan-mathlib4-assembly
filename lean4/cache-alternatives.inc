# SPDX-License-Identifier: Apache-2.0
# Two additional, parameterless data schemas. Match every constructor and
# its complete dependent rule before permitting iota reduction.
.section .rodata
.macro three_cases binder
    br_bit_cases \binder
    .byte \binder,IX_APP,2,IX_THIRD
.endm
.Lthree_type:
    three_cases IX_PI
    .byte IX_PI,IX_BRANCH,IX_APP,4,0
.Lthree_0:
    three_cases IX_LAM
    .byte 2
.Lthree_1:
    three_cases IX_LAM
    .byte 1
.Lthree_2:
    three_cases IX_LAM
    .byte 0

# C : Type, l r : T -> C. Both fields have the same closed external
# type T, first checked during the constructor of l. No recursive field.
.Lpayload_ctor:
    .byte IX_PI,IX_DATA,IX_BRANCH
.macro payload_cases binder
    .byte \binder,IX_PI,IX_BRANCH,IX_V
    .byte \binder,IX_PI,IX_DATA,IX_APP,1,IX_APP,IX_FIRST,0
    .byte \binder,IX_PI,IX_DATA,IX_APP,2,IX_APP,IX_SECOND,0
.endm
.Lpayload_elim:
    payload_cases IX_PI
    .byte IX_PI,IX_BRANCH,IX_APP,3,0
.Lpayload_left:
    payload_cases IX_LAM
    .byte IX_LAM,IX_DATA,IX_APP,2,0
.Lpayload_right:
    payload_cases IX_LAM
    .byte IX_LAM,IX_DATA,IX_APP,1,0
.text

# Exactly three different pointer-valued elements. Return in rax, rdx, rcx.
.Lthree_list:
    sub rsp,8
    mov rdi,r14
    mov edx,24
    call mathlib_olean_object
    test rax,rax
    jz .Lbr_pair_bad
    cmp dword ptr [rax+4],0x01020018
    jne .Lbr_pair_bad
    mov rcx,[rax+8]
    test rcx,rcx
    jz .Lbr_pair_bad
    test cl,1
    jnz .Lbr_pair_bad
    mov [rsp],rcx
    mov rsi,[rax+16]
    call .Lbr_pair
    test rax,rax
    jz .Lbr_pair_bad
    mov rcx,rdx
    mov rdx,rax
    mov rax,[rsp]
    cmp rax,rdx
    je .Lbr_pair_bad
    cmp rax,rcx
    je .Lbr_pair_bad
    add rsp,8
    ret

.Lthree_try:
    cmp qword ptr [r12+BR_PARAMS],1
    jne .Lix_bad
    cmp qword ptr [r12+BR_RECURSIVE],0
    jne .Lix_bad
    mov rax,[r13+XI_IND]
    mov rsi,[rax+40]
    call .Lthree_list
    test rax,rax
    jz .Lix_bad
    mov [r12+BR_THIRD_NAME],rcx
    mov qword ptr [r12+BR_SHAPE],BR_ENUM
    jmp .Lbr_named
.Lthree_ctor:
    br_constructor_info 2
    cmp qword ptr [rax+40],1
    jne .Lix_bad
    lea rbx,[rip+.Lbr_bit_ctor]
    br_publish BR_THIRD
    jmp .Lbr_commit

.macro three_rule index
    br_rule_header \index
    cmp qword ptr [rax+16],1
    jne .Lix_bad
    lea rbx,[rip+.Lthree_\index]
    call .Lix_expr
    test rax,rax
    jz .Lix_bad
    mov rdi,rax
    call lean_dec
.endm

.Lthree_elim:
    cmp qword ptr [rbx+48],7
    jne .Lix_bad
    mov rsi,[rbx+56]
    call .Lthree_list
    test rax,rax
    jz .Lix_bad
    mov [r13+XI_IND],rdx
    mov [r13+XI_IND_CV],rcx
    mov rsi,rax
    three_rule 0
    mov rsi,[r13+XI_IND]
    three_rule 1
    mov rsi,[r13+XI_IND_CV]
    three_rule 2
    mov rax,[r13+XI_CV]
    mov rsi,[rax+24]
    lea rbx,[rip+.Lthree_type]
    jmp .Lix_match_elim
