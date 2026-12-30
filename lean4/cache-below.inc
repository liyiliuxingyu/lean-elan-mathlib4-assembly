# SPDX-License-Identifier: Apache-2.0
# Lean 4.39 history predicate for a checked two-constructor order R.
# Match the entire declaration over N, R, refl, step and succ. None of
# these constants is recognized by spelling. No computational rules are
# admitted for the erased recursor, whose motive must land in Prop.
#
# P n = (m : N) -> R n m -> Prop
# B : (n : N) -> (p : P n) -> (m : N) -> R n m -> Prop
# base : B n p n (refl n)
# more : B n p m h -> p m h -> B n p (succ m) (step n m h)

.section .rodata
.macro below_prefix
    .byte IX_PI,IX_NAT
    .byte IX_PI,IX_PI,IX_NAT,IX_PI,IX_APP,IX_APP,IX_ORDER,1,0,IX_P
.endm
.macro below_rel n,m
    .byte IX_APP,IX_APP,IX_ORDER,\n,\m
.endm
.macro below_pred n,p,m,h
    .byte IX_APP,IX_APP,IX_APP,IX_APP,IX_BRANCH,\n,\p,\m,\h
.endm
.macro below_step n,m,h
    .byte IX_APP,IX_APP,IX_APP,IX_STEP,\n,\m,\h
.endm
.Lbelow_type:
    below_prefix
    .byte IX_PI,IX_NAT,IX_PI
    below_rel 2,0
    .byte IX_P
.Lbelow_base:
    below_prefix
    .byte IX_APP,IX_APP,IX_APP,IX_APP,IX_BRANCH,1,0,1
    .byte IX_APP,IX_REFL,1
.Lbelow_more:
    below_prefix
    .byte IX_PI,IX_NAT,IX_PI
    below_rel 2,0
    .byte IX_PI
    below_pred 3,2,1,0
    .byte IX_PI,IX_APP,IX_APP,3,2,1
    .byte IX_APP,IX_APP,IX_APP,IX_APP,IX_BRANCH,5,4,IX_APP,IX_SUCC,3
    below_step 5,3,2
.Lbelow_elim:
    below_prefix
    # Q : (m : N) -> (h : R n m) -> B n p m h -> Prop
    .byte IX_PI,IX_PI,IX_NAT,IX_PI
    below_rel 2,0
    .byte IX_PI
    below_pred 3,2,1,0
    .byte IX_P
    # Q n (refl n) (base n p)
    .byte IX_PI,IX_APP,IX_APP,IX_APP,0,2,IX_APP,IX_REFL,2
    .byte IX_APP,IX_APP,IX_FIRST,2,1
    # m, h, b, v, induction hypothesis at b
    .byte IX_PI,IX_PI,IX_NAT,IX_PI
    below_rel 4,0
    .byte IX_PI
    below_pred 5,4,1,0
    .byte IX_PI,IX_APP,IX_APP,5,2,1
    .byte IX_PI,IX_APP,IX_APP,IX_APP,5,3,2,1
    # Q (succ m) (step n m h) (more n p m h b v)
    .byte IX_APP,IX_APP,IX_APP,6,IX_APP,IX_SUCC,4
    below_step IX_VAR8,4,3
    .byte IX_APP,IX_APP,IX_APP,IX_APP,IX_APP,IX_APP,IX_SECOND,IX_VAR8,7,4,3,2,1
    # m, h, b -> Q m h b
    .byte IX_PI,IX_NAT,IX_PI
    below_rel 5,0
    .byte IX_PI
    below_pred 6,5,1,0
    .byte IX_APP,IX_APP,IX_APP,5,2,1,0

