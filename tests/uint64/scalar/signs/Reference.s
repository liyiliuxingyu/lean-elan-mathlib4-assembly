# SPDX-License-Identifier: Apache-2.0
# A control using the original functions from the caller and provider modules.
# The zero-extended bridge inputs match the scalar argument registers.
.intel_syntax noprefix
.text
.macro adapt name, source
.globl \name\()_lean_u64_eval
\name\()_lean_u64_eval:
.ifdef WIN64
    sub rsp,40
    call \source
    add rsp,40
.else
    sub rsp,8
    call \source
    add rsp,8
.endif
    movzx eax,al
    ret
.endm
adapt Different, lp_mathlib_List_signVariations___redArg___lam__0
adapt Nonzero, lp_mathlib_List_signVariations___redArg___lam__1
.ifndef WIN64
.section .note.GNU-stack,"",@progbits
.endif
