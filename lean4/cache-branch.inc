# SPDX-License-Identifier: Apache-2.0
# Finite nonrecursive declarations and a zero/successor family.
# T : Type                      A B : T
# S : Prop -> Prop -> Prop      L : P -> S P Q   R : Q -> S P Q
# Rebuild the complete telescopes. No name identifies a built-in type.

.section .rodata
.Lbr_bit_type:
    .byte IX_TYPE0
.Lbr_bit_ctor:
    .byte IX_BRANCH
.macro br_bit_cases binder
    .byte \binder,IX_PI,IX_BRANCH,IX_V
    .byte \binder,IX_APP,0,IX_FIRST
    .byte \binder,IX_APP,1,IX_SECOND
.endm
.Lbr_bit_elim:
    br_bit_cases IX_PI
    .byte IX_PI,IX_BRANCH, IX_APP,3,0
.Lbr_bit_left:
    br_bit_cases IX_LAM
    .byte 1
.Lbr_bit_right:
    br_bit_cases IX_LAM
    .byte 0

.Lbr_prop_type:
    .byte IX_PI,IX_P, IX_PI,IX_P, IX_P
.Lbr_left_ctor:
    .byte IX_PI,IX_P, IX_PI,IX_P, IX_PI,1, IX_APP,IX_APP,IX_BRANCH,2,1
.Lbr_right_ctor:
    .byte IX_PI,IX_P, IX_PI,IX_P, IX_PI,0, IX_APP,IX_APP,IX_BRANCH,2,1
.macro br_prop_cases binder
    .byte \binder,IX_P, \binder,IX_P
    .byte \binder,IX_PI,IX_APP,IX_APP,IX_BRANCH,1,0,IX_P
    .byte \binder,IX_PI,2, IX_APP,1, IX_APP,IX_APP,IX_APP,IX_FIRST,3,2,0
    .byte \binder,IX_PI,2, IX_APP,2, IX_APP,IX_APP,IX_APP,IX_SECOND,4,3,0
.endm
.Lbr_prop_elim:
    br_prop_cases IX_PI
    .byte IX_PI,IX_APP,IX_APP,IX_BRANCH,4,3, IX_APP,3,0
.ifndef CACHE_V5
.Lbr_prop_left:
    br_prop_cases IX_LAM
    .byte IX_LAM,4, IX_APP,2,0
.Lbr_prop_right:
    br_prop_cases IX_LAM
    .byte IX_LAM,3, IX_APP,1,0
.endif
.text

# RSI points into the serialized image. Return exactly two different
# non-scalar values in RAX, RDX. Never dereference a serialized address.
.Lbr_pair:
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
    call .Lsingleton_ptr
    test rax,rax
    jz .Lbr_pair_bad
    mov rdx,rax
    mov rax,[rsp]
    cmp rax,rdx
    jne .Lbr_pair_done
.Lbr_pair_bad:
    xor eax,eax
.Lbr_pair_done:
    add rsp,8
    ret

.macro br_publish slot
    call .Lix_expr
    test rax,rax
    jz .Lix_bad
    mov rdi,rax
    call .Linsert_global
    test rax,rax
    jz .Lix_bad
    mov [r12+\slot],rax
.endm

.macro br_constructor_info index
    mov rsi,[r12+BR_LEFT_NAME+8*\index]
    call .Lunique_member
    test rax,rax
    jz .Lix_bad
    cmp byte ptr [rax+7],6
    jne .Lix_bad
    mov rdi,rax
    call .Lparts
    test rax,rax
    jz .Lix_bad
    mov rcx,[rdx+8]
    cmp rcx,[r12+BR_LEFT_NAME+8*\index]
    jne .Lix_bad
    cmp qword ptr [rdx+16],1
    jne .Lix_bad
    mov rcx,[rax+16]
    cmp rcx,[r12+BR_NAME]
    jne .Lix_bad
    cmp qword ptr [rax+24],2*\index+1
    jne .Lix_bad
    mov rcx,[r12+BR_PARAMS]
    cmp [rax+32],rcx
    jne .Lix_bad
    cmp byte ptr [rax+48],0
    jne .Lix_bad
    mov rsi,[rdx+24]
