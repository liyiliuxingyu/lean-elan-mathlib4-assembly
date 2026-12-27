# SPDX-License-Identifier: Apache-2.0
# Parameterized two-constructor families. Templates describe *all* inputs:
# the inductive, both constructors, the recursor, and both rule bodies.
# Only the two list templates below allow a recursive occurrence.
.section .rodata
.macro vx_head form,binder
    .if \form == VX_SUM
        bx_head BX_PROD,\binder
    .elseif \form == VX_PSUM
        bx_head BX_PPROD,\binder
    .else
        .byte \binder,IX_SORTTREE,BX_SUCC,BX_U
    .endif
.endm
.macro vx_cases form,binder
    vx_head \form,\binder
    .if \form >= VX_SUM
        .byte \binder,IX_PI,IX_APP,IX_APP,IX_R,1,0,IX_V
        .byte \binder,IX_PI,2,IX_APP,1,IX_APP,IX_APP,IX_APP,IX_C,3,2,0
        .byte \binder,IX_PI,2,IX_APP,2,IX_APP,IX_APP,IX_APP,IX_ALTCTOR,4,3,0
    .else
        .byte \binder,IX_PI,IX_APP,IX_R,0,IX_V
        .byte \binder,IX_APP,0,IX_APP,IX_C,1
        .if \form == VX_OPTION
            .byte \binder,IX_PI,2,IX_APP,2,IX_APP,IX_APP,IX_ALTCTOR,3,0
        .else
            .byte \binder,IX_PI,2,IX_PI,IX_APP,IX_R,3,IX_PI,IX_APP,3,0
            .byte IX_APP,4,IX_APP,IX_APP,IX_APP,IX_ALTCTOR,5,2,1
        .endif
    .endif
.endm

.macro vx_templates name,form
.Lvx_\name\()_type:
    vx_head \form,IX_PI
    .byte IX_SORTTREE
    .if \form == VX_SUM
        .byte BX_MAX,BX_SUCC,BX_U,BX_SUCC,BX_W
    .elseif \form == VX_PSUM
        .byte BX_MAX,BX_SUCC,BX_ZERO,BX_MAX,BX_U,BX_W
    .else
        .byte BX_SUCC,BX_U
    .endif
.Lvx_\name\()_first:
    vx_head \form,IX_PI
    .if \form >= VX_SUM
        .byte IX_PI,1,IX_APP,IX_APP,IX_R,2,1
    .else
        .byte IX_APP,IX_R,0
    .endif
.Lvx_\name\()_second:
    vx_head \form,IX_PI
    .if \form >= VX_SUM
        .byte IX_PI,0,IX_APP,IX_APP,IX_R,2,1
    .elseif \form == VX_LIST
        .byte IX_PI,0,IX_PI,IX_APP,IX_R,1,IX_APP,IX_R,2
    .else
        .byte IX_PI,0,IX_APP,IX_R,1
    .endif
.Lvx_\name\()_elim:
    vx_cases \form,IX_PI
    .if \form >= VX_SUM
        .byte IX_PI,IX_APP,IX_APP,IX_R,4,3,IX_APP,3,0
    .else
        .byte IX_PI,IX_APP,IX_R,3,IX_APP,3,0
    .endif
.Lvx_\name\()_left:
    vx_cases \form,IX_LAM
    .if \form >= VX_SUM
        .byte IX_LAM,4,IX_APP,2,0
    .else
        .byte 1
    .endif
.Lvx_\name\()_right:
    vx_cases \form,IX_LAM
    .if \form == VX_LIST
        .byte IX_LAM,3,IX_LAM,IX_APP,IX_R,4
        .byte IX_APP,IX_APP,IX_APP,2,1,0
        .byte IX_APP,IX_APP,IX_APP,IX_APP,IX_APP,IX_RECURSE,5,4,3,2,0
    .else
        .byte IX_LAM,3,IX_APP,1,0
    .endif
.endm
vx_templates option,VX_OPTION
vx_templates list,VX_LIST
vx_templates sum,VX_SUM
vx_templates psum,VX_PSUM
# max (max 1 u) v as used by Init.Core. Accept both syntactic trees.
.Lvx_associative:
    vx_head VX_PSUM,IX_PI
    .byte IX_SORTTREE,BX_MAX,BX_MAX,BX_SUCC,BX_ZERO,BX_U,BX_W

