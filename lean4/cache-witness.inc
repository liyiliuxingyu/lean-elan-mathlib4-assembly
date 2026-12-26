# SPDX-License-Identifier: Apache-2.0
# Proposition-valued witnesses at a single universe. The stored declarations
# must match these complete telescopes with no constants except the parent
# and its unique constructor. No names are built into the verifier.
.section .rodata
.Lhas_type:
    .byte IX_PI,IX_U, IX_P
.Lhas_ctor:
    .byte IX_PI,IX_U, IX_PI,0, IX_APP,IX_R,1
.macro w_has_head bind
    .byte \bind,IX_U
    .byte \bind,IX_PI,IX_APP,IX_R,0, IX_P
    .byte \bind,IX_PI,1, IX_APP,1,IX_APP,IX_APP,IX_C,2,0
.endm
.Lhas_elim:
    w_has_head IX_PI
    .byte IX_PI,IX_APP,IX_R,2, IX_APP,2,0
.Lexists_type:
    .byte IX_PI,IX_U, IX_PI,IX_PI,0,IX_P, IX_P
.Lexists_ctor:
    .byte IX_PI,IX_U, IX_PI,IX_PI,0,IX_P
    .byte IX_PI,1, IX_PI,IX_APP,1,0, IX_APP,IX_APP,IX_R,3,2
.macro w_exists_head bind
    .byte \bind,IX_U, \bind,IX_PI,0,IX_P
    .byte \bind,IX_PI,IX_APP,IX_APP,IX_R,1,0, IX_P
    .byte \bind,IX_PI,2, IX_PI,IX_APP,2,0
    .byte IX_APP,2, IX_APP,IX_APP,IX_APP,IX_APP,IX_C,4,3,1,0
.endm
.Lexists_elim:
    w_exists_head IX_PI
    .byte IX_PI,IX_APP,IX_APP,IX_R,3,2, IX_APP,2,0
.ifndef CACHE_V5
.Lhas_rhs:
    w_has_head IX_LAM
    .byte IX_LAM,2, IX_APP,1,0
.Lexists_rhs:
    w_exists_head IX_LAM
    .byte IX_LAM,3, IX_LAM,IX_APP,3,0, IX_APP,IX_APP,2,1,0
.endif
.text

.Lw_rec:
    cmp qword ptr [rbp+NARGS],1        # parent level only, no motive level
    jne .Lix_bad
    mov qword ptr [r13+XI_KIND],J_WITNESS
.ifdef CACHE_V5
    mov qword ptr [r13+XI_ARITY],0     # in this snapshot, no stored reduction rule
.else
    mov rcx,[r12+IX_PARAMS]
    shr rcx,1
    add rcx,3                          # parameters, motive, minor, major
    mov [r13+XI_ARITY],rcx
.endif
    jmp .Lix_intern

.Lw_elim:
    mov rcx,[r12+IX_PARAMS]
    cmp [rbx+24],rcx
    jne .Lix_bad
    cmp qword ptr [rbx+32],1           # no indices
    jne .Lix_bad
    cmp qword ptr [rbx+40],3           # one motive
    jne .Lix_bad
    cmp qword ptr [rbx+48],3           # one minor
    jne .Lix_bad
    cmp word ptr [rbx+64],0            # no K, safe
    jne .Lix_bad
    cmp qword ptr [r13+XI_KIND],J_PRODUCT
    je .Lix_two_labels
    cmp qword ptr [r13+XI_KIND],J_CLASS
    je .Lix_two_labels
    mov rax,[r13+XI_CV]
    mov rsi,[rax+16]
    call .Lix_one_param
    test rax,rax
    jz .Lix_bad
    mov [r13+XI_ULABEL],rax
.ifdef CACHE_V5
    cmp qword ptr [rbx+56],1
    jne .Lix_bad
    mov rax,[r13+XI_CV]
    mov rsi,[rax+24]
.else
    mov rcx,[r12+IX_CONAME]
    mov [r13+XI_PARENT],rcx
    jmp .Lix_one_rule
.Lw_rule:
    mov rcx,[r12+IX_PARAMS]
    cmp [rax+16],rcx                    # field count equals parameter count
    jne .Lix_bad
    mov rsi,[rax+24]
    lea rbx,[rip+.Lhas_rhs]
    cmp rcx,3
    je .Lix_match_rule
    lea rbx,[rip+.Lexists_rhs]
    jmp .Lix_match_rule
.endif
.Lw_type:
    lea rbx,[rip+.Lhas_elim]
    cmp qword ptr [r12+IX_PARAMS],3
    je .Lix_match_elim
    lea rbx,[rip+.Lexists_elim]
    jmp .Lix_match_elim
