# SPDX-License-Identifier: Apache-2.0
# Exact one- and two-level record schemas. An accepted family is identified
# by the entire telescope and its universe expression, never by its spelling.
# PLift and ULift have one parameter and one independent field. Products
# have two of each. For dependent pairs the second parameter is a family
# over the first, and field 1 has type B x. Each universe must name the
# corresponding formal, even if the two actual levels coincide.
.equ BX_ZERO,0
.equ BX_U,1
.equ BX_W,2
.equ BX_SUCC,3
.equ BX_MAX,4
.ifdef CACHE_V5
.equ BX_X,5
.endif

.section .rodata
.macro bx_head form,binder
    .if \form == BX_PLIFT
        .byte \binder,IX_U
    .elseif \form == BX_ULIFT
        .byte \binder,IX_SORTTREE,BX_SUCC,BX_W
    .elseif \form == BX_PULIFT
        .byte \binder,IX_SORTTREE,BX_W
    .elseif \form == BX_SUBTYPE
        .byte \binder,IX_U,\binder,IX_PI,0,IX_P
    .elseif \form == BX_SIGMA
        .byte \binder,IX_SORTTREE,BX_SUCC,BX_U
        .byte \binder,IX_PI,0,IX_SORTTREE,BX_SUCC,BX_W
    .elseif \form == BX_PSIGMA
        .byte \binder,IX_U,\binder,IX_PI,0,IX_SORTTREE,BX_W
    .elseif \form == BX_PROD
        .byte \binder,IX_SORTTREE,BX_SUCC,BX_U
        .byte \binder,IX_SORTTREE,BX_SUCC,BX_W
    .else
        .byte \binder,IX_U,\binder,IX_SORTTREE,BX_W
    .endif
.endm

.macro bx_motive form,binder
    bx_head \form,\binder
    .if \form < BX_PROD
        .byte \binder,IX_PI,IX_APP,IX_R,0,IX_V
        .byte \binder,IX_PI,1,IX_APP,1,IX_APP,IX_APP,IX_C,2,0
    .else
        .byte \binder,IX_PI,IX_APP,IX_APP,IX_R,1,0,IX_V
        .if \form >= BX_SIGMA
            .byte \binder,IX_PI,2,IX_PI,IX_APP,2,0,IX_APP,2
        .else
            .byte \binder,IX_PI,2,IX_PI,2,IX_APP,2
        .endif
        .byte IX_APP,IX_APP,IX_APP,IX_APP,IX_C,4,3,1,0
    .endif
.endm

.macro bx_templates name,form
.Lbx_\name\()_type:
    bx_head \form,IX_PI
    .byte IX_SORTTREE
    .if \form == BX_PLIFT
        .byte BX_SUCC,BX_U
    .elseif \form == BX_ULIFT
        .byte BX_SUCC,BX_MAX,BX_W,BX_U
    .elseif \form == BX_PULIFT
        .byte BX_MAX,BX_W,BX_MAX,BX_U,BX_SUCC,BX_ZERO
    .elseif \form == BX_SUBTYPE
        .byte BX_MAX,BX_SUCC,BX_ZERO,BX_U
    .elseif (\form == BX_PROD) || (\form == BX_SIGMA)
        .byte BX_MAX,BX_SUCC,BX_U,BX_SUCC,BX_W
    .else
        .ifdef CACHE_V5
            .byte BX_MAX,BX_U,BX_W
        .else
            .byte BX_MAX,BX_U,BX_MAX,BX_W,BX_SUCC,BX_ZERO
        .endif
    .endif
.Lbx_\name\()_ctor:
    bx_head \form,IX_PI
    .if \form < BX_PROD
        .byte IX_PI,0,IX_APP,IX_R,1
    .elseif \form >= BX_SIGMA
        .byte IX_PI,1,IX_PI,IX_APP,1,0,IX_APP,IX_APP,IX_R,3,2
    .else
        .byte IX_PI,1,IX_PI,1,IX_APP,IX_APP,IX_R,3,2
    .endif