.text
.Lbelow_new:
    cmp qword ptr [rip+.Lchecking_field],0
    jne .Lix_bad
    cmp qword ptr [rax+16],5           # two parameters
    jne .Lix_bad
    cmp qword ptr [rax+48],1           # no nested families
    jne .Lix_bad
    cmp word ptr [rax+56],1            # recursive and safe
    jne .Lix_bad
    cmp byte ptr [rax+58],1            # impredicative
    jne .Lix_bad
    cmp dword ptr [rax+59],0           # no K, projection, eta or large elimination
    jne .Lix_bad
    mov rdx,[r12+BR_NAME]
    lea r12,[r13+XI_LOCAL]             # a lookup may allocate a branch slot
    mov rdi,r12
    mov ecx,BR_BYTES/8
    xor eax,eax
    rep stosq
    mov [r12+BR_VIEW],r14
    mov [r12+BR_NAME],rdx
    mov qword ptr [r12+BR_PARAMS],5
    mov qword ptr [r12+BR_RECURSIVE],1
    mov qword ptr [r12+BR_SHAPE],BR_BELOW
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
    lea rbx,[rip+.Lbelow_type]
    br_publish BR_TYPE
    br_constructor_info 0
    cmp qword ptr [rax+40],1
    jne .Lix_bad
    lea rbx,[rip+.Lbelow_base]
    br_publish BR_LEFT
    br_constructor_info 1
    cmp qword ptr [rax+40],9
    jne .Lix_bad
    lea rbx,[rip+.Lbelow_more]
    br_publish BR_RIGHT
    jmp .Ldc_commit

# The third constructor slot is unused by this two-constructor shape.
# Cache the checked parent descriptor and the serialized name in this view.
.Lbelow_order:
    mov rcx,[rax+8]
    mov rdx,[r12+BR_THIRD]
    test rdx,rdx
    jz .Lbelow_bind
    cmp [r12+BR_THIRD_NAME],rcx
    jne .Lix_expr_fail
    mov rdi,[rdx+BR_TYPE]
    jmp .Lix_retain
.Lbelow_bind:
    lea rdi,[r13+XI_LOCAL]
    cmp r12,rdi
    jne .Lix_expr_fail
    mov [r12+BR_THIRD_NAME],rcx
    mov rdi,rax
    mov esi,255
    mov edx,REQUIRE_ORDER
    call .Lreference
    test rax,rax
    jz .Lix_expr_fail
    mov [rsp+24],rax
    mov rcx,[rip+.Lbranches]
    lea rdx,[rip+.Lbranches+8]
1:  test rcx,rcx
    jz .Lix_expr_fail
    cmp [rdx+BR_TYPE],rax
    je 2f
    add rdx,BR_BYTES
    dec rcx
    jmp 1b
2:  cmp qword ptr [rdx+BR_SHAPE],BR_ORDER
    jne .Lix_expr_fail
    mov rcx,[rdx+BR_DATA]
    cmp rcx,[r12+BR_DATA]
    jne .Lix_expr_fail
    mov rcx,[rdx+BR_PRED]
    cmp rcx,[r12+BR_PRED]
    jne .Lix_expr_fail
    mov [r12+BR_THIRD],rdx
    jmp .Lix_expr_done

.Lbelow_ctor:
    mov rdi,rax
    mov esi,255
    mov edx,REQUIRE_CTOR
    mov qword ptr [rip+.Lchecking_field],1
    call .Lreference
    mov qword ptr [rip+.Lchecking_field],0
    test rax,rax
    jz .Lix_expr_fail
    mov [rsp+24],rax
    mov rdx,[r12+BR_THIRD]
    test rdx,rdx
    jz .Lix_expr_fail
    mov ecx,[rsp+8]
    sub ecx,IX_REFL
    cmp rax,[rdx+BR_LEFT+rcx*8]
    jne .Lix_expr_fail
    jmp .Lix_expr_done

.Lbelow_rules:
    cmp qword ptr [rbx+32],5             # two indices
    jne .Lix_bad
    cmp qword ptr [rbx+40],3             # one motive
    jne .Lix_bad
    cmp qword ptr [rbx+48],5             # two minor premises
    jne .Lix_bad
    cmp qword ptr [rbx+56],1             # no computation rules
    jne .Lix_bad
    cmp word ptr [rbx+64],0
    jne .Lix_bad
    mov rax,[r13+XI_CV]
    mov rsi,[rax+24]
    lea rbx,[rip+.Lbelow_elim]
    jmp .Lix_match_elim