.endm

.macro br_constructor index,side
    br_constructor_info \index
    lea rbx,[rip+.Lbr_bit_ctor]
    cmp rcx,1
    jne 1f
.if \index == 0
    cmp qword ptr [rax+40],3
    jne 6f
    cmp qword ptr [r12+BR_SHAPE],0
    jne .Lix_bad
    cmp qword ptr [r12+BR_RECURSIVE],0
    jne .Lix_bad
    cmp qword ptr [rip+.Lchecking_field],0
    jne .Lix_bad
    # A nested lookup may consume this global slot. Keep the candidate
    # private until both field telescopes agree on an external data type.
    mov r10,rsi
    mov rsi,r12
    lea r12,[r13+XI_LOCAL]
    mov rdi,r12
    mov ecx,BR_BYTES/8
    rep movsq
    mov rsi,r10
    mov qword ptr [r12+BR_SHAPE],BR_PAYLOAD
    mov qword ptr [r12+BR_DATA_NAME],0
    mov qword ptr [r12+BR_DATA],0
    lea rbx,[rip+.Lpayload_ctor]
    jmp 2f
6:
.endif
.if \index == 1
    cmp qword ptr [r12+BR_SHAPE],BR_PAYLOAD
    jne 6f
    cmp qword ptr [rax+40],3
    jne .Lix_bad
    lea rbx,[rip+.Lpayload_ctor]
    jmp 2f
6:
    cmp qword ptr [r12+BR_RECURSIVE],1
    jne 5f
    cmp qword ptr [rax+40],3
    jne .Lix_bad
    lea rbx,[rip+.Lpe_succ]
    jmp 2f
5:
.endif
    cmp qword ptr [rax+40],1
    jne .Lix_bad
    jmp 2f
1:
    cmp rcx,3
    jne 3f
    lea rbx,[rip+.Ldc_\side\()_ctor]
.if \index == 0
    cmp qword ptr [r12+BR_RIGHT_NAME],0
    jne 4f
    cmp qword ptr [rax+40],5
    jne .Lix_bad
    lea rbx,[rip+.Ldc_reflect_ctor]
.ifdef CACHE_V5
    cmp qword ptr [r12+BR_SHAPE],BR_BOUND
    jne 2f
    lea rbx,[rip+.Lbound_ctor]
.endif
    jmp 2f
.endif
4:
    cmp qword ptr [rax+40],3
    jne .Lix_bad
    jmp 2f
3:
    cmp qword ptr [rax+40],3
    jne .Lix_bad
    lea rbx,[rip+.Lbr_\side\()_ctor]
2:
    br_publish BR_LEFT+8*\index
.endm

# Use the existing template frame, interner, and cleanup paths. The
# environment owns the constants even if a later constructor fails.
.Lbranch_symbol:
    push rbx
    push r12
    push r13
    sub rsp,XI_FRAME
    mov r13,rsp
    mov qword ptr [r13+XI_KIND],J_SUM
    mov qword ptr [r13+XI_W],0
.ifdef CACHE_V5
    mov qword ptr [r13+XI_X],0        # nullary families also use .Lix_find
.endif
    mov qword ptr [r13+XI_V],1
    call .Lparts
    test rax,rax
    jz .Lix_bad
    mov [r13+XI_VAL],rax
    mov [r13+XI_CV],rdx
    mov rcx,[rdx+8]
    mov [r13+XI_REQ],rcx
    cmp qword ptr [rbp+RESULT_KIND],5
    je .Lbr_ind
    mov rsi,[rax+16]
    cmp qword ptr [rbp+RESULT_KIND],6
    je .Lbr_parent
    cmp qword ptr [rbp+RESULT_KIND],7
    jne .Lix_bad
    call .Lsingleton_ptr
    test rax,rax
    jz .Lix_bad
    mov rsi,rax