.Lbx_\name\()_elim:
    bx_motive \form,IX_PI
    .if \form < BX_PROD
        .byte IX_PI,IX_APP,IX_R,2,IX_APP,2,0
    .else
        .byte IX_PI,IX_APP,IX_APP,IX_R,3,2,IX_APP,2,0
    .endif
.Lbx_\name\()_rhs:
    bx_motive \form,IX_LAM
    .if \form < BX_PROD
        .byte IX_LAM,2,IX_APP,1,0
    .elseif \form >= BX_SIGMA
        .byte IX_LAM,3,IX_LAM,IX_APP,3,0,IX_APP,IX_APP,2,1,0
    .else
        .byte IX_LAM,3,IX_LAM,3,IX_APP,IX_APP,2,1,0
    .endif
.endm
bx_templates plift,BX_PLIFT
bx_templates ulift,BX_ULIFT
bx_templates pulift,BX_PULIFT
bx_templates prod,BX_PROD
bx_templates pprod,BX_PPROD
bx_templates sigma,BX_SIGMA
bx_templates psigma,BX_PSIGMA
bx_templates subtype,BX_SUBTYPE
.text

.macro bx_select part
    mov rax,[r12+IX_FORM]
    lea rbx,[rip+.Lbx_plift_\part]
    cmp rax,BX_PLIFT
    je 1f
    lea rbx,[rip+.Lbx_ulift_\part]
    cmp rax,BX_ULIFT
    je 1f
    lea rbx,[rip+.Lbx_pulift_\part]
    cmp rax,BX_PULIFT
    je 1f
    lea rbx,[rip+.Lbx_prod_\part]
    cmp rax,BX_PROD
    je 1f
    lea rbx,[rip+.Lbx_pprod_\part]
    cmp rax,BX_PPROD
    je 1f
    lea rbx,[rip+.Lbx_sigma_\part]
    cmp rax,BX_SIGMA
    je 1f
    lea rbx,[rip+.Lbx_psigma_\part]
    cmp rax,BX_PSIGMA
    je 1f
    lea rbx,[rip+.Lbx_subtype_\part]
    cmp rax,BX_SUBTYPE
    jne .Lix_bad
1:
.endm

# All two-level family requests pass through the same safety and singleton
# checks as the one-level families before matching a template.
.Lbx_dimensions:
    cmp rcx,1
    jne .Lix_bad
.ifdef CACHE_V5
    cmp qword ptr [r13+XI_X],0
    jne .Lhet_dimensions
.endif
    cmp rax,3
    je .Lix_indices
    cmp rax,5
    je .Lix_indices
    jmp .Lix_bad
.Lbx_flags:
    cmp byte ptr [rbx+58],0
    jne .Lix_bad
.ifdef CACHE_V5
    cmp dword ptr [rbx+59],0x01010100  # non-K, projections, eta, large elimination
    jne .Lix_bad
.endif
    mov qword ptr [r13+XI_KIND],J_PRODUCT
    jmp .Lix_flags_ok
.Lbx_single:
    # The v2 layout does not distinguish records from existential witnesses
    # in its flags. Require the exact result universe in the telescope.
    cmp qword ptr [r12+IX_PARAMS],5
    je .Lbx_subtype
    # The other one-parameter shapes end in Prop. PLift ends in Sort (succ u).
    cmp qword ptr [r12+IX_PARAMS],3
    jne .Lix_bad
    cmp qword ptr [r12+IX_INDICES],1
    jne .Lix_bad
.ifdef CACHE_V5
    cmp qword ptr [r13+XI_KIND],J_CLASS
    jne .Lix_bad
.endif
    mov qword ptr [r13+XI_KIND],J_PRODUCT
    mov qword ptr [r12+IX_FORM],BX_PLIFT
    jmp .Lbx_last_type
.Lbx_subtype:
    cmp qword ptr [r12+IX_INDICES],1
    jne .Lix_bad
.ifdef CACHE_V5
    cmp qword ptr [r13+XI_KIND],J_PRODUCT
    jne .Lix_bad
.endif
    mov qword ptr [r13+XI_KIND],J_PRODUCT
    mov qword ptr [r12+IX_FORM],BX_SUBTYPE
    jmp .Lbx_last_type
