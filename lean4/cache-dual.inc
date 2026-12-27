# SPDX-License-Identifier: Apache-2.0
# Records R A B with two distinct formal universes but only one field.
# Annotated parameters may appear in the type and constructor. The saved
# recursor uses their unannotated, definitionally equal domains.
.section .rodata
.Ldual_id_type:
    .byte IX_PI,IX_U,IX_U
.Ldual_id_body:
    .byte IX_LAM,IX_U,0

.macro dual_head form,binder,marked
    .byte \binder
    .if \marked && (\form == BX_MEMBER)
        .byte IX_APP,IX_IDENTITY,BX_SUCC,BX_SUCC,BX_U
    .elseif \marked && (\form == BX_COE)
        .byte IX_APP,IX_IDENTITY,BX_SUCC,BX_U
    .endif
    .if \form >= BX_COE
        .byte IX_U
    .else
        .byte IX_SORTTREE,BX_SUCC,BX_U
    .endif
    .byte \binder
    .if \marked && (\form == BX_COE_OUT)
        .byte IX_APP,IX_IDENTITY,BX_SUCC,BX_W
    .endif
    .if \form >= BX_COE
        .byte IX_SORTTREE,BX_W
    .else
        .byte IX_SORTTREE,BX_SUCC,BX_W
    .endif
.endm

# With d intervening binders, B is #d and A is #(d+1).
.macro dual_field form,d
    .if (\form == BX_HAS) || (\form == BX_MEMBER)
        .byte IX_PI,\d,IX_PI,\d+2,IX_P
    .elseif \form == BX_TEST
        .byte IX_PI,\d+1,IX_PI,\d+1,IX_P
    .elseif \form == BX_ACT
        .byte IX_PI,\d+1,IX_PI,\d+1,\d+2
    .elseif \form == BX_POW
        .byte IX_PI,\d+1,IX_PI,\d+1,\d+3
    .elseif (\form == BX_MAP) || (\form >= BX_COE)
        .byte IX_PI,\d+1,\d+1
    .else
        .error "unknown two-parameter field"
    .endif
.endm

.macro dual_motive form,binder
    dual_head \form,\binder,0
    .byte \binder,IX_PI,IX_APP,IX_APP,IX_R,1,0,IX_V
    .byte \binder,IX_PI
    dual_field \form,1
    .byte IX_APP,1,IX_APP,IX_APP,IX_APP,IX_C,3,2,0
.endm
.macro dual_templates name,form
    .if \form >= BX_MEMBER
.Ldual_\name\()_type:
        dual_head \form,IX_PI,1
        .byte IX_SORTTREE
        .if \form == BX_MEMBER
            .byte BX_MAX,BX_SUCC,BX_U,BX_SUCC,BX_W
        .else
            .byte BX_MAX,BX_MAX,BX_SUCC,BX_ZERO,BX_U,BX_W
.Ldual_\name\()_assoc:
            dual_head \form,IX_PI,1
            .byte IX_SORTTREE,BX_MAX,BX_SUCC,BX_ZERO,BX_MAX,BX_U,BX_W
        .endif
    .endif
.Ldual_\name\()_ctor:
    dual_head \form,IX_PI,1
    .byte IX_PI
    dual_field \form,0
    .byte IX_APP,IX_APP,IX_R,2,1
.Ldual_\name\()_elim:
    dual_motive \form,IX_PI
    .byte IX_PI,IX_APP,IX_APP,IX_R,3,2,IX_APP,2,0
.Ldual_\name\()_rhs:
    dual_motive \form,IX_LAM
    .byte IX_LAM
    dual_field \form,2
    .byte IX_APP,1,0
.endm
dual_templates has,BX_HAS
dual_templates test,BX_TEST
dual_templates act,BX_ACT
dual_templates pow,BX_POW
dual_templates map,BX_MAP
dual_templates member,BX_MEMBER
dual_templates coe,BX_COE
dual_templates out,BX_COE_OUT
dual_templates sort,BX_MAP_SORT
.text

.macro dual_select part
    mov rax,[r12+IX_FORM]
    .ifnc \part,type
        lea rbx,[rip+.Ldual_has_\part]
        cmp rax,BX_HAS
        je 1f
        lea rbx,[rip+.Ldual_test_\part]
        cmp rax,BX_TEST
        je 1f
        lea rbx,[rip+.Ldual_act_\part]
        cmp rax,BX_ACT
        je 1f
        lea rbx,[rip+.Ldual_pow_\part]
        cmp rax,BX_POW
        je 1f
        lea rbx,[rip+.Ldual_map_\part]
        cmp rax,BX_MAP
        je 1f
    .endif
    lea rbx,[rip+.Ldual_member_\part]
    cmp rax,BX_MEMBER
    je 1f
    lea rbx,[rip+.Ldual_coe_\part]
    cmp rax,BX_COE
    je 1f
    lea rbx,[rip+.Ldual_out_\part]
    cmp rax,BX_COE_OUT
    je 1f
    lea rbx,[rip+.Ldual_sort_\part]
    cmp rax,BX_MAP_SORT
    jne .Lix_bad