.text
.macro vx_select part
    mov rcx,[r12+IX_FORM]
    lea rbx,[rip+.Lvx_option_\part]
    cmp rcx,VX_OPTION
    je 1f
    lea rbx,[rip+.Lvx_list_\part]
    cmp rcx,VX_LIST
    je 1f
    lea rbx,[rip+.Lvx_sum_\part]
    cmp rcx,VX_SUM
    je 1f
    lea rbx,[rip+.Lvx_psum_\part]
    cmp rcx,VX_PSUM
    jne .Lix_bad
1:
.endm

# Verify counts for the matching constructor and its recursor rule.
# Expect the tagged field count in RDX.
.macro vx_fields side
    mov eax,3
.if \side == 0
    cmp qword ptr [r12+IX_PARAMS],5
    je 1f
    mov eax,1
.else
    cmp qword ptr [r12+IX_FORM],VX_LIST
    jne 1f
    mov eax,5
.endif
1:
    cmp rdx,rax
    jne .Lix_bad
.endm
.macro vx_ctor side,member,slot,part
    mov rsi,[r12+\member]
    call .Lunique_member
    test rax,rax
    jz .Lix_bad
    cmp byte ptr [rax+7],6
    jne .Lix_bad
    mov rdi,rax
    call .Lparts
    test rax,rax
    jz .Lix_bad
    mov rcx,[r12+\member]
    cmp [rdx+8],rcx
    jne .Lix_bad
    mov rcx,[r12+IX_NAME]
    cmp [rax+16],rcx
    jne .Lix_bad
    cmp qword ptr [rax+24],2*\side+1
    jne .Lix_bad
    mov rcx,[r12+IX_PARAMS]
    cmp [rax+32],rcx
    jne .Lix_bad
    cmp byte ptr [rax+48],0
    jne .Lix_bad
    mov rbx,rdx
    mov rdx,[rax+40]
    vx_fields \side
    mov rsi,[rbx+16]
    call .Lbx_params
    test rax,rax
    jz .Lix_bad
    mov [r13+XI_ULABEL],rax
    mov rsi,[rbx+24]
    vx_select \part
    br_publish \slot
.endm

# Enter after the unindexed/no-nesting tests. Leave all one-constructor
# checks unchanged, including their own stricter flag requirements.
.Lvx_probe:
    mov rsi,[rbx+40]
    call .Lbr_pair
    mov ecx,1
    test rax,rax
    jz .Lix_single_ctor
    mov [r12+IX_CONAME],rax
    mov [r12+IX_ALTNAME],rdx
    cmp word ptr [rbx+57],0          # safe and not a predicate
    jne .Lix_bad
.ifdef CACHE_V5
    cmp dword ptr [rbx+59],0x01000000
    jne .Lix_bad
.endif
    movzx eax,byte ptr [rbx+56]
    cmp qword ptr [r12+IX_PARAMS],5
    je .Lvx_binary
    cmp qword ptr [r13+XI_W],0
    jne .Lix_bad
    cmp qword ptr [r12+IX_PARAMS],3
    jne .Lix_bad
    cmp eax,1
    ja .Lix_bad
    add eax,VX_OPTION
    jmp .Lvx_shape
.Lvx_binary:
    test eax,eax
    jnz .Lix_bad
    cmp qword ptr [r13+XI_W],0
    je .Lix_bad
    mov eax,VX_SUM
.Lvx_shape:
    mov [r12+IX_FORM],rax
    mov rsi,[rbx+32]
    call .Lsingleton_ptr
    cmp rax,[r12+IX_NAME]
    jne .Lix_bad
    mov rbx,[r13+XI_IND_CV]
    mov rsi,[rbx+16]
    call .Lbx_params
    test rax,rax
    jz .Lix_bad
    mov [r13+XI_ULABEL],rax
    mov rsi,[rbx+24]
    vx_select type
    call .Lix_expr
    test rax,rax
    jnz .Lvx_publish
    cmp qword ptr [r12+IX_FORM],VX_SUM
    jne .Lix_bad
    mov qword ptr [r12+IX_FORM],VX_PSUM
    mov rax,[r13+XI_IND_CV]
    mov rsi,[rax+24]
    lea rbx,[rip+.Lvx_psum_type]
    call .Lix_expr
    test rax,rax
    jnz .Lvx_publish
    mov rax,[r13+XI_IND_CV]
    mov rsi,[rax+24]
    lea rbx,[rip+.Lvx_associative]
    call .Lix_expr
    test rax,rax
    jz .Lix_bad
