# SPDX-License-Identifier: Apache-2.0
# R (A : Type u) (B : Type v) (C : Type w) with one field A -> B -> C.
# The third parameter can be marked with a transparent identity. Inspect
# the actual type and definition of the marker at the required level.
# The concrete levels may coincide. The formal parameters must be distinct.
.section .rodata
.macro het_head binder,marked
    .byte \binder,IX_SORTTREE,BX_SUCC,BX_U
    .byte \binder,IX_SORTTREE,BX_SUCC,BX_W
    .byte \binder
    .if \marked
        .byte IX_APP,IX_IDENTITY,BX_SUCC,BX_SUCC,BX_X
    .endif
    .byte IX_SORTTREE,BX_SUCC,BX_X
.endm

# Under d intervening binders, A starts at #(d+2). Entering each
# arrow pushes B and then C to the same de Bruijn index.
.macro het_field d
    .byte IX_PI,\d+2,IX_PI,\d+2,\d+2
.endm
.macro het_templates label,marked
.Lhet_\label\()_type:
    het_head IX_PI,\marked
    .byte IX_SORTTREE,BX_MAX,BX_MAX,BX_SUCC,BX_U,BX_SUCC,BX_W,BX_SUCC,BX_X
.Lhet_\label\()_ctor:
    het_head IX_PI,\marked
    .byte IX_PI
    het_field 0
    .byte IX_APP,IX_APP,IX_APP,IX_R,3,2,1
.endm
het_templates plain,0
het_templates marked,1

# Motive and minor are unannotated in the saved eliminator and its rule.
.macro het_cases binder
    het_head \binder,0
    .byte \binder,IX_PI,IX_APP,IX_APP,IX_APP,IX_R,2,1,0,IX_V
    .byte \binder,IX_PI
    het_field 1
    .byte IX_APP,1,IX_APP,IX_APP,IX_APP,IX_APP,IX_C,4,3,2,0
.endm
.Lhet_elim_type:
    het_cases IX_PI
    .byte IX_PI,IX_APP,IX_APP,IX_APP,IX_R,4,3,2,IX_APP,2,0
.Lhet_rhs:
    het_cases IX_LAM
    .byte IX_LAM
    het_field 2
    .byte IX_APP,1,0
.text

.Lhet_dimensions:
    cmp rax,7                          # three parameters, no indices
    jne .Lix_bad
    mov rdx,[r13+XI_X]
    mov [r12+IX_LEVEL3],rdx
    mov qword ptr [r12+IX_FIELDS],3    # one constructor field
    jmp .Lix_indices

# The existing pair reader validates the exact two-element tail. Keep
# the first label separate. Compare all three with the optional motive.
.Lhet_params:
    sub rsp,24
    mov rdi,r14
    mov edx,24
    call mathlib_olean_object
    test rax,rax
    jz .Lbx_bad_params
    cmp dword ptr [rax+4],0x01020018
    jne .Lbx_bad_params
    mov rcx,[rax+16]
    mov [rsp],rcx
    mov rsi,[rax+8]
    call .Lix_name
    test rax,rax
    jz .Lbx_bad_params
    cmp rax,[r13+XI_VLABEL]
    je .Lbx_bad_params
    mov [rsp+8],rax
    mov rsi,[rsp]
    call .Lbx_pair_params
    test rax,rax
    jz .Lbx_bad_params
    cmp rax,[rsp+8]
    je .Lbx_bad_params
    cmp rax,[r13+XI_VLABEL]
    je .Lbx_bad_params
    mov rcx,[r13+XI_WLABEL]
    cmp rcx,[rsp+8]
    je .Lbx_bad_params
    mov [r13+XI_XLABEL],rcx
    mov [r13+XI_WLABEL],rax
    mov rax,[rsp+8]
    add rsp,24
    ret

# .Lbx_levels checked the first level. Consume exactly two more.
.Lhet_tail:
    ix_node 1,2,24
    mov rcx,[rax+16]
    mov [rsp+16],rcx
    mov rsi,[rax+8]
    ix_node 4,1,24
    mov rcx,[r13+XI_WLABEL]
    cmp [rax+8],rcx
    jne .Lix_expr_fail
    mov rsi,[rsp+16]
    call .Lsingleton_ptr
    test rax,rax
    jz .Lix_expr_fail
    mov rsi,rax
    ix_node 4,1,24
    mov rcx,[r13+XI_XLABEL]
    cmp [rax+8],rcx
    jne .Lix_expr_fail
    jmp .Lix_family_key

.Lhet_type:
    mov qword ptr [r12+IX_FORM],BX_HET
    lea rbx,[rip+.Lhet_plain_type]
    call .Lix_expr
    test rax,rax
    jnz .Lix_insert_type
    mov rsi,[r13+XI_IND_CV]
    mov rsi,[rsi+24]
    mov qword ptr [r12+IX_FORM],BX_HET_OUT
    lea rbx,[rip+.Lhet_marked_type]
    call .Lix_expr
    test rax,rax
    jz .Lix_bad
    jmp .Lix_insert_type

.Lhet_ctor:
    lea rbx,[rip+.Lhet_plain_ctor]
    cmp qword ptr [r12+IX_FORM],BX_HET
    je 1f
    cmp qword ptr [r12+IX_FORM],BX_HET_OUT
    jne .Lix_bad
    lea rbx,[rip+.Lhet_marked_ctor]
1:  call .Lix_expr
    test rax,rax
    jz .Lix_bad
    mov rcx,[rax+24]                   # pass the three checked parameters
    mov rcx,[rcx+24]
    mov rcx,[rcx+24]
    mov rcx,[rcx+16]
    mov [r12+IX_DOMAIN],rcx
    jmp .Lix_insert_ctor

.Lhet_rec:
    cmp qword ptr [rbp+NARGS],4
    jne .Lix_bad
    mov qword ptr [r13+XI_KIND],J_PRODUCT
    mov qword ptr [r13+XI_ARITY],6       # A B C motive minor major
    jmp .Lix_intern
.Lhet_rule:
    lea rbx,[rip+.Lhet_rhs]
    jmp .Lix_match_rule
.Lhet_elim:
    lea rbx,[rip+.Lhet_elim_type]
    jmp .Lix_match_elim
