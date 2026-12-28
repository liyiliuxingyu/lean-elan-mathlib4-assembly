# SPDX-License-Identifier: Apache-2.0
# Two encodings of decisions, without any hard-coded Lean names.
#   D : Prop -> Type
#   left  : (P : Prop) -> N P -> D P
#   right : (P : Prop) -> P -> D P
# or a single constructor with fields whose second type depends on the first:
#   intro : (P : Prop) -> (x : B) -> F x P -> D P
# N : Prop -> Prop, B : Type and F : B -> Prop -> Prop are closed terms
# resolved by the ordinary dependency verifier and checked before use.
.section .rodata
.Ldc_type:
    .byte IX_PI,IX_P, IX_TYPE0
.Ldc_left_ctor:
    .byte IX_PI,IX_P, IX_PI,IX_APP,IX_PRED,0, IX_APP,IX_BRANCH,1
.Ldc_right_ctor:
    .byte IX_PI,IX_P, IX_PI,0, IX_APP,IX_BRANCH,1
.macro dc_cases bind
    .byte \bind,IX_P
    .byte \bind,IX_PI,IX_APP,IX_BRANCH,0,IX_V
    .byte \bind,IX_PI,IX_APP,IX_PRED,1, IX_APP,1,IX_APP,IX_APP,IX_FIRST,2,0
    .byte \bind,IX_PI,2, IX_APP,2,IX_APP,IX_APP,IX_SECOND,3,0
.endm
.Ldc_elim:
    dc_cases IX_PI
    .byte IX_PI,IX_APP,IX_BRANCH,3, IX_APP,3,0
.Ldc_left_rule:
    dc_cases IX_LAM
    .byte IX_LAM,IX_APP,IX_PRED,3, IX_APP,2,0
.Ldc_right_rule:
    dc_cases IX_LAM
    .byte IX_LAM,3, IX_APP,1,0
.Ldc_reflect_ctor:
    .byte IX_PI,IX_P, IX_PI,IX_DATA
    .byte IX_PI,IX_APP,IX_APP,IX_PRED,0,1, IX_APP,IX_BRANCH,2
.macro dc_reflect bind
    .byte \bind,IX_P
    .byte \bind,IX_PI,IX_APP,IX_BRANCH,0,IX_V
    .byte \bind,IX_PI,IX_DATA,IX_PI,IX_APP,IX_APP,IX_PRED,0,2
    .byte IX_APP,2,IX_APP,IX_APP,IX_APP,IX_FIRST,3,1,0
.endm
.Ldc_reflect_elim_type:
    dc_reflect IX_PI
    .byte IX_PI,IX_APP,IX_BRANCH,2, IX_APP,2,0
.Ldc_reflect_rhs:
    dc_reflect IX_LAM
    .byte IX_LAM,IX_DATA, IX_LAM,IX_APP,IX_APP,IX_PRED,0,3, IX_APP,IX_APP,2,1,0
.text

# Continue .Lix_expr after validating the serialized, monomorphic Expr.const.
# On first use return an owned result to the constructor telescope. That
# telescope then keeps both external constants alive for the entire check.
.Ldc_external:
    sub ecx,IX_DATA
    cmp ecx,1
    ja .Lix_expr_fail
    mov rdx,[rax+8]
    mov rdi,[r12+BR_DATA+rcx*8]
    test rdi,rdi
    jz .Ldc_lookup
    cmp [r12+BR_DATA_NAME+rcx*8],rdx
    jne .Lix_expr_fail
    jmp .Lix_retain
.Ldc_lookup:
    lea rdi,[r13+XI_LOCAL]
    cmp r12,rdi                         # bind only inside our unpublished constructor
    jne .Lix_expr_fail
    mov [r12+BR_DATA_NAME+rcx*8],rdx
    mov rdi,rax
    mov esi,255
    xor edx,edx
    cmp qword ptr [r12+BR_SHAPE],BR_PAYLOAD
.ifdef CACHE_V5
    je .Ldc_need_data
    cmp qword ptr [r12+BR_SHAPE],BR_BOUND
.endif
    jne 1f
.ifdef CACHE_V5
.Ldc_need_data:
.endif
    mov edx,REQUIRE_DATA