.Lbx_type:
.ifdef CACHE_V5
    cmp qword ptr [r13+XI_X],0
    jne .Lhet_type
.endif
    mov eax,BX_ULIFT
    cmp qword ptr [r12+IX_PARAMS],3
    je 1f
    mov eax,BX_PROD
1:
    mov [r12+IX_FORM],rax
.Lbx_last_type:
    mov rsi,[r13+XI_IND_CV]
    mov rsi,[rsi+24]
    bx_select type
    call .Lix_expr
    test rax,rax
    jnz .Lix_insert_type
    # Only try another complete telescope with the same parameter and
    # universe count. The last choices are PULift and PSigma respectively.
    mov rax,[r12+IX_FORM]
.ifdef CACHE_V5
    cmp rax,BX_SUBTYPE
    je .Ltagged_try
.endif
    cmp rax,BX_PLIFT
    je .Lop_type
    cmp rax,BX_ULIFT
    je .Lbx_retry
    cmp rax,BX_PROD
    jb .Lix_bad
    cmp rax,BX_PSIGMA
    je .Ldual_type
    ja .Lix_bad
.Lbx_retry:
    inc qword ptr [r12+IX_FORM]
    jmp .Lbx_last_type
.include "cache-operation.inc"
.include "cache-dual.inc"
.ifdef CACHE_V5
.include "cache-tagged.inc"
.include "cache-heterogeneous.inc"
.endif
.Lbx_ctor:
.ifdef CACHE_V5
    cmp qword ptr [r13+XI_X],0
    jne .Lhet_ctor
    cmp qword ptr [r12+IX_FORM],BX_TAGGED
    je .Ltagged_check_ctor
.endif
    cmp qword ptr [r12+IX_FORM],BX_HAS
    jae .Ldual_ctor
    cmp qword ptr [r12+IX_FORM],BX_DEFAULT
    jae .Lop_ctor
    bx_select ctor
    jmp .Lix_ctor_ready

# One or two distinct names, also distinct from the optional motive level.
# Save the second name, return the first. All names belong to this view.
.Lbx_params:
    cmp qword ptr [r13+XI_W],0
    je .Lix_one_param
.ifdef CACHE_V5
    cmp qword ptr [r13+XI_X],0
    jne .Lhet_params
.Lbx_pair_params:
.endif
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
    mov [rsp+8],rax
    mov rsi,[rsp]
    call .Lix_one_param
    test rax,rax
    jz .Lbx_bad_params
    cmp rax,[rsp+8]
    je .Lbx_bad_params
    cmp rax,[r13+XI_VLABEL]
    je .Lbx_bad_params
    mov [r13+XI_WLABEL],rax
    mov rax,[rsp+8]
    add rsp,24
    ret
.Lbx_bad_params:
    add rsp,24
    jmp .Lix_null

# Within .Lix_expr, verify the level vector of the family or its constructor.
.Lbx_levels:
    ix_node 1,2,24
    mov rcx,[rax+16]
    mov [rsp+16],rcx
    mov rsi,[rax+8]
    ix_node 4,1,24
    mov rcx,[r13+XI_ULABEL]
    cmp [rax+8],rcx
    jne .Lix_expr_fail
    mov rsi,[rsp+16]
.ifdef CACHE_V5
    cmp qword ptr [r13+XI_X],0
    jne .Lhet_tail
.endif
    call .Lsingleton_ptr
    test rax,rax
    jz .Lix_expr_fail
    mov rsi,rax
    ix_node 4,1,24
    mov rcx,[r13+XI_WLABEL]
    cmp [rax+8],rcx
    jne .Lix_expr_fail
    jmp .Lix_family_key

.Lbx_sort:
    ix_node 3,1,24
    mov rsi,[rax+8]
    call .Lbx_level
    test rax,rax
    jz .Lix_expr_fail
    mov rdi,rax
    call lean_expr_mk_sort
    jmp .Lix_expr_done

