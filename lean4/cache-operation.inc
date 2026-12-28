# SPDX-License-Identifier: Apache-2.0
# A non-recursive record with one type parameter and one field. The field
# can be the parameter itself or a unary/binary operation or predicate.
# Match the same telescope under the type, constructor, motive and rule.
# No spelling, field label or cached hash is evidence for a field type.
.section .rodata
.Lop_default_type:
    .byte IX_PI,IX_U,IX_SORTTREE,BX_MAX,BX_SUCC,BX_ZERO,BX_U
.Lop_value_type:
    .byte IX_PI,IX_SORTTREE,BX_SUCC,BX_U,IX_SORTTREE,BX_SUCC,BX_U

.macro op_parameter sort,binder
    .if \sort
        .byte \binder,IX_U
    .else
        .byte \binder,IX_SORTTREE,BX_SUCC,BX_U
    .endif
.endm

# At depth D the parameter A is bvar D. Entering a field's own
# function binder pushes A out by one more place each time.
.macro op_field form,d
    .if (\form == BX_DEFAULT) || (\form == BX_VALUE)
        .byte \d
    .elseif \form == BX_UNARY
        .byte IX_PI,\d,\d+1
    .elseif \form == BX_BINARY
        .byte IX_PI,\d,IX_PI,\d+1,\d+2
    .elseif \form == BX_PREDICATE
        .byte IX_PI,\d,IX_P
    .elseif \form == BX_RELATION
        .byte IX_PI,\d,IX_PI,\d+1,IX_P
    .elseif \form == BX_MEASURE
        .byte IX_PI,\d,IX_RESULT
    .elseif \form == BX_COMPARE
        .byte IX_PI,\d,IX_PI,\d+1,IX_RESULT
    .elseif \form == BX_CONTAINER
        .byte IX_APP,IX_CONTAINER,\d
    .else
        .ifdef CACHE_V5
            .if \form == BX_FROM_DATA
                .byte IX_PI,IX_RESULT,\d+1
            .elseif \form == BX_RIGHT_DATA
                .byte IX_PI,\d,IX_PI,IX_RESULT,\d+2
            .elseif \form == BX_LEFT_DATA
                .byte IX_PI,IX_RESULT,IX_PI,\d+1,\d+2
            .else
                .error "unknown field type"
            .endif
        .else
            .error "unknown field type"
        .endif
    .endif
.endm

.macro op_motive form,binder,sort
    op_parameter \sort,\binder
    .byte \binder,IX_PI,IX_APP,IX_R,0,IX_V
    .byte \binder,IX_PI
    op_field \form,1
    .byte IX_APP,1,IX_APP,IX_APP,IX_C,2,0
.endm

# Use the same field template for Sort and Type when explicitly enabled.
.macro op_templates name,form,sort=0
.Lop_\name\()_ctor:
    op_parameter \sort,IX_PI
    .byte IX_PI
    op_field \form,0
    .byte IX_APP,IX_R,1
.Lop_\name\()_elim:
    op_motive \form,IX_PI,\sort
    .byte IX_PI,IX_APP,IX_R,2,IX_APP,2,0
.Lop_\name\()_rhs:
    op_motive \form,IX_LAM,\sort
    .byte IX_LAM
    op_field \form,2
    .byte IX_APP,1,0
.endm
op_templates default,BX_DEFAULT,1
op_templates value,BX_VALUE
op_templates unary,BX_UNARY
op_templates binary,BX_BINARY
op_templates predicate,BX_PREDICATE
op_templates relation,BX_RELATION
op_templates measure,BX_MEASURE
op_templates compare,BX_COMPARE
op_templates container,BX_CONTAINER
.ifdef CACHE_V5
op_templates sort_measure,BX_MEASURE,1
op_templates from_data,BX_FROM_DATA
op_templates right_data,BX_RIGHT_DATA
op_templates left_data,BX_LEFT_DATA
.endif

.macro op_select part
    mov rax,[r12+IX_FORM]
    lea rbx,[rip+.Lop_default_\part]
    cmp rax,BX_DEFAULT
    je 8f
.ifdef CACHE_V5
    lea rbx,[rip+.Lop_from_data_\part]
    cmp rax,BX_FROM_DATA
    je 8f
    lea rbx,[rip+.Lop_right_data_\part]
    cmp rax,BX_RIGHT_DATA
    je 8f
    lea rbx,[rip+.Lop_left_data_\part]
    cmp rax,BX_LEFT_DATA
    je 8f
    lea rbx,[rip+.Lop_sort_measure_\part]
    cmp rax,BX_SORT_MEASURE
    je 8f
.endif
    lea rbx,[rip+.Lop_value_\part]
    cmp rax,BX_VALUE
    je 8f
    lea rbx,[rip+.Lop_unary_\part]
    cmp rax,BX_UNARY
    je 8f
    lea rbx,[rip+.Lop_binary_\part]
    cmp rax,BX_BINARY
    je 8f
    lea rbx,[rip+.Lop_predicate_\part]
    cmp rax,BX_PREDICATE
    je 8f
    lea rbx,[rip+.Lop_relation_\part]
    cmp rax,BX_RELATION
    je 8f
    lea rbx,[rip+.Lop_measure_\part]
    cmp rax,BX_MEASURE
    je 8f
    lea rbx,[rip+.Lop_compare_\part]
    cmp rax,BX_COMPARE
    je 8f
    lea rbx,[rip+.Lop_container_\part]
    cmp rax,BX_CONTAINER
    je 8f
    jmp .Lix_bad
