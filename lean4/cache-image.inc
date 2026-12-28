# SPDX-License-Identifier: Apache-2.0
# Propositions indexed by a checked sum with a common payload.
#   T : Type                 left right : D -> T
#   R : T -> Prop            intro : (x : D) -> R (tag x)
# tag is exactly one constructor of T. No spelling identifies these objects.
# The v5 proposition eliminator is proof-only. No K or reduction rule.
.section .rodata
.Limage_type:
    .byte IX_PI,IX_IMAGE_SUM,IX_P
.Limage_ctor:
    .byte IX_PI,IX_IMAGE_DOMAIN,IX_APP,IX_BRANCH,IX_APP,IX_IMAGE_TAG,0
.Limage_elim:
    .byte IX_PI,IX_PI,IX_IMAGE_SUM,IX_PI,IX_APP,IX_BRANCH,0,IX_P
    .byte IX_PI,IX_PI,IX_IMAGE_DOMAIN
    .byte IX_APP,IX_APP,1,IX_APP,IX_IMAGE_TAG,0,IX_APP,IX_FIRST,0
    .byte IX_PI,IX_IMAGE_SUM,IX_PI,IX_APP,IX_BRANCH,0,IX_APP,IX_APP,3,1,0
.bss
.balign 8
.Lchecking_image: .skip 8
.text

# First validate the inductive header. The caller has checked the empty
# universe list and the parameter and index counts. A nested reference can
# append to the global tables. Keep this descriptor private until complete.
.Limage_new:
    cmp qword ptr [rip+.Lchecking_image],0
    jne .Lix_bad
    cmp qword ptr [rbp+REQUIRE_RECORD],0
    jne .Lix_bad
    cmp qword ptr [rax+48],1
    jne .Lix_bad
    cmp dword ptr [rax+56],0x00010000   # safe nonrecursive proposition
    jne .Lix_bad
    cmp word ptr [rax+60],0             # no projections or eta
    jne .Lix_bad
    cmp byte ptr [rax+62],0             # no elimination into data
    jne .Lix_bad
    lea r12,[r13+XI_LOCAL]
    mov rdi,r12
    xor eax,eax
    mov ecx,BR_BYTES/8
    rep stosq
    mov [r12+BR_VIEW],r14
    mov qword ptr [r12+BR_SHAPE],BR_IMAGE
    mov qword ptr [r12+BR_PARAMS],1
    mov rdx,[r13+XI_IND_CV]
    mov rax,[rdx+8]
    mov [r12+BR_NAME],rax
    mov rax,[r13+XI_IND]
    mov rsi,[rax+32]
    call .Lsingleton_ptr
    cmp rax,[r12+BR_NAME]
    jne .Lix_bad
    mov rax,[r13+XI_IND]
    mov rsi,[rax+40]
    call .Lsingleton_ptr
    test rax,rax
    jz .Lix_bad
    cmp rax,[r12+BR_NAME]
    je .Lix_bad
    mov [r12+BR_LEFT_NAME],rax
    mov rdx,[r13+XI_IND_CV]
    mov rsi,[rdx+24]
    lea rbx,[rip+.Limage_type]
    br_publish BR_TYPE
    br_constructor_info 0
    cmp qword ptr [rax+40],3
    jne .Lix_bad
    lea rbx,[rip+.Limage_ctor]
    br_publish BR_LEFT
    jmp .Ldc_commit

# The descriptor never doubles as a record or a data family.
.Limage_pick:
    cmp qword ptr [rbp+REQUIRE_RECORD],0
    jne .Lix_bad
    cmp qword ptr [rbp+RESULT_KIND],7
    jne .Lbr_select
    cmp qword ptr [rbp+NARGS],0
    jne .Lix_bad
    mov rax,[r13+XI_CV]
    cmp qword ptr [rax+16],1
    jne .Lix_bad
    mov qword ptr [r13+XI_ARITY],0
    jmp .Lix_intern