# Recursion follows the trusted prefix template only. As in .Lix_expr,
# rsp+24 owns the first child until a binary constructor consumes it.
.Lbx_level:
    test r15d,r15d
    jz .Lix_null
    dec r15d
    sub rsp,40
    mov qword ptr [rsp+24],1
    movzx eax,byte ptr [rbx]
    inc rbx
    cmp eax,BX_ZERO
    je .Lbx_zero
    cmp eax,BX_SUCC
    je .Lbx_succ
    cmp eax,BX_MAX
    je .Lbx_max
    mov [rsp+8],eax
    ix_node 4,1,24
    mov rdi,[r13+XI_U]
    mov rcx,[r13+XI_ULABEL]
    cmp dword ptr [rsp+8],BX_W
    cmove rdi,[r13+XI_W]
    cmove rcx,[r13+XI_WLABEL]
.ifdef CACHE_V5
    cmp dword ptr [rsp+8],BX_X
    cmove rdi,[r13+XI_X]
    cmove rcx,[r13+XI_XLABEL]
.endif
    cmp [rax+8],rcx
    jne .Lix_expr_fail
    jmp .Lix_retain
.Lbx_zero:
    cmp rsi,1
    jne .Lix_expr_fail
    mov eax,1
    jmp .Lix_expr_done
.Lbx_succ:
    ix_node 1,1,24
    mov rsi,[rax+8]
    call .Lbx_level
    test rax,rax
    jz .Lix_expr_fail
    mov rdi,rax
    call lean_level_mk_succ
    jmp .Lix_expr_done
.Lbx_max:
    ix_node 2,2,32
    mov rcx,[rax+16]
    mov [rsp+16],rcx
    mov rsi,[rax+8]
    call .Lbx_level
    test rax,rax
    jz .Lix_expr_fail
    mov [rsp+24],rax
    mov rsi,[rsp+16]
    call .Lbx_level
    test rax,rax
    jz .Lix_expr_fail
    mov rdi,[rsp+24]
    mov rsi,rax
    call lean_level_mk_max
    jmp .Lix_expr_done

.Lbx_rec:
.ifdef CACHE_V5
    cmp qword ptr [r13+XI_X],0
    jne .Lhet_rec
.endif
    mov eax,2
    cmp qword ptr [r12+IX_LEVEL2],0
    je 1f
    inc eax
1:
    cmp [rbp+NARGS],rax
    jne .Lix_bad
    mov qword ptr [r13+XI_KIND],J_PRODUCT
    mov rax,[r12+IX_PARAMS]
    shr rax,1
    add rax,3
    mov [r13+XI_ARITY],rax
    jmp .Lix_intern
.Lbx_rule:
    mov rcx,[r12+IX_FIELDS]
    cmp [rax+16],rcx
    jne .Lix_bad
    mov rsi,[rax+24]
.ifdef CACHE_V5
    cmp qword ptr [r13+XI_X],0
    jne .Lhet_rule
    cmp qword ptr [r12+IX_FORM],BX_FROM_DATA
    jae .Lop_rule
    cmp qword ptr [r12+IX_FORM],BX_SORT_MEASURE
    je .Lop_rule
    cmp qword ptr [r12+IX_FORM],BX_TAGGED
    je .Ltagged_check_rule
.endif
    cmp qword ptr [r12+IX_FORM],BX_HAS
    jae .Ldual_rule
    cmp qword ptr [r12+IX_FORM],BX_DEFAULT
    jae .Lop_rule
    bx_select rhs
    jmp .Lix_match_rule
.Lbx_elim:
.ifdef CACHE_V5
    cmp qword ptr [r13+XI_X],0
    jne .Lhet_elim
    cmp qword ptr [r12+IX_FORM],BX_FROM_DATA
    jae .Lop_elim
    cmp qword ptr [r12+IX_FORM],BX_SORT_MEASURE
    je .Lop_elim
    cmp qword ptr [r12+IX_FORM],BX_TAGGED
    je .Ltagged_check_elim
.endif
    cmp qword ptr [r12+IX_FORM],BX_HAS
    jae .Ldual_elim
    cmp qword ptr [r12+IX_FORM],BX_DEFAULT
    jae .Lop_elim
    bx_select elim
    jmp .Lix_match_elim