8:
.endm
.text

# Called only after checking dimensions, flags and the single universe.
# A Sort-valued parameter may have u = 0. Check max (succ 0) u exactly.
# V5 also admits a field A -> B for a checked closed data type B.
.Lop_type:
    mov qword ptr [r12+IX_FORM],BX_DEFAULT
    mov rsi,[r13+XI_IND_CV]
    mov rsi,[rsi+24]
    lea rbx,[rip+.Lop_default_type]
    call .Lix_expr
    test rax,rax
    jnz .Lix_insert_type
    mov qword ptr [r12+IX_FORM],BX_VALUE
    mov rsi,[r13+XI_IND_CV]
    mov rsi,[rsi+24]
    lea rbx,[rip+.Lop_value_type]
    call .Lix_expr
    test rax,rax
    jz .Lix_bad
    jmp .Lix_insert_type

# Select a field only by its complete constructor. Until that succeeds the
# family is private, and no rule can refer to it.
.Lop_ctor:
    mov [r13+XI_RULE],rsi
.Lop_retry:
    mov rsi,[r13+XI_RULE]
    op_select ctor
    call .Lix_expr
    test rax,rax
    jnz .Lix_save_domain
    mov rax,[r12+IX_FORM]
.ifdef CACHE_V5
    cmp rax,BX_DEFAULT
    je .Lop_private
    # Only the Type-valued path reaches BX_CONTAINER in private storage.
    # Reuse IX_RESULT to bind a checked domain D. Restart the binding
    # for every shape, even after a partially successful match.
    cmp rax,BX_CONTAINER
    je .Lop_inputs
    cmp rax,BX_FROM_DATA
    jb 1f
    cmp rax,BX_LEFT_DATA
    jae .Lix_bad
    jmp .Lop_external
.Lop_inputs:
    mov qword ptr [r12+IX_FORM],BX_FROM_DATA-1
    jmp .Lop_external
1:
.endif
    cmp rax,BX_VALUE
    jb .Lix_bad
    cmp rax,BX_CONTAINER
    jae .Lix_bad
    cmp rax,BX_RELATION
    jb .Lop_next
    ja .Lop_external
.Lop_private:
    # An external type may consume the next slot in the family table.
    # Keep this incomplete record off that table and forbid cycles.
    cmp qword ptr [rip+.Lchecking_field],0
    jne .Lix_bad
    mov rsi,r12
    lea r12,[r13+XI_LOCAL]
    mov rdi,r12
    mov ecx,IX_BYTES/8
    rep movsq
.ifdef CACHE_V5
    cmp qword ptr [r12+IX_FORM],BX_DEFAULT
    jne .Lop_external
    mov qword ptr [r12+IX_FORM],BX_SORT_MEASURE
    jmp .Lop_retry
.endif
.Lop_external:
    mov qword ptr [r12+IX_REL],0
    mov qword ptr [r12+IX_RELNAME],0
.Lop_next:
    inc qword ptr [r12+IX_FORM]
    jmp .Lop_retry
# Validate B : Type from a closed two-constructor family. Its descriptor
# must be the one returned by normal module lookup from this field.
# Bind at the first occurrence. Every later occurrence must use that name.
.Lop_result:
    cmp qword ptr [rax+16],1
    jne .Lix_expr_fail
    mov rcx,[rax+8]
    mov rdi,[r12+IX_REL]
    test rdi,rdi
    jz .Lop_lookup
    cmp [r12+IX_RELNAME],rcx
    jne .Lix_expr_fail
    jmp .Lix_retain
.Lop_lookup:
    lea rdi,[r13+XI_LOCAL]
    cmp r12,rdi
    jne .Lix_expr_fail
    mov [r12+IX_RELNAME],rcx
    mov rdi,rax
    mov esi,255
    mov edx,REQUIRE_DATA
    mov qword ptr [rip+.Lchecking_field],1
    call .Lreference
    mov qword ptr [rip+.Lchecking_field],0
    test rax,rax
    jz .Lix_expr_fail
    mov [rsp+24],rax
    mov rcx,[rip+.Lbranches]
    lea rdx,[rip+.Lbranches+8]
.Lop_lookup_next:
    test rcx,rcx
    jz .Lix_expr_fail
    cmp [rdx+BR_TYPE],rax
    je .Lop_found
    add rdx,BR_BYTES
    dec rcx
    jmp .Lop_lookup_next
.Lop_found:
    cmp qword ptr [rdx+BR_PARAMS],1
    jne .Lix_expr_fail
    jmp .Lss_keep

# A field C.{u} A must use precisely the constructor's formal universe.
# The common level reader and .Lreference_level verify that before this
# check of the fully validated, non-Prop result family.
.Lop_container:
    cmp qword ptr [rdx+IX_FORM],VX_OPTION
    je .Lss_keep
    cmp qword ptr [rdx+IX_FORM],VX_LIST
    je .Lss_keep
    jmp .Lix_expr_fail

.Lop_rule:
    op_select rhs
    jmp .Lix_match_rule
.Lop_elim:
    op_select elim
    jmp .Lix_match_elim
