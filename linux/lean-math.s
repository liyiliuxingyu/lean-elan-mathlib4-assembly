# SPDX-License-Identifier: Apache-2.0
# Selected from Clang's assembly of Lean-generated C.
# Regenerate with tests/export/select_leaf.py. See tools/README.md.
# GNU as directives and local labels adapted, function bodies retained.
# Target: linux x86-64
.intel_syntax noprefix
.text

# Init.Data.UInt.Basic
# Copyright (c) 2018 Microsoft Corporation. All rights reserved.
# Released under Apache 2.0 license as described in the file LICENSE.
# Authors: Leonardo de Moura
# Lean SHA-256 6e553dca331373f5c4035897dedee841e5ce83ae0a768a8a640174b3096bf087
# C SHA-256 e44ca74134ed104aeb069dc6e73075bf9973ac6503537f10dff212155ef7ddbf

.p2align 4
.globl l_UInt8_toAsciiLower
.type l_UInt8_toAsciiLower, @function
l_UInt8_toAsciiLower:
    lea eax, [rdi - 65]
    cmp al, 26
    setb al
    shl al, 5
    add al, dil
    ret
.size l_UInt8_toAsciiLower, .-l_UInt8_toAsciiLower

.p2align 4
.globl l_UInt8_toAsciiUpper
.type l_UInt8_toAsciiUpper, @function
l_UInt8_toAsciiUpper:
    lea eax, [rdi - 97]
    cmp al, 26
    setae al
    shl al, 5
    add al, dil
    add al, -32
    ret
.size l_UInt8_toAsciiUpper, .-l_UInt8_toAsciiUpper

.p2align 4
.globl l_instMinUInt64___lam__0
.type l_instMinUInt64___lam__0, @function
l_instMinUInt64___lam__0:
    mov rax, rsi
    cmp rdi, rsi
    cmovb rax, rdi
    ret
.size l_instMinUInt64___lam__0, .-l_instMinUInt64___lam__0

.p2align 4
.globl l_instMaxUInt64___lam__0
.type l_instMaxUInt64___lam__0, @function
l_instMaxUInt64___lam__0:
    mov rax, rsi
    cmp rdi, rsi
    cmova rax, rdi
    ret
.size l_instMaxUInt64___lam__0, .-l_instMaxUInt64___lam__0

# Mathlib.Data.Bool.Basic
# Copyright (c) 2014 Microsoft Corporation. All rights reserved.
# Released under Apache 2.0 license as described in the file LICENSE.
# Authors: Leonardo de Moura, Jeremy Avigad
# Lean SHA-256 a2c879c2ca1aba6a55a6729d75e44a69bb9736f1fdea9c025b9e7108d441aece
# C SHA-256 f96fa00b637cec8f637c1b21eb3043f050e0ae691e91ea8b3f8eb8bc9a8c7391

.p2align 4
.globl lp_mathlib_Bool_xor3
.type lp_mathlib_Bool_xor3, @function
lp_mathlib_Bool_xor3:
    test esi, esi
    je .Lleaf5_2_1
    test dil, dil
    je .Lleaf5_2_2
.Lleaf5_2_4:
    xor eax, eax
    mov ecx, edx
    jmp .Lleaf5_2_5
.Lleaf5_2_1:
    test dil, dil
    je .Lleaf5_2_4
.Lleaf5_2_2:
    mov al, 1
    xor ecx, ecx
.Lleaf5_2_5:
    test dl, dl
    movzx edx, al
    movzx eax, cl
    cmove eax, edx
    ret
.size lp_mathlib_Bool_xor3, .-lp_mathlib_Bool_xor3

.p2align 4
.globl lp_mathlib_Bool_carry
.type lp_mathlib_Bool_carry, @function
lp_mathlib_Bool_carry:
    xor eax, eax
    mov ecx, edi
    or ecx, esi
    cmovne eax, edx
    test esi, esi
    cmove esi, eax
    test edi, edi
    cmovne eax, esi
    ret
.size lp_mathlib_Bool_carry, .-lp_mathlib_Bool_carry

# Mathlib.Data.UInt
# Copyright (c) 2021 Mario Carneiro. All rights reserved.
# Released under Apache 2.0 license as described in the file LICENSE.
# Authors: Mario Carneiro
# Lean SHA-256 effe044995eb7c08e4350e8e2201e0f20f046aedd49cbbda75dae5b773d108e6
# C SHA-256 5b24dfde461795954e832960418dc43d2e53ed0a4aed7d7e07cbbe2b4eef6ea6

.p2align 4
.globl lp_mathlib_UInt8_isASCIIUpper
.type lp_mathlib_UInt8_isASCIIUpper, @function
lp_mathlib_UInt8_isASCIIUpper:
    add dil, -65
    cmp dil, 26
    setb al
    ret
.size lp_mathlib_UInt8_isASCIIUpper, .-lp_mathlib_UInt8_isASCIIUpper

.p2align 4
.globl lp_mathlib_UInt8_isASCIILower
.type lp_mathlib_UInt8_isASCIILower, @function
lp_mathlib_UInt8_isASCIILower:
    add dil, -97
    cmp dil, 26
    setb al
    ret
.size lp_mathlib_UInt8_isASCIILower, .-lp_mathlib_UInt8_isASCIILower

.p2align 4
.globl lp_mathlib_UInt8_isASCIIAlpha
.type lp_mathlib_UInt8_isASCIIAlpha, @function
lp_mathlib_UInt8_isASCIIAlpha:
    and dil, -33
    add dil, -65
    cmp dil, 26
    setb al
    ret
.size lp_mathlib_UInt8_isASCIIAlpha, .-lp_mathlib_UInt8_isASCIIAlpha

.p2align 4
.globl lp_mathlib_UInt8_isASCIIDigit
.type lp_mathlib_UInt8_isASCIIDigit, @function
lp_mathlib_UInt8_isASCIIDigit:
    add dil, -48
    cmp dil, 10
    setb al
    ret
.size lp_mathlib_UInt8_isASCIIDigit, .-lp_mathlib_UInt8_isASCIIDigit

.p2align 4
.globl lp_mathlib_UInt8_isASCIIAlphanum
.type lp_mathlib_UInt8_isASCIIAlphanum, @function
lp_mathlib_UInt8_isASCIIAlphanum:
    mov eax, edi
    and al, -33
    add al, -65
    cmp al, 26
    setb cl
    add dil, -48
    cmp dil, 10
    setb al
    or al, cl
    ret
.size lp_mathlib_UInt8_isASCIIAlphanum, .-lp_mathlib_UInt8_isASCIIAlphanum

.p2align 4
.globl lp_mathlib_UInt8_toChar
.type lp_mathlib_UInt8_toChar, @function
lp_mathlib_UInt8_toChar:
    mov eax, edi
    ret
.size lp_mathlib_UInt8_toChar, .-lp_mathlib_UInt8_toChar

.section .note.GNU-stack,"",@progbits
