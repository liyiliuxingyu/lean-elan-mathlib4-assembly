# SPDX-License-Identifier: Apache-2.0
# Data families at Sort u or Type with no parameters, indices or fields.
# A null IX_LEVEL is an internal marker for the monomorphic case. The
# actual Lean level zero is tagged 1. Never pass the marker to Lean.
.section .rodata
.macro zero_templates suffix,type,head,ctor
.Lz_type_\suffix:
    .byte \type
.Lz_ctor_\suffix:
    .byte \head
.Lz_empty_\suffix:
    .byte IX_PI,IX_PI,\head,IX_V, IX_PI,\head,IX_APP,1,0
.Lz_unit_\suffix:
    .byte IX_PI,IX_PI,\head,IX_V, IX_PI,IX_APP,0,\ctor, IX_PI,\head,IX_APP,2,0
.Lz_rhs_\suffix:
    .byte IX_LAM,IX_PI,\head,IX_V, IX_LAM,IX_APP,0,\ctor,0
.endm
zero_templates mono,IX_TYPE0,IX_MONO,IX_POINT
zero_templates poly,IX_U,IX_R,IX_C
.text

.macro z_template part
    lea rbx,[rip+.Lz_\part\()_mono]
    cmp qword ptr [r12+IX_LEVEL],0
    je 1f
    lea rbx,[rip+.Lz_\part\()_poly]
1:
.endm

# A Type-valued constant with an empty level list. Its name must be
# exactly the parent's or the checked constructor's in this module.
.Lz_constant:
    mov rcx,[r12+IX_NAME]
    mov rdi,[r12+IX_TYPE]
    cmp dword ptr [rsp+8],IX_POINT
    cmove rcx,[r12+IX_CONAME]
    cmove rdi,[r12+IX_CTOR]
    cmp [rax+8],rcx
    jne .Lix_expr_fail
    jmp .Lix_retain

# Reuse the monomorphic family lookup. Looking up the same parent again
# would spend the shared declaration scan budget on ordinary Bool terms.
.Lz_mono:
    mov rsi,[rax+40]
    cmp rsi,1
    je .Lz_mono_ready
    call .Lsingleton_ptr
    test rax,rax
    mov rax,[r13+XI_IND]
    mov rdx,[r13+XI_IND_CV]
    jz .Lbr_two_or_more
.Lz_mono_ready:
    cmp qword ptr [rbp+REQUIRE_RECORD],0
    jne .Lix_bad
    mov qword ptr [r13+XI_U],0
    cmp qword ptr [rbp+RESULT_KIND],7
    jne .Lz_mono_value
    cmp qword ptr [rbp+NARGS],1
    jne .Lix_bad
    mov rcx,[rbp+ARGS]
    mov [r13+XI_V],rcx
    jmp .Lix_inductive
.Lz_mono_value:
    cmp qword ptr [rbp+NARGS],0
    jne .Lix_bad
    jmp .Lix_inductive

.Lz_family:
    cmp rcx,1                          # no indices
    jne .Lix_bad
    mov [r12+IX_INDICES],rcx
    cmp qword ptr [rbx+48],1           # not nested
    jne .Lix_bad
    cmp word ptr [rbx+56],0            # non-recursive and safe
    jne .Lix_bad
    cmp byte ptr [rbx+58],0
    jne .Lix_bad
    mov rsi,[rbx+32]
    call .Lsingleton_ptr
    cmp rax,[r12+IX_NAME]
    jne .Lix_bad
    mov qword ptr [r12+IX_CONAME],0
    mov qword ptr [r12+IX_CTOR],0
    mov rsi,[rbx+40]
    cmp rsi,1
    jne .Lz_single
.ifdef CACHE_V5
    cmp dword ptr [rbx+59],0x01000000
    jne .Lix_bad
.endif
    jmp .Lz_parent
.Lz_single:
.ifdef CACHE_V5
    cmp dword ptr [rbx+59],0x01010100   # projections, eta, large elimination, no K
    jne .Lix_bad
.endif
    call .Lsingleton_ptr
    test rax,rax
    jz .Lix_bad
    mov [r12+IX_CONAME],rax
