# SPDX-License-Identifier: Apache-2.0
# A control using the two original Clang functions from the full module.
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
adapt Sum,   lp_mathlib_Bool_xor3
adapt Carry, lp_mathlib_Bool_carry
.ifndef WIN64
.section .note.GNU-stack,"",@progbits
.endif