.Lbr_parent:
    mov [r13+XI_PARENT],rsi
    call .Lunique_member
    test rax,rax
    jz .Lix_bad
    cmp byte ptr [rax+7],5
    jne .Lix_bad
    mov rdi,rax
    call .Lparts
    test rax,rax
    jz .Lix_bad
    mov rcx,[rdx+8]
    cmp rcx,[r13+XI_PARENT]
    jne .Lix_bad
.Lbr_ind:
    cmp qword ptr [rdx+16],1
    jne .Lix_bad
    mov [r13+XI_IND],rax
    mov [r13+XI_IND_CV],rdx
.ifdef CACHE_V5
    # A history predicate may only ask for an order on one index.
    # Exclude another history predicate before any recursive lookup.
    cmp qword ptr [rbp+REQUIRE_RECORD],REQUIRE_ORDER
    jne 1f
    cmp qword ptr [rbp+RESULT_KIND],5
    jne .Lix_bad
    cmp qword ptr [rax+16],3
    jne .Lix_bad
    cmp qword ptr [rax+24],3
    jne .Lix_bad
    mov qword ptr [rbp+REQUIRE_RECORD],REQUIRE_DATA
1:  cmp qword ptr [rax+24],3
    je .Lbr_two_or_more
.endif
    cmp qword ptr [rax+16],1
    je .Lz_mono
.Lbr_two_or_more:
    mov rcx,[rdx+8]
    mov r8,[rip+.Lbranches]
    lea r12,[rip+.Lbranches+8]
.Lbr_find:
    test r8,r8
    jz .Lbr_new
    cmp [r12+BR_VIEW],r14
    jne .Lbr_next
    cmp [r12+BR_NAME],rcx
    je .Lbr_pick
.Lbr_next:
    add r12,BR_BYTES
    dec r8
    jmp .Lbr_find
.Lbr_new:
.ifdef STRUCTURE_CHECK
    st_reserved rcx,.Lix_bad
.endif
    cmp qword ptr [rip+.Lbranches],BR_LIMIT
    jae .Lix_bad
    mov [r12+BR_VIEW],r14
    mov [r12+BR_NAME],rcx
    mov qword ptr [r12+BR_SHAPE],0
    mov qword ptr [r12+BR_THIRD_NAME],0
    mov qword ptr [r12+BR_THIRD],0
.ifdef CACHE_V5
    cmp qword ptr [rax+16],1
    jne 1f
    cmp qword ptr [rax+24],3
    je .Limage_new
1:  cmp qword ptr [rax+24],5
    je .Lbelow_new
.endif
    cmp qword ptr [rax+24],3
    je .Lle_new
    cmp qword ptr [rax+24],1         # no indices
    jne .Lix_bad
    cmp qword ptr [rax+48],1         # no nested inductives
    jne .Lix_bad
    movzx ecx,word ptr [rax+56]      # recursion flag, unsafe flag
    cmp ecx,1
    ja .Lix_bad
    mov [r12+BR_RECURSIVE],rcx
    test ecx,ecx
    jz .Lbr_safe
    cmp qword ptr [rax+16],1         # only parameterless recursion
    jne .Lix_bad
.Lbr_safe:
    cmp byte ptr [rax+58],0
    jne .Lix_bad
    mov rcx,[rax+16]
    mov [r12+BR_PARAMS],rcx
    cmp rcx,1
    je .Lbr_bit
    cmp rcx,3
    je .Ldc_new
    cmp rcx,5
    jne .Lix_bad
.ifdef CACHE_V5
    cmp dword ptr [rax+59],0         # no K, projections, eta, or large elimination
    jne .Lix_bad
.endif
    lea rbx,[rip+.Lbr_prop_type]
    jmp .Lbr_lists
.Lbr_bit:
.ifdef CACHE_V5
    cmp dword ptr [rax+59],0x01000000
    jne .Lix_bad