1:
    mov qword ptr [rip+.Lchecking_field],1
    call .Lreference
    mov qword ptr [rip+.Lchecking_field],0
    test rax,rax
    jz .Lix_expr_fail
    mov [rsp+16],rax
    cmp dword ptr [rsp+8],IX_PRED
    je .Ldc_pred
    mov edi,1
    call lean_level_mk_succ
    mov rdi,rax
    call lean_expr_mk_sort
    jmp .Ldc_check
.Ldc_pred:
    mov edi,1
    call lean_expr_mk_sort
    mov [rsp],rax
    mov edi,1
    call lean_expr_mk_sort
    mov rdx,rax
    mov rsi,[rsp]
    mov edi,1
    xor ecx,ecx
    call lean_expr_mk_forall              # Prop -> Prop
    cmp qword ptr [r12+BR_RIGHT_NAME],0
    jne .Ldc_check
    mov [rsp],rax
    mov rdi,[r12+BR_DATA]
    call lean_inc
    mov rsi,[r12+BR_DATA]
    mov rdx,[rsp]
    mov edi,1
    xor ecx,ecx
    call lean_expr_mk_forall              # B -> Prop -> Prop
.Ldc_check:
    mov [rsp],rax
    mov rdi,[rsp+16]
    mov rsi,rax
    call .Lcheck
    mov [rsp+32],eax
    mov rdi,[rsp]
    call lean_dec
    cmp dword ptr [rsp+32],1            # exhausted conversion budget is not success
    jne .Ldc_wrong
    mov ecx,[rsp+8]
    sub ecx,IX_DATA
    mov rax,[rsp+16]
    mov [r12+BR_DATA+rcx*8],rax
    jmp .Lix_expr_done
.Ldc_wrong:
    mov rdi,[rsp+16]
    call lean_dec
    jmp .Lix_expr_fail

# A field may refer to a pre-existing decision, but cannot open another
# unvalidated decision while this one is pending. This also rejects cycles.
# Keep the descriptor on our stack until nested declarations have been
# interned. They may consume the next slot in either global table.
.Ldc_new:
.ifdef CACHE_V5
    cmp qword ptr [rip+.Lchecking_relation],0
    jne .Lix_bad
.endif
    cmp qword ptr [rip+.Lchecking_field],0
    jne .Lix_bad
    mov rcx,[r12+BR_NAME]
    lea r12,[r13+XI_LOCAL]
    mov [r12+BR_VIEW],r14
    mov [r12+BR_NAME],rcx
    mov qword ptr [r12+BR_PARAMS],3
    mov qword ptr [r12+BR_RECURSIVE],0
    mov qword ptr [r12+BR_SHAPE],0
    mov qword ptr [r12+BR_RIGHT],0
    mov qword ptr [r12+BR_DATA],0
    mov qword ptr [r12+BR_DATA_NAME],0
    mov qword ptr [r12+BR_PRED],0
    mov qword ptr [r12+BR_PRED_NAME],0
    mov rsi,[rax+32]
    call .Lsingleton_ptr
    cmp rax,[r12+BR_NAME]
    jne .Lix_bad
    mov rax,[r13+XI_IND]
    mov rsi,[rax+40]
    call .Lbr_pair
    test rax,rax
    jz .Ldc_single
.ifdef CACHE_V5
    mov rcx,[r13+XI_IND]
    cmp dword ptr [rcx+59],0x01000000
    jne .Lix_bad
.endif
    jmp .Ldc_constructors
.Ldc_single:
    mov rax,[r13+XI_IND]
.ifdef CACHE_V5
    cmp dword ptr [rax+59],0x01010100    # no K, projection, eta and large elimination
    jne .Lix_bad
.endif
    mov rsi,[rax+40]
    call .Lsingleton_ptr
    test rax,rax
    jz .Lix_bad
    xor edx,edx
.Ldc_constructors:
    mov [r12+BR_LEFT_NAME],rax
    mov [r12+BR_RIGHT_NAME],rdx
    mov rax,[r13+XI_IND_CV]
    mov rsi,[rax+24]
    lea rbx,[rip+.Ldc_type]
.ifdef CACHE_V5
    cmp qword ptr [r12+BR_RIGHT_NAME],0
    jne .Ldc_typed
    # Only the single-constructor case can have a data parameter.
    # Select a template here. br_publish checks the entire type below.
    mov rdi,r14
    mov edx,41
    call mathlib_olean_object
    test rax,rax
    jz .Lix_bad
    cmp dword ptr [rax+4],0x07030029
    jne .Lix_bad
    mov rsi,[rax+16]
    mov rdi,r14
    mov edx,8
    call mathlib_olean_object
    test rax,rax
    jz .Lix_bad
    cmp byte ptr [rax+7],4
    jne .Ldc_reload
    mov qword ptr [r12+BR_SHAPE],BR_BOUND
    lea rbx,[rip+.Lbound_type]
