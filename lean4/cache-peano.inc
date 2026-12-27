# SPDX-License-Identifier: Apache-2.0
# N : Type, z : N, s : N -> N. Only the two rules below are admitted.
# The step branch receives its predecessor and the recursive result.
.section .rodata
.Lpe_succ:
    .byte IX_PI,IX_BRANCH,IX_BRANCH
.macro pe_cases binder
    .byte \binder,IX_PI,IX_BRANCH,IX_V
    .byte \binder,IX_APP,0,IX_FIRST
    .byte \binder,IX_PI,IX_BRANCH,IX_PI,IX_APP,2,0,IX_APP,3,IX_APP,IX_SECOND,1
.endm
.Lpe_elim:
    pe_cases IX_PI
    .byte IX_PI,IX_BRANCH,IX_APP,3,0
.Lpe_left:
    pe_cases IX_LAM
    .byte 1
.Lpe_right:
    pe_cases IX_LAM
    .byte IX_LAM,IX_BRANCH,IX_APP,IX_APP,1,0
    .byte IX_APP,IX_APP,IX_APP,IX_APP,IX_SELF,3,2,1,0

.text
# The recursive call occurs only inside the discarded RHS validation
# tree. Check the exact requested recursor and its one motive level. Use
# an owned placeholder here so no partially validated global is exposed.
.Lpe_self:
    cmp qword ptr [r12+BR_RECURSIVE],1
    jne .Lix_expr_fail
    mov rcx,[r13+XI_REQ]
    cmp [rax+8],rcx
    jne .Lix_expr_fail
    mov rsi,[rax+16]
    call .Lsingleton_ptr
    test rax,rax
    jz .Lix_expr_fail
    mov rsi,rax
    ix_node 4,1,24
    mov rcx,[r13+XI_VLABEL]
    cmp [rax+8],rcx
    jne .Lix_expr_fail
    mov edi,1
    call lean_expr_mk_bvar
    jmp .Lix_expr_done