.endif
    lea rbx,[rip+.Lbr_bit_type]
.Lbr_lists:
    mov rsi,[rax+32]
    call .Lsingleton_ptr
    cmp rax,[r12+BR_NAME]
    jne .Lix_bad
    mov rax,[r13+XI_IND]
    mov rsi,[rax+40]
    call .Lbr_pair
    test rax,rax
    jz .Lthree_try
.Lbr_named:
    mov [r12+BR_LEFT_NAME],rax
    mov [r12+BR_RIGHT_NAME],rdx
    mov rax,[r13+XI_IND_CV]
    mov rsi,[rax+24]
    br_publish BR_TYPE
    br_constructor 0,left
    br_constructor 1,right
    cmp qword ptr [r12+BR_SHAPE],BR_PAYLOAD
    je .Ldc_commit
    cmp qword ptr [r12+BR_SHAPE],BR_ENUM
    je .Lthree_ctor
.Lbr_commit:
    inc qword ptr [rip+.Lbranches]
.Lbr_pick:
.ifdef CACHE_V5
    cmp qword ptr [r12+BR_SHAPE],BR_IMAGE
    je .Limage_pick
.endif
    cmp qword ptr [rbp+REQUIRE_RECORD],REQUIRE_DATA
    je .Lbr_select                     # the caller also checks the descriptor
    cmp qword ptr [rbp+REQUIRE_RECORD],0
    je .Lbr_select
    cmp qword ptr [r12+BR_PARAMS],3
    jne .Lix_bad
    cmp qword ptr [r12+BR_RIGHT_NAME],0
    jne .Lix_bad
.Lbr_select:
    cmp qword ptr [rbp+RESULT_KIND],7
    je .Lbr_recursor
    cmp qword ptr [rbp+NARGS],0
    jne .Lix_bad
    mov rax,[r12+BR_TYPE]
    cmp qword ptr [rbp+RESULT_KIND],5
    je .Lix_done
    mov rcx,[r13+XI_REQ]
    mov rax,[r12+BR_LEFT]
    cmp rcx,[r12+BR_LEFT_NAME]
    je .Lix_done
    mov rax,[r12+BR_RIGHT]
    cmp rcx,[r12+BR_RIGHT_NAME]
    je .Lix_done
    cmp qword ptr [r12+BR_SHAPE],BR_ENUM
    jne .Lix_bad
    mov rax,[r12+BR_THIRD]
    cmp rcx,[r12+BR_THIRD_NAME]
    jne .Lix_bad
    jmp .Lix_done

.Lbr_recursor:
    mov rax,[r13+XI_CV]
    mov rsi,[rax+16]
    cmp qword ptr [r12+BR_PARAMS],3
    jne 1f
    cmp qword ptr [r12+BR_SHAPE],BR_ORDER
    je .Lle_rec
    jmp .Ldc_rec
1:
    cmp qword ptr [r12+BR_PARAMS],1
    je .Lbr_bit_rec
    cmp qword ptr [rbp+NARGS],0      # Prop motives only
    jne .Lix_bad
    cmp rsi,1
    jne .Lix_bad
.ifdef CACHE_V5
    mov qword ptr [r13+XI_ARITY],0   # this snapshot stores no computation rules
.else
    mov qword ptr [r13+XI_ARITY],6
.endif
    jmp .Lix_intern
.Lbr_bit_rec:
    cmp qword ptr [rbp+NARGS],1
    jne .Lix_bad
    call .Lix_one_param
    test rax,rax
    jz .Lix_bad
    mov [r13+XI_VLABEL],rax
    mov rax,[rbp+ARGS]
    mov [r13+XI_V],rax
    mov qword ptr [r13+XI_ARITY],4
    cmp qword ptr [r12+BR_SHAPE],BR_ENUM
    jne .Lix_intern
    mov qword ptr [r13+XI_ARITY],5
    jmp .Lix_intern