.Ldc_reload:
    mov rax,[r13+XI_IND_CV]
    mov rsi,[rax+24]
.Ldc_typed:
.endif
    br_publish BR_TYPE
    br_constructor 0,left
    cmp qword ptr [r12+BR_RIGHT_NAME],0
    je .Ldc_has_projection
    br_constructor 1,right
    jmp .Ldc_commit
.Ldc_has_projection:
    cmp qword ptr [rip+.Lrecords],REC_LIMIT
    jae .Lix_bad
.Ldc_commit:
    mov rcx,[rip+.Lbranches]
    cmp rcx,BR_LIMIT
    jae .Lix_bad
    imul rcx,BR_BYTES
    lea rdi,[rip+.Lbranches+8]
    add rdi,rcx
    mov rsi,r12
    mov r12,rdi
    mov ecx,BR_BYTES/8
    rep movsq
    inc qword ptr [rip+.Lbranches]
.ifdef CACHE_V5
    cmp qword ptr [r12+BR_SHAPE],BR_IMAGE
    je .Limage_pick
.endif
    cmp qword ptr [r12+BR_RIGHT_NAME],0
    jne .Lbr_pick
    imul rdx,qword ptr [rip+.Lrecords],REC_BYTES
    lea rax,[rip+.Lrecords+8]
    add rdx,rax
    mov [rdx+REC_VIEW],r14
    mov [rdx+REC_REFLECT],r12
    mov qword ptr [rdx+REC_POLY],0
    mov rcx,[r12+BR_NAME]
    mov [rdx+REC_NAME],rcx
    mov rcx,[r12+BR_LEFT_NAME]
    mov [rdx+REC_CTOR_NAME],rcx
    mov rcx,[r12+BR_TYPE]
    mov [rdx+REC_TYPE],rcx
    mov rcx,[r12+BR_LEFT]
    mov [rdx+REC_CTOR],rcx
    mov qword ptr [rdx+REC_PARAMS],1
    mov qword ptr [rdx+REC_FIELDS],2
    inc qword ptr [rip+.Lrecords]
    jmp .Lbr_pick

.Ldc_rec:
    cmp qword ptr [rbp+NARGS],1
    jne .Lix_bad
    call .Lix_one_param
    test rax,rax
    jz .Lix_bad
    mov [r13+XI_VLABEL],rax
    mov rax,[rbp+ARGS]
    mov [r13+XI_V],rax
    mov qword ptr [r13+XI_ARITY],5
    cmp qword ptr [r12+BR_RIGHT_NAME],0
    jne .Lix_intern
    mov qword ptr [r13+XI_KIND],J_REFLECT
    mov qword ptr [r13+XI_ARITY],4
    jmp .Lix_intern
.Ldc_reflect_elim:
    cmp qword ptr [rbx+24],3
    jne .Lix_bad
    cmp qword ptr [rbx+32],1
    jne .Lix_bad
    cmp qword ptr [rbx+40],3
    jne .Lix_bad
    cmp qword ptr [rbx+48],3
    jne .Lix_bad
    cmp word ptr [rbx+64],0
    jne .Lix_bad
    mov rax,[r12+BR_LEFT_NAME]
    mov [r13+XI_PARENT],rax
    jmp .Lix_one_rule
.Ldc_reflect_rule:
    cmp qword ptr [rax+16],5
    jne .Lix_bad
    mov rsi,[rax+24]
    lea rbx,[rip+.Ldc_reflect_rhs]
.ifdef CACHE_V5
    cmp qword ptr [r12+BR_SHAPE],BR_BOUND
    jne .Lix_match_rule
    lea rbx,[rip+.Lbound_rhs]
.endif
    jmp .Lix_match_rule
.Ldc_reflect_type:
    lea rbx,[rip+.Ldc_reflect_elim_type]
.ifdef CACHE_V5
    cmp qword ptr [r12+BR_SHAPE],BR_BOUND
    jne .Lix_match_elim
    lea rbx,[rip+.Lbound_elim]
.endif
    jmp .Lix_match_elim

.ifdef CACHE_V5
.include "cache-bound.inc"
.include "cache-image.inc"
.endif
