# SPDX-License-Identifier: Apache-2.0
# Indexed proof family on a previously checked Peano type N.
# LE : N -> N -> Prop, fixed first parameter, varying second index.
# refl n : LE n n
# step n m h : LE n (succ m)  where h : LE n m
# The domain and successor must belong to the same declaration.
.section .rodata
.Lle_type:
    .byte IX_PI,IX_NAT,IX_PI,IX_NAT,IX_P
.Lle_refl:
    .byte IX_PI,IX_NAT,IX_APP,IX_APP,IX_BRANCH,0,0
.Lle_step:
    .byte IX_PI,IX_NAT,IX_PI,IX_NAT,IX_PI,IX_APP,IX_APP,IX_BRANCH,1,0
    .byte IX_APP,IX_APP,IX_BRANCH,2,IX_APP,IX_SUCC,1
.macro le_cases binder
    .byte \binder,IX_NAT
    .byte \binder,IX_PI,IX_NAT,IX_PI,IX_APP,IX_APP,IX_BRANCH,1,0,IX_P
    .byte \binder,IX_APP,IX_APP,0,1,IX_APP,IX_FIRST,1
    .byte \binder,IX_PI,IX_NAT,IX_PI,IX_APP,IX_APP,IX_BRANCH,3,0
    .byte IX_PI,IX_APP,IX_APP,3,1,0
    .byte IX_APP,IX_APP,4,IX_APP,IX_SUCC,2,IX_APP,IX_APP,IX_APP,IX_SECOND,5,2,1
.endm
.Lle_elim:
    le_cases IX_PI
    .byte IX_PI,IX_NAT,IX_PI,IX_APP,IX_APP,IX_BRANCH,4,0,IX_APP,IX_APP,4,1,0
.ifndef CACHE_V5
.Lle_left:
    le_cases IX_LAM
    .byte 1
.Lle_right:
    le_cases IX_LAM
    .byte IX_LAM,IX_NAT,IX_LAM,IX_APP,IX_APP,IX_BRANCH,4,0
    .byte IX_APP,IX_APP,IX_APP,2,1,0
    .byte IX_APP,IX_APP,IX_APP,IX_APP,IX_APP,IX_APP,IX_LE_SELF,5,4,3,2,1,0
.endif

.text
# The first resolution can itself allocate a branch descriptor. Only
# commit our local copy after both constructors have been validated.
.Lle_new:
    cmp qword ptr [rip+.Lchecking_field],0
    jne .Lix_bad
    cmp qword ptr [rax+16],3
    jne .Lix_bad
    cmp qword ptr [rax+48],1
    jne .Lix_bad
    cmp word ptr [rax+56],1              # recursive and safe
    jne .Lix_bad
.ifdef CACHE_V5
    cmp byte ptr [rax+58],1              # impredicative
    jne .Lix_bad
    cmp dword ptr [rax+59],0             # no K, projection, eta or large elimination
.else
    cmp byte ptr [rax+58],0
.endif
    jne .Lix_bad
    mov rdx,[r12+BR_NAME]
    lea r12,[r13+XI_LOCAL]
    mov rdi,r12
    mov ecx,BR_BYTES/8
    xor eax,eax
    rep stosq
    mov [r12+BR_VIEW],r14
    mov [r12+BR_NAME],rdx
    mov qword ptr [r12+BR_PARAMS],3
    mov qword ptr [r12+BR_RECURSIVE],1
    mov qword ptr [r12+BR_SHAPE],BR_ORDER
    mov rax,[r13+XI_IND]
    mov rsi,[rax+32]
    call .Lsingleton_ptr
    cmp rax,[r12+BR_NAME]
    jne .Lix_bad
    mov rax,[r13+XI_IND]
    mov rsi,[rax+40]
    call .Lbr_pair
    test rax,rax
    jz .Lix_bad
    mov [r12+BR_LEFT_NAME],rax
    mov [r12+BR_RIGHT_NAME],rdx
    mov rax,[r13+XI_IND_CV]
    mov rsi,[rax+24]
    lea rbx,[rip+.Lle_type]
    br_publish BR_TYPE
    br_constructor_info 0
    cmp qword ptr [rax+40],1
    jne .Lix_bad
    lea rbx,[rip+.Lle_refl]
    br_publish BR_LEFT
    br_constructor_info 1
    cmp qword ptr [rax+40],5
    jne .Lix_bad
    lea rbx,[rip+.Lle_step]
    br_publish BR_RIGHT
    jmp .Ldc_commit