.macro br_rule_header index
    mov rdi,r14
    mov edx,32
    call mathlib_olean_object
    test rax,rax
    jz .Lix_bad
    cmp dword ptr [rax+4],0x00030020
    jne .Lix_bad
    mov rcx,[rax+8]
    cmp rcx,[r12+BR_LEFT_NAME+8*\index]
    jne .Lix_bad
    mov rsi,[rax+24]
.endm

.macro br_match_rule index,side
    br_rule_header \index
    cmp qword ptr [r12+BR_SHAPE],BR_PAYLOAD
    jne 5f
    cmp qword ptr [rax+16],3
    jne .Lix_bad
    lea rbx,[rip+.Lpayload_\side]
    jmp 2f
5:
    lea rbx,[rip+.Lbr_bit_\side]
    cmp qword ptr [r12+BR_RECURSIVE],1
    jne 4f
    cmp qword ptr [rax+16],2*\index+1
    jne .Lix_bad
    lea rbx,[rip+.Lpe_\side]
    jmp 2f
4:
    cmp qword ptr [r12+BR_PARAMS],3
    jne 3f
    cmp qword ptr [rax+16],3
    jne .Lix_bad
    lea rbx,[rip+.Ldc_\side\()_rule]
    jmp 2f
3:
.ifndef CACHE_V5
    cmp qword ptr [r12+BR_PARAMS],1
    je 1f
    cmp qword ptr [rax+16],3
    jne .Lix_bad
    lea rbx,[rip+.Lbr_prop_\side]
    jmp 2f
.endif
1:
    cmp qword ptr [rax+16],1
    jne .Lix_bad
2:
    call .Lix_expr
    test rax,rax
    jz .Lix_bad
    mov rdi,rax
    call lean_dec
.endm

.Lbr_elim:
    mov rcx,[r12+BR_PARAMS]
    cmp [rbx+24],rcx
    jne .Lix_bad
.ifdef CACHE_V5
    cmp qword ptr [r12+BR_SHAPE],BR_IMAGE
    je .Limage_eliminator
    cmp qword ptr [r12+BR_SHAPE],BR_BELOW
    je .Lbelow_rules
.endif
    cmp qword ptr [r12+BR_SHAPE],BR_ORDER
    je .Lle_rules
    cmp qword ptr [rbx+32],1
    jne .Lix_bad
    cmp qword ptr [rbx+40],3
    jne .Lix_bad
    cmp word ptr [rbx+64],0
    jne .Lix_bad
    cmp qword ptr [r12+BR_SHAPE],BR_ENUM
    je .Lthree_elim
    cmp qword ptr [rbx+48],5
    jne .Lix_bad
    mov rsi,[rbx+56]
.ifdef CACHE_V5
    cmp rcx,5
    jne .Lbr_check_pair
    cmp rsi,1
    jne .Lix_bad
    jmp .Lbr_match_type
.endif
.Lbr_check_pair:
    call .Lbr_pair
    test rax,rax
    jz .Lix_bad
    mov [r13+XI_IND],rdx
    mov rsi,rax
    br_match_rule 0,left
    mov rsi,[r13+XI_IND]
    br_match_rule 1,right
.Lbr_match_type:
    mov rax,[r13+XI_CV]
    mov rsi,[rax+24]
    lea rbx,[rip+.Lpayload_elim]
    cmp qword ptr [r12+BR_SHAPE],BR_PAYLOAD
    je .Lix_match_elim
    lea rbx,[rip+.Lpe_elim]
    cmp qword ptr [r12+BR_RECURSIVE],1
    je .Lix_match_elim
    lea rbx,[rip+.Lbr_bit_elim]
    cmp qword ptr [r12+BR_PARAMS],1
    je .Lix_match_elim
    lea rbx,[rip+.Ldc_elim]
    cmp qword ptr [r12+BR_PARAMS],3
    je .Lix_match_elim
    lea rbx,[rip+.Lbr_prop_elim]
    jmp .Lix_match_elim
