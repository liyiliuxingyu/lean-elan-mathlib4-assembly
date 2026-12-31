# SPDX-License-Identifier: Apache-2.0
# Assembly-only template. Replace both NOP ranges with the verified rows
# from the original Mathlib.Data.Bool.Basic module before linking.
.intel_syntax noprefix
.text
.globl lp_mathlib_Bool_xor3, lp_mathlib_Bool_carry
.ifndef WIN64
.type lp_mathlib_Bool_xor3, @function
.type lp_mathlib_Bool_carry, @function
.endif
lp_mathlib_Bool_xor3:
    .rept 36
        nop
    .endr
.ifndef WIN64
.size lp_mathlib_Bool_xor3, .-lp_mathlib_Bool_xor3
.endif
    ud2
lp_mathlib_Bool_carry:
.ifdef WIN64
    .rept 32
        nop
    .endr
.else
    .rept 20
        nop
    .endr
.size lp_mathlib_Bool_carry, .-lp_mathlib_Bool_carry
.endif
    ud2
.ifndef WIN64
.section .note.GNU-stack,"",@progbits
.endif