# Enter from .Lix_const after checking the empty universe list. The
# serialized name is local to this module. The canonical key is global.
.Lle_nat:
    mov rcx,[rax+8]
    mov rdi,[r12+BR_DATA]
    test rdi,rdi
    jz .Lle_bind
    cmp [r12+BR_DATA_NAME],rcx
    jne .Lix_expr_fail
    jmp .Lix_retain
.Lle_bind:
    lea rdi,[r13+XI_LOCAL]
    cmp r12,rdi
    jne .Lix_expr_fail
    mov [r12+BR_DATA_NAME],rcx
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
.Lle_search:
    test rcx,rcx
    jz .Lix_expr_fail
    cmp [rdx+BR_TYPE],rax
    je .Lle_found
    add rdx,BR_BYTES
    dec rcx
    jmp .Lle_search
.Lle_found:
    cmp qword ptr [rdx+BR_PARAMS],1
    jne .Lix_expr_fail
    cmp qword ptr [rdx+BR_SHAPE],0
    jne .Lix_expr_fail
    cmp qword ptr [rdx+BR_RECURSIVE],1
    jne .Lix_expr_fail
    mov [r12+BR_DATA],rax
    mov rcx,[rdx+BR_RIGHT]
    mov [r12+BR_PRED],rcx                # verified successor key
    jmp .Lix_expr_done

.Lle_succ:
    mov rcx,[rax+8]
    cmp qword ptr [r12+BR_PRED_NAME],0
    je .Lle_bind_succ
    cmp [r12+BR_PRED_NAME],rcx
    jne .Lix_expr_fail
    mov rdi,[r12+BR_PRED]
    jmp .Lix_retain
.Lle_bind_succ:
    lea rdi,[r13+XI_LOCAL]
    cmp r12,rdi
    jne .Lix_expr_fail
    mov [r12+BR_PRED_NAME],rcx
    mov rdi,rax
    mov esi,255
    mov edx,REQUIRE_CTOR
    mov qword ptr [rip+.Lchecking_field],1
    call .Lreference
    mov qword ptr [rip+.Lchecking_field],0
    test rax,rax
    jz .Lix_expr_fail
    mov [rsp+24],rax
    cmp rax,[r12+BR_PRED]
    jne .Lix_expr_fail
    jmp .Lix_expr_done

.Lle_rec:
    cmp qword ptr [rbp+NARGS],0
    jne .Lix_bad
    cmp rsi,1
    jne .Lix_bad
.ifdef CACHE_V5
    mov qword ptr [r13+XI_ARITY],0       # erased proof rules, no reduction
.else
    mov qword ptr [r13+XI_ARITY],6
.endif
    jmp .Lix_intern

.Lle_rules:
    cmp qword ptr [rbx+32],3             # one index
    jne .Lix_bad
    cmp qword ptr [rbx+40],3
    jne .Lix_bad
    cmp qword ptr [rbx+48],5
    jne .Lix_bad
    cmp word ptr [rbx+64],0
    jne .Lix_bad
    mov rsi,[rbx+56]
.ifdef CACHE_V5
    cmp rsi,1
    jne .Lix_bad
.else
    call .Lbr_pair
    test rax,rax
    jz .Lix_bad
    mov [r13+XI_IND],rdx
    mov rsi,rax
    br_rule_header 0
    cmp qword ptr [rax+16],1
    jne .Lix_bad
    lea rbx,[rip+.Lle_left]
    call .Lix_expr
    test rax,rax
    jz .Lix_bad
    mov rdi,rax
    call lean_dec
    mov rsi,[r13+XI_IND]
    br_rule_header 1
    cmp qword ptr [rax+16],5
    jne .Lix_bad
    lea rbx,[rip+.Lle_right]
    call .Lix_expr
    test rax,rax
    jz .Lix_bad
    mov rdi,rax
    call lean_dec
.endif
    mov rax,[r13+XI_CV]
    mov rsi,[rax+24]
    lea rbx,[rip+.Lle_elim]
    jmp .Lix_match_elim
.ifndef CACHE_V5
.Lle_self:
    mov rcx,[r13+XI_REQ]
    cmp [rax+8],rcx
    jne .Lix_expr_fail
    mov edi,1                            # placeholder in a discarded RHS
    call lean_expr_mk_bvar
    jmp .Lix_expr_done
.endif
