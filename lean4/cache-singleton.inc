# SPDX-License-Identifier: Apache-2.0
# S.{u} (A : Sort u) : Prop, with one proof field (a b : A) -> R.{u} A a b.
# R is a previously checked reflexive family with a single index. Recognition
# uses the complete signatures, the constructor rule and the universe list.
.section .rodata
.macro ss_field a,b,c
    .byte IX_PI,\a, IX_PI,\b, IX_APP,IX_APP,IX_APP,IX_EQFIELD,\c,1,0
.endm
.Lss_ctor:
    .byte IX_PI,IX_U, IX_PI
    ss_field 0,1,2
    .byte IX_APP,IX_R,1
.macro ss_head bind
    .byte \bind,IX_U, \bind,IX_PI,IX_APP,IX_R,0,IX_V
    .byte \bind,IX_PI
    ss_field 1,2,3
    .byte IX_APP,1, IX_APP,IX_APP,IX_C,2,0
.endm
.Lss_elim:
    ss_head IX_PI
    .byte IX_PI,IX_APP,IX_R,2, IX_APP,2,0
.Lss_rhs:
    ss_head IX_LAM
    .byte IX_LAM
    ss_field 2,3,4
    .byte IX_APP,1,0
.text

.ifdef CACHE_V5
.Lss_flags:
    cmp qword ptr [r12+IX_PARAMS],5
    je .Lbx_flags                      # A, P with data elimination and eta
    cmp qword ptr [r12+IX_PARAMS],3
    jne .Lix_bad
    cmp dword ptr [rbx+59],0x01010100 # not K, projection, eta, large elimination
    jne .Lix_bad
    mov qword ptr [r13+XI_KIND],J_CLASS
    jmp .Lix_flags_ok
.endif

.Lss_choose:
.ifdef CACHE_V5
    cmp qword ptr [r13+XI_KIND],J_CLASS
    jne .Lix_ctor_ready
.else
    # v2 has no class flags. Inspect the second binder's domain solely
    # to choose between two closed templates. Both check every node again.
    mov [r13+XI_RULE],rsi
    .rept 2
        mov rdi,r14
        mov edx,48
        call mathlib_olean_object
        test rax,rax
        jz .Lix_bad
        cmp word ptr [rax+6],0x0703
        jne .Lix_bad
        mov rsi,[rax+24]
    .endr
    mov rsi,[rax+16]
    mov rdi,r14
    mov edx,8
    call mathlib_olean_object
    test rax,rax
    jz .Lix_bad
    mov rsi,[r13+XI_RULE]
    cmp byte ptr [rax+7],7
    jne .Lix_ctor_ready
    mov qword ptr [r13+XI_KIND],J_CLASS
.endif
    cmp qword ptr [rip+.Lchecking_field],0
    jne .Lix_bad
    # Resolving the relation can publish another family at the current
    # free slot. Do not expose our own descriptor before it is complete.
    mov rdx,rsi
    mov rsi,r12
    lea r12,[r13+XI_LOCAL]
    mov rdi,r12
    mov ecx,IX_BYTES/8
    rep movsq
    mov rsi,rdx
    lea rbx,[rip+.Lss_ctor]
    jmp .Lix_ctor_ready

# Part of .Lix_expr, immediately after checking Expr.const. Only the
# parent's single universe variable is allowed. Resolve imported names
# from the owning view, specializing the relation or container at that exact level.
.Lss_relation:
    mov [rsp+16],rax
    mov rsi,[rax+16]
    call .Lsingleton_ptr
    test rax,rax
    jz .Lix_expr_fail
    mov rsi,rax
    ix_node 4,1,24
    mov rcx,[r13+XI_ULABEL]
    cmp [rax+8],rcx
    jne .Lix_expr_fail
    mov rax,[rsp+16]
    mov rcx,[rax+8]
    mov rdi,[r12+IX_REL]
    test rdi,rdi
    jz .Lss_resolve
    cmp [r12+IX_RELNAME],rcx
    jne .Lix_expr_fail
    jmp .Lix_retain