.Lz_parent:
    mov rdx,[r13+XI_IND_CV]
    z_template type
    call .Lz_signature
    test rax,rax
    jz .Lix_bad
    mov [r12+IX_TYPE],rax
    mov rsi,[r12+IX_CONAME]
    test rsi,rsi
    jz .Lz_commit
    call .Lunique_member
    test rax,rax
    jz .Lix_bad
    cmp byte ptr [rax+7],6
    jne .Lix_bad
    mov rdi,rax
    call .Lparts
    test rax,rax
    jz .Lix_bad
    mov rcx,[r12+IX_CONAME]
    cmp [rdx+8],rcx
    jne .Lix_bad
    mov rcx,[r12+IX_NAME]
    cmp [rax+16],rcx
    jne .Lix_bad
    cmp qword ptr [rax+24],1           # first constructor
    jne .Lix_bad
    cmp qword ptr [rax+32],1           # no parameters
    jne .Lix_bad
    cmp qword ptr [rax+40],1           # no fields
    jne .Lix_bad
    cmp byte ptr [rax+48],0
    jne .Lix_bad
    z_template ctor
    call .Lz_signature
    test rax,rax
    jz .Lix_bad
    mov [r12+IX_CTOR],rax
.Lz_commit:
    inc qword ptr [rip+.Lfamilies]
    jmp .Lix_select

# RDX = checked ConstantVal. Rebuild a fresh, closed signature from the
# exact telescope. Failure here must not publish a family descriptor.
.Lz_signature:
    push rdx
    mov rsi,[rdx+16]
    cmp qword ptr [r12+IX_LEVEL],0
    jne .Lz_binder
    cmp rsi,1
    jne .Lz_fail
    jmp .Lz_expr
.Lz_binder:
    call .Lix_one_param
    test rax,rax
    jz .Lz_fail
    mov [r13+XI_ULABEL],rax
.Lz_expr:
    mov rax,[rsp]
    mov rsi,[rax+24]
    call .Lix_expr
    test rax,rax
    jz .Lz_fail
    add rsp,8
    mov rdi,rax
    jmp .Linsert_global
.Lz_fail:
    add rsp,8
    xor eax,eax
    ret

.Lz_rec:
    mov eax,1                          # motive, then optional parent level
    cmp qword ptr [r12+IX_LEVEL],0
    je 1f
    inc eax
1:  cmp [rbp+NARGS],rax
    jne .Lix_bad
    mov qword ptr [r13+XI_KIND],J_NULLARY
    xor eax,eax
    cmp qword ptr [r12+IX_CTOR],0
    setne al
    lea rax,[rax+rax*2]
    mov [r13+XI_ARITY],rax
    jmp .Lix_intern

.Lz_elim:
    cmp qword ptr [rbx+24],1
    jne .Lix_bad
    cmp qword ptr [rbx+32],1
    jne .Lix_bad
    cmp qword ptr [rbx+40],3
    jne .Lix_bad
    cmp word ptr [rbx+64],0            # no K, safe
    jne .Lix_bad
    cmp qword ptr [r12+IX_LEVEL],0
    jne .Lix_two_labels
    mov rax,[r13+XI_CV]
    mov rsi,[rax+16]
    call .Lix_one_param
    test rax,rax
    jz .Lix_bad
    mov [r13+XI_VLABEL],rax
.Lz_minor:
    mov rbx,[r13+XI_VAL]
    mov rcx,[r12+IX_CONAME]
    test rcx,rcx
    jz .Lz_empty
    cmp qword ptr [rbx+48],3
    jne .Lix_bad
    mov [r13+XI_PARENT],rcx
    jmp .Lix_one_rule
.Lz_empty:
    cmp qword ptr [rbx+48],1
    jne .Lix_bad
    cmp qword ptr [rbx+56],1
    jne .Lix_bad
    mov rax,[r13+XI_CV]
    mov rsi,[rax+24]
    z_template empty
    jmp .Lix_match_elim
.Lz_rule:
    z_template rhs
    jmp .Lix_match_rule
.Lz_elim_type:
    z_template unit
    jmp .Lix_match_elim