.Lvx_publish:
    mov rdi,rax
    call .Linsert_global
    test rax,rax
    jz .Lix_bad
    mov [r12+IX_TYPE],rax
    vx_ctor 0,IX_CONAME,IX_CTOR,first
    vx_ctor 1,IX_ALTNAME,IX_ALT,second
    jmp .Lix_commit
.Lvx_other:
    cmp qword ptr [r12+IX_FORM],VX_OPTION
    jb .Lix_bad
    cmp rcx,[r12+IX_ALTNAME]
    jne .Lix_bad
    mov rax,[r12+IX_ALT]
    jmp .Lix_done

.Lvx_rec:
    mov rax,[r12+IX_PARAMS]
    shr rax,1
    inc eax
    cmp [rbp+NARGS],rax              # motive, then the parameter levels
    jne .Lix_bad
    add eax,3                        # parameters, motive, two minors, major
    mov [r13+XI_ARITY],rax
    mov qword ptr [r13+XI_KIND],J_VARIANT
    jmp .Lix_intern
.Lvx_elim:
    mov rcx,[r12+IX_PARAMS]
    cmp [rbx+24],rcx
    jne .Lix_bad
    cmp qword ptr [rbx+32],1
    jne .Lix_bad
    cmp qword ptr [rbx+40],3
    jne .Lix_bad
    cmp qword ptr [rbx+48],5
    jne .Lix_bad
    cmp word ptr [rbx+64],0
    jne .Lix_bad
    jmp .Lix_two_labels
.macro vx_rule side,member,part
    mov rdi,r14
    mov edx,32
    call mathlib_olean_object
    test rax,rax
    jz .Lix_bad
    cmp dword ptr [rax+4],0x00030020
    jne .Lix_bad
    mov rcx,[r12+\member]
    cmp [rax+8],rcx
    jne .Lix_bad
    mov rsi,[rax+24]
    mov rdx,[rax+16]
    vx_fields \side
    vx_select \part
    call .Lix_expr
    test rax,rax
    jz .Lix_bad
    mov rdi,rax
    call lean_dec
.endm
.Lvx_rules:
    mov rax,[r13+XI_VAL]
    mov rsi,[rax+56]
    call .Lbr_pair
    test rax,rax
    jz .Lix_bad
    mov [r13+XI_IND],rdx
    mov rsi,rax
    vx_rule 0,IX_CONAME,left
    mov rsi,[r13+XI_IND]
    vx_rule 1,IX_ALTNAME,right
    mov rax,[r13+XI_CV]
    mov rsi,[rax+24]
    vx_select elim
    jmp .Lix_match_elim

# Only inside the discarded list RHS. The template fixes all five
# arguments and forces the recursive call to use the direct tail.
.Lvx_self:
    cmp qword ptr [r12+IX_FORM],VX_LIST
    jne .Lix_expr_fail
    mov rcx,[r13+XI_REQ]
    cmp [rax+8],rcx
    jne .Lix_expr_fail
    mov rsi,[rax+16]
    call .Lbr_pair
    test rax,rax
    jz .Lix_expr_fail
    mov [rsp+16],rdx
    mov rsi,rax
    ix_node 4,1,24
    mov rcx,[r13+XI_VLABEL]
    cmp [rax+8],rcx
    jne .Lix_expr_fail
    mov rsi,[rsp+16]
    ix_node 4,1,24
    mov rcx,[r13+XI_ULABEL]
    cmp [rax+8],rcx
    jne .Lix_expr_fail
    mov edi,1
    call lean_expr_mk_bvar
    jmp .Lix_expr_done
