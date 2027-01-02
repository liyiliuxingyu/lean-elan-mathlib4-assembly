# SPDX-License-Identifier: Apache-2.0
# One straight-line Lean-generated C body, on either of the x86-64 ABIs.
.intel_syntax noprefix
.equ FLOW_ENTRY, 1
.equ FLOW_FRAME, 1800
.equ FLOW_STEPS, 8192
.equ FLOW_FIX, 768
.equ FLOW_EXT, 256
.equ FLOW_LITERALS, 128
.equ FLOW_SYMBOLS, 65536
.equ FLOW_CODE, 65536
.equ FLOW_SOURCE, 262144
.equ FLOW_OBJECT, 196608
.macro describe_tool
    .ascii "lean-c-body   x86-64   Lean 4.39\n"
    .ascii "Pointer calls, applications, constructors, closures and module state.\n"
.endm
.macro compiler_state
    .balign 16
tape:         .skip FLOW_STEPS*8
nsteps:       .long 0
nextern:      .long 0
ext_used:     .long 0
nfix:         .long 0
ext_list:     .skip FLOW_EXT*8
ext_bytes:    .skip FLOW_SYMBOLS
positions:    .skip FLOW_FIX*4
links:        .skip FLOW_FIX*4
rel_types:    .skip FLOW_FIX
pool:         .skip FLOW_SYMBOLS+NAME_MAX+16
# Variable state: 0 unassigned, 1 full, 2 consumed, 3 constructor, 4 closure.
defined:      .skip NAME_SLOTS
shape:        .skip NAME_SLOTS
signature:    .skip FLOW_EXT
projected:    .long 0
fields_left:  .skip NAME_SLOTS*4
pending:      .long 0
lhs:          .long 0
stored:       .long 0
arity:        .long 0
captured:     .long 0
current:      .long 0
tag:          .long 0
transfer:     .long 0
arg_id:       .long 0
nstatic:      .long 0
statics:      .skip FLOW_LITERALS*16
literals:     .skip FLOW_LITERALS
full_name:    .skip NAME_MAX+64
raw_body:     .quad 0
raw_end:      .quad 0
raw_strings:  .quad 0
raw_symbols:  .quad 0
raw_fixes:    .quad 0
raw_nsym:     .long 0
raw_nfix:     .long 0
raw_index:    .long 0
.endm
.macro flow_buffers
    .balign 16
code:        .skip FLOW_CODE
assembly:    .skip FLOW_SOURCE
object:      .skip FLOW_OBJECT
.endm
.include "lean4/c-driver.inc"
.include "lean4/c-syntax.inc"
.include "lean4/body-ops.inc"
.include "lean4/body-emit.inc"
.include "lean4/body-parse.inc"
.include "lean4/body-object.inc"
.include "lean4/body-read.inc"
