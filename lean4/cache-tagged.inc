# SPDX-License-Identifier: Apache-2.0
# The second parameter is an element of a closed, previously checked
# data type D. R.{u} (A : Type u) (k : D) has one field of type A.
# The field can only be constructed at the actual parameters A and k.
.section .rodata
.macro tagged_head binder
    .byte \binder,IX_SORTTREE,BX_SUCC,BX_U,\binder,IX_RESULT
.endm
.Ltagged_type:
    tagged_head IX_PI
    .byte IX_SORTTREE,BX_SUCC,BX_U
.Ltagged_ctor:
    tagged_head IX_PI
    .byte IX_PI,1,IX_APP,IX_APP,IX_R,2,1
.macro tagged_cases binder
    tagged_head \binder
    .byte \binder,IX_PI,IX_APP,IX_APP,IX_R,1,0,IX_V
    .byte \binder,IX_PI,2,IX_APP,1,IX_APP,IX_APP,IX_APP,IX_C,3,2,0
.endm
.Ltagged_elim:
    tagged_cases IX_PI
    .byte IX_PI,IX_APP,IX_APP,IX_R,3,2,IX_APP,2,0
.Ltagged_rhs:
    tagged_cases IX_LAM
    .byte IX_LAM,3,IX_APP,1,0
.text

# This path is reached only after the two-parameter, single-universe,
# unindexed structure checks. Resolving D can fill the next family slot.
# Never publish the incomplete R. The ordinary commit path copies it out.
.Ltagged_try:
    cmp qword ptr [rip+.Lchecking_field],0
    jne .Lix_bad
    mov rsi,r12
    lea r12,[r13+XI_LOCAL]
    mov rdi,r12
    mov ecx,IX_BYTES/8
    rep movsq
    mov qword ptr [r12+IX_FORM],BX_TAGGED
    mov qword ptr [r12+IX_FIELDS],3
    mov rsi,[r13+XI_IND_CV]
    mov rsi,[rsi+24]
    lea rbx,[rip+.Ltagged_type]
    call .Lix_expr
    test rax,rax
    jz .Lix_bad
    jmp .Lix_insert_type
.Ltagged_check_ctor:
    lea rbx,[rip+.Ltagged_ctor]
    jmp .Lix_ctor_ready
.Ltagged_check_rule:
    lea rbx,[rip+.Ltagged_rhs]
    jmp .Lix_match_rule
.Ltagged_check_elim:
    lea rbx,[rip+.Ltagged_elim]
    jmp .Lix_match_elim
