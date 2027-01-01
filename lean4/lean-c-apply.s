# SPDX-License-Identifier: Apache-2.0
# Straight-line Lean closure applications, projections and ownership operations.
.intel_syntax noprefix
.equ APPLY_CALL, 1
.equ MIXED_CALL, 1
.equ OP_BOX, 1
.equ OP_GET, 2
.equ OP_INC, 3
.equ OP_INCREF, 4
.equ OP_DEC, 5
.equ OP_DECREF, 6
.equ OP_APPLY, 7
.equ OP_RET, 8
.equ MAX_OPS, 48
.equ MAX_MOVES, 80
.equ MAX_ARITY, 16
.equ EBASE, 1088

.macro describe_tool
    .ascii "lean-c-apply    x86-64    Lean 4.39\n"
    .ascii "Up to 32 pointer arguments, 32 values, 48 steps, lean_apply_1..16.\n"
.endm
.macro compiler_state
    .balign 16
actions:       .skip MAX_OPS*32
bindings:      .skip 96
refs:          .skip 64
owner:         .skip 64
boxed:         .skip 64
pending:       .skip 32
link_ids:      .skip 32
link_names:    .skip 32
link_refs:     .skip MAX_OPS
nactions:      .long 0
nvalues:       .long 0
napplies:      .long 0
nmoves:        .long 0
nfix:          .long 0
nextern:       .long 0
result_type:   .long 0
.endm
.include "lean4/c-driver.inc"
.include "lean4/c-syntax.inc"
.include "lean4/apply-parse.inc"
.include "lean4/call-instructions.inc"
.include "lean4/apply-code.inc"
.include "lean4/call-object.inc"
.include "lean4/apply-object.inc"