.Lss_resolve:
    lea rdi,[r13+XI_LOCAL]
    cmp r12,rdi
    jne .Lix_expr_fail
    mov [r12+IX_RELNAME],rcx
    mov rdi,rax
    mov edx,2                         # only an inductive type is admissible
    mov r8,[r13+XI_U]
    mov qword ptr [rip+.Lchecking_field],1
    call .Lreference_level
    mov qword ptr [rip+.Lchecking_field],0
    test rax,rax
    jz .Lix_expr_fail
    mov [rsp+24],rax
    mov rcx,[rip+.Lfamilies]
    lea rdx,[rip+.Lfamilies+8]
.Lss_search:
    test rcx,rcx
    jz .Lix_expr_fail
    cmp [rdx+IX_TYPE],rax
    je .Lss_match
    add rdx,IX_BYTES
    dec rcx
    jmp .Lss_search
.Lss_match:
    cmp dword ptr [rsp+8],IX_CONTAINER
    je .Lop_container
    cmp qword ptr [rdx+IX_PARAMS],5
    jne .Lix_expr_fail
    cmp qword ptr [rdx+IX_INDICES],3
    jne .Lix_expr_fail
.Lss_keep:
    mov [r12+IX_REL],rax
    jmp .Lix_expr_done

.Lss_publish:
    mov rax,[rip+.Lfamilies]
    cmp rax,IX_LIMIT
    jae .Lix_bad
    mov rdx,[rip+.Lrecords]
    cmp rdx,REC_LIMIT
    jae .Lix_bad
    lea rdi,[r13+XI_LOCAL]
    cmp r12,rdi
    jne .Lss_record                   # no nested family lookup, already in final slot
    imul rax,IX_BYTES
    mov rsi,r12
    lea r12,[rip+.Lfamilies+8]
    add r12,rax
    mov rdi,r12
    mov ecx,IX_BYTES/8
    rep movsq
.Lss_record:
    imul rdx,REC_BYTES
    lea rdi,[rip+.Lrecords+8]
    add rdi,rdx
    mov [rdi+REC_VIEW],r14
    mov [rdi+REC_POLY],r12
    mov qword ptr [rdi+REC_REFLECT],0
    mov rcx,[r12+IX_PARAMS]
    shr rcx,1
    mov [rdi+REC_PARAMS],rcx
    mov rcx,[r12+IX_FIELDS]
    shr rcx,1
    mov [rdi+REC_FIELDS],rcx
    mov rcx,[r12+IX_TYPE]
    mov [rdi+REC_TYPE],rcx
    mov rcx,[r12+IX_CTOR]
    mov [rdi+REC_CTOR],rcx
    mov rcx,[r12+IX_NAME]
    mov [rdi+REC_NAME],rcx
    mov rcx,[r12+IX_CONAME]
    mov [rdi+REC_CTOR_NAME],rcx
    inc qword ptr [rip+.Lrecords]
    jmp .Lix_commit

.Lss_rec:
    cmp qword ptr [rbp+NARGS],2
    jne .Lix_bad
    mov qword ptr [r13+XI_KIND],J_CLASS
    mov qword ptr [r13+XI_ARITY],4
    jmp .Lix_intern
.Lss_rule:
    cmp qword ptr [rax+16],3           # exactly one proof field
    jne .Lix_bad
    mov rsi,[rax+24]
    lea rbx,[rip+.Lss_rhs]
    jmp .Lix_match_rule
.Lss_type:
    lea rbx,[rip+.Lss_elim]
    jmp .Lix_match_elim

# Projection syntax has no levels. Use one stable key per module and
# serialized type name. The core subsequently matches the exact instance
# on the subject, never inferring its level from the choice of key.
.Lss_projection_key:
    sub rsp,8
    mov rdi,[rbp+RESULT_RECORD]
    add rdi,[r14+VIEW_MAPPING]
    call .Lparts
    add rsp,8
    test rax,rax
    jz .Lix_null
    mov rdx,[rdx+8]
    mov rcx,[rip+.Lrecords]
    lea rax,[rip+.Lrecords+8]
.Lss_key_loop:
    test rcx,rcx
    jz .Lix_null
    cmp qword ptr [rax+REC_POLY],0
    je .Lss_key_next
    cmp [rax+REC_VIEW],r14
    jne .Lss_key_next
    cmp [rax+REC_NAME],rdx
    je .Lss_key_found
.Lss_key_next:
    add rax,REC_BYTES
    dec rcx
    jmp .Lss_key_loop
.Lss_key_found:
    mov rax,[rax+REC_TYPE]
    ret
