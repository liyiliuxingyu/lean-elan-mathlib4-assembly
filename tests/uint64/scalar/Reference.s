# SPDX-License-Identifier: Apache-2.0
# A control using the six original Clang functions from the full module.
# The byte argument is already zero extended. The return contract here
# requires the full 64-bit register, even for the five byte functions.
.intel_syntax noprefix
.text
.macro adapt name, source, bits=8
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
.if \bits == 8
    movzx eax,al
.else
    mov eax,eax
.endif
    ret
.endm
adapt Upper,    lp_mathlib_UInt8_isASCIIUpper
adapt Lower,    lp_mathlib_UInt8_isASCIILower
adapt Alpha,    lp_mathlib_UInt8_isASCIIAlpha
adapt Digit,    lp_mathlib_UInt8_isASCIIDigit
adapt Alphanum, lp_mathlib_UInt8_isASCIIAlphanum
adapt ToChar,   lp_mathlib_UInt8_toChar,32
.ifndef WIN64
.section .note.GNU-stack,"",@progbits
.endif
