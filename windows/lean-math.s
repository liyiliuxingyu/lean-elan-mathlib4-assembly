# SPDX-License-Identifier: Apache-2.0
# Selected from Clang's assembly of Lean-generated C.
# Regenerate with tests/export/select_leaf.py. See tools/README.md.
# GNU as directives and local labels adapted, function bodies retained.
# Target: windows x86-64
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
l_UInt8_toAsciiLower:
    lea eax, [rcx - 65]
    cmp al, 26
    setb al
    shl al, 5
    add al, cl
    ret

.p2align 4
.globl l_UInt8_toAsciiUpper
l_UInt8_toAsciiUpper:
    lea eax, [rcx - 97]
    cmp al, 26
    setae al
    shl al, 5
    add al, cl
    add al, -32
    ret

.p2align 4
.globl l_instMinUInt64___lam__0
l_instMinUInt64___lam__0:
    mov rax, rdx
    cmp rcx, rdx
    cmovb rax, rcx
    ret

.p2align 4
.globl l_instMaxUInt64___lam__0
l_instMaxUInt64___lam__0:
    mov rax, rdx
    cmp rcx, rdx
    cmova rax, rcx
    ret

# Mathlib.Data.Bool.Basic
# Copyright (c) 2014 Microsoft Corporation. All rights reserved.
# Released under Apache 2.0 license as described in the file LICENSE.
# Authors: Leonardo de Moura, Jeremy Avigad
# Lean SHA-256 a2c879c2ca1aba6a55a6729d75e44a69bb9736f1fdea9c025b9e7108d441aece
# C SHA-256 f96fa00b637cec8f637c1b21eb3043f050e0ae691e91ea8b3f8eb8bc9a8c7391

.p2align 4
.globl lp_mathlib_Bool_xor3
lp_mathlib_Bool_xor3:
    test dl, dl
    je .Lleaf5_2_1
    test cl, cl
    je .Lleaf5_2_2
.Lleaf5_2_4:
    xor eax, eax
    mov ecx, r8d
    jmp .Lleaf5_2_5
.Lleaf5_2_1:
    test cl, cl
    je .Lleaf5_2_4
.Lleaf5_2_2:
    mov al, 1
    xor ecx, ecx
.Lleaf5_2_5:
    test r8b, r8b
    movzx edx, al
    movzx eax, cl
    cmove eax, edx
    ret

.p2align 4
.globl lp_mathlib_Bool_carry
lp_mathlib_Bool_carry:
    xor eax, eax
    mov r9d, ecx
    or r9b, dl
    movzx r8d, r8b
    cmove r8d, eax
    test dl, dl
    movzx eax, dl
    cmove eax, r8d
    test cl, cl
    cmove eax, r8d
    ret

# Mathlib.Data.UInt
# Copyright (c) 2021 Mario Carneiro. All rights reserved.
# Released under Apache 2.0 license as described in the file LICENSE.
# Authors: Mario Carneiro
# Lean SHA-256 effe044995eb7c08e4350e8e2201e0f20f046aedd49cbbda75dae5b773d108e6
# C SHA-256 5b24dfde461795954e832960418dc43d2e53ed0a4aed7d7e07cbbe2b4eef6ea6

.p2align 4
.globl lp_mathlib_UInt8_isASCIIUpper
lp_mathlib_UInt8_isASCIIUpper:
    add cl, -65
    cmp cl, 26
    setb al
    ret

.p2align 4
.globl lp_mathlib_UInt8_isASCIILower
lp_mathlib_UInt8_isASCIILower:
    add cl, -97
    cmp cl, 26
    setb al
    ret

.p2align 4
.globl lp_mathlib_UInt8_isASCIIAlpha
lp_mathlib_UInt8_isASCIIAlpha:
    and cl, -33
    add cl, -65
    cmp cl, 26
    setb al
    ret

.p2align 4
.globl lp_mathlib_UInt8_isASCIIDigit
lp_mathlib_UInt8_isASCIIDigit:
    add cl, -48
    cmp cl, 10
    setb al
    ret

.p2align 4
.globl lp_mathlib_UInt8_isASCIIAlphanum
lp_mathlib_UInt8_isASCIIAlphanum:
    mov eax, ecx
    and al, -33
    add al, -65
    cmp al, 26
    setb dl
    add cl, -48
    cmp cl, 10
    setb al
    or al, dl
    ret

.p2align 4
.globl lp_mathlib_UInt8_toChar
lp_mathlib_UInt8_toChar:
    movzx eax, cl
    ret
