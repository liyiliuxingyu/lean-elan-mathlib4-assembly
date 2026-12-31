# SPDX-License-Identifier: Apache-2.0
# Translate single-allocation object constructors and closures. Both
# hosts emit both ABIs. Static links use the non-mimalloc Lean 4.39 ABI.
.intel_syntax noprefix

.macro describe_tool
    .ascii "lean-c-make    x86-64    Lean 4.39\n"
    .ascii "One constructor or closure. Non-mimalloc Lean object layout.\n"
.endm
.macro compiler_state
    .balign 8
runtime_name: .skip 64
runtime_size: .long 0
with_target:  .long 0
object_tag:   .long 0
field_count:  .long 0
slots:        .skip 64
immediate:    .skip 4*64
boxed:        .skip 4*32
retains:      .skip 16
nkeep:        .long 0
.endm

.include "lean4/c-driver.inc"
.include "lean4/c-syntax.inc"
.include "lean4/c-patterns.inc"
.include "lean4/c-native.inc"
.include "lean4/make-parse.inc"
.include "lean4/make-code.inc"