1:
.endm

.Ldual_type:
    mov qword ptr [r12+IX_FIELDS],3
    mov qword ptr [r12+IX_FORM],BX_MEMBER
.Ldual_retry_type:
    dual_select type
    mov rsi,[r13+XI_IND_CV]
    mov rsi,[rsi+24]
    call .Lix_expr
    test rax,rax
    jnz .Lix_insert_type
    # The explicit Sort (max 1 u v) also occurs with max nested on
    # the right. Check each full tree against the two distinct formals.
    mov rax,[r12+IX_FORM]
    cmp rax,BX_COE
    jb .Ldual_next_type
    lea rbx,[rip+.Ldual_coe_assoc]
    cmp rax,BX_COE
    je 1f
    lea rbx,[rip+.Ldual_out_assoc]
    cmp rax,BX_COE_OUT
    je 1f
    lea rbx,[rip+.Ldual_sort_assoc]
1:
    mov rsi,[r13+XI_IND_CV]
    mov rsi,[rsi+24]
    call .Lix_expr
    test rax,rax
    jnz .Lix_insert_type
.Ldual_next_type:
    cmp qword ptr [r12+IX_FORM],BX_MAP_SORT
    jae .Lix_bad
    inc qword ptr [r12+IX_FORM]
    jmp .Ldual_retry_type

.Ldual_ctor:
    mov [r13+XI_RULE],rsi
.Ldual_retry_ctor:
    dual_select ctor
    mov rsi,[r13+XI_RULE]
    call .Lix_expr
    test rax,rax
    jnz .Lix_save_domain
    # Only the five unannotated Type signatures share a type telescope.
    cmp qword ptr [r12+IX_FORM],BX_MAP
    jae .Lix_bad
    inc qword ptr [r12+IX_FORM]
    jmp .Ldual_retry_ctor
.Ldual_rule:
    dual_select rhs
    jmp .Lix_match_rule
.Ldual_elim:
    dual_select elim
    jmp .Lix_match_elim

# In .Lix_expr, match the annotation's one argument level structurally.
# Only the exact identity definition below can appear as the function.
.Ldual_annotation:
    mov [rsp+16],rax
    mov rsi,[rax+16]
    call .Lsingleton_ptr
    test rax,rax
    jz .Lix_expr_fail
    mov rsi,rax
    call .Lbx_level
    test rax,rax
    jz .Lix_expr_fail
    mov [rsp+24],rax
    mov r8,rax
    mov rdi,[rsp+16]
    mov edx,REQUIRE_IDENTITY
    call .Lreference_level
    mov [rsp],rax
    mov rdi,[rsp+24]
    call lean_dec
    mov rax,[rsp]
    jmp .Lix_expr_done

# After ordinary module/name resolution. The exact closed grammar has no
# references to other declarations, so it cannot publish a nested family
# or refer back to the still private record. Never accept an axiom here.
.Ldual_identity:
    cmp rax,1
    jne .Lref_fail
    cmp qword ptr [rsp+NARGS],1
    jne .Lref_fail
    mov rbp,rsp
    mov r14,[rbp+CALLEE_VIEW]
    call .Ldefinition
    test rax,rax
    jz .Lref_fail
    sub rsp,XI_FRAME
    mov r13,rsp
    mov rsi,[rax+16]
    call .Lix_one_param
    test rax,rax
    jz .Ldual_id_fail
    mov [r13+XI_ULABEL],rax
    mov rax,[rbp+ARGS]
    mov [r13+XI_U],rax
    mov rsi,[rbp+RESULT_TYPE]
    add rsi,[r14+VIEW_BASE]
    jc .Ldual_id_fail
    lea rbx,[rip+.Ldual_id_type]
    call .Lix_expr
    test rax,rax
    jz .Ldual_id_fail
    mov r12,rax
    mov rsi,[rbp+RESULT_PROOF]
    add rsi,[r14+VIEW_BASE]
    jc .Ldual_drop_type
    lea rbx,[rip+.Ldual_id_body]
    call .Lix_expr
    test rax,rax
    jz .Ldual_drop_type
    mov rbx,rax
    mov rdi,rax
    mov rsi,r12
    call .Lcheck
    cmp eax,1
    jne .Ldual_drop_body
    mov rdi,r12
    call lean_dec
    mov rax,rbx
    mov rsp,rbp
    jmp .Lref_owned
.Ldual_drop_body:
    mov rdi,rbx
    call lean_dec
.Ldual_drop_type:
    mov rdi,r12
    call lean_dec
.Ldual_id_fail:
    mov rsp,rbp
    jmp .Lref_fail