.Limage_eliminator:
    cmp qword ptr [rbx+32],3
    jne .Lix_bad
    cmp qword ptr [rbx+40],3
    jne .Lix_bad
    cmp qword ptr [rbx+48],3
    jne .Lix_bad
    cmp qword ptr [rbx+56],1
    jne .Lix_bad
    cmp word ptr [rbx+64],0
    jne .Lix_bad
    mov rax,[r13+XI_CV]
    mov rsi,[rax+24]
    lea rbx,[rip+.Limage_elim]
    jmp .Lix_match_elim

# Continue .Lix_expr after a monomorphic Expr.const. Use the three
# external name slots to recognize later occurrences within this image.
# For a first reference require the exact canonical kernel pointer. This
# covers aliases of D, constructors of the wrong sum, and cyclic headers.
.Limage_constant:
    cmp qword ptr [r12+BR_SHAPE],BR_IMAGE
    jne .Lix_expr_fail
    mov rdx,[rax+8]
    cmp ecx,IX_IMAGE_SUM
    je .Limage_sum
    cmp ecx,IX_IMAGE_DOMAIN
    je .Limage_domain
    cmp ecx,IX_IMAGE_TAG
    jne .Lix_expr_fail
    mov rdi,[r12+BR_PRED]
    mov r8,[r12+BR_PRED_NAME]
    jmp .Limage_name
.Limage_sum:
    mov rdi,[r12+BR_DATA]
    mov r8,[r12+BR_DATA_NAME]
    jmp .Limage_name
.Limage_domain:
    mov rdi,[r12+BR_THIRD]
    mov r8,[r12+BR_THIRD_NAME]
.Limage_name:
    test rdi,rdi
    jz .Limage_bind
    cmp r8,rdx
    jne .Lix_expr_fail
    jmp .Lix_retain
.Limage_bind:
    lea rdi,[r13+XI_LOCAL]
    cmp r12,rdi
    jne .Lix_expr_fail
    cmp qword ptr [rip+.Lchecking_image],0
    jne .Lix_expr_fail
    mov [rsp+16],rdx
    mov rdi,rax
    mov esi,255
    mov edx,REQUIRE_DATA
    cmp ecx,IX_IMAGE_TAG
    jne 1f
    mov edx,REQUIRE_CTOR
1:
    mov qword ptr [rip+.Lchecking_image],1
    call .Lreference
    mov qword ptr [rip+.Lchecking_image],0
    test rax,rax
    jz .Lix_expr_fail
    mov ecx,[rsp+8]
    mov rdx,[rsp+16]
    cmp ecx,IX_IMAGE_SUM
    jne .Limage_member
    mov rcx,[rip+.Lbranches]
    lea r8,[rip+.Lbranches+8]
.Limage_scan:
    test rcx,rcx
    jz .Limage_wrong
    cmp [r8+BR_TYPE],rax
    je .Limage_carrier
    add r8,BR_BYTES
    dec rcx
    jmp .Limage_scan
.Limage_carrier:
    cmp qword ptr [r8+BR_SHAPE],BR_PAYLOAD
    jne .Limage_wrong
    mov [r13+XI_WLABEL],r8             # borrowed until the constructor is checked
    mov [r12+BR_DATA],rax
    mov [r12+BR_DATA_NAME],rdx
    jmp .Lix_expr_done
.Limage_member:
    cmp qword ptr [r12+BR_DATA],0
    je .Limage_wrong
    mov r8,[r13+XI_WLABEL]
    cmp ecx,IX_IMAGE_TAG
    je .Limage_tag
    cmp rax,[r8+BR_DATA]
    jne .Limage_wrong
    mov [r12+BR_THIRD],rax
    mov [r12+BR_THIRD_NAME],rdx
    jmp .Lix_expr_done
.Limage_tag:
    cmp rax,[r8+BR_LEFT]
    je 1f
    cmp rax,[r8+BR_RIGHT]
    jne .Limage_wrong
1:
    mov [r12+BR_PRED],rax
    mov [r12+BR_PRED_NAME],rdx
    jmp .Lix_expr_done
.Limage_wrong:
    mov rdi,rax
    call lean_dec
    jmp .Lix_expr_fail
