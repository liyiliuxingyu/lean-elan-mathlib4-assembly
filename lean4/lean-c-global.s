# SPDX-License-Identifier: Apache-2.0
# Global data and one-time initialization in the Lean 4.39 C backend.
.intel_syntax noprefix
.equ GLOBAL_CELL, 1
.equ CELL_LOAD, 0
.equ CELL_VALUE, 1
.equ CELL_ONCE, 2
.equ CELL_LIMIT, 1023
.equ STRIDE, 1088
.equ ELF_TEXT, 720
.macro describe_tool
    .ascii "lean-c-global   x86-64    Lean 4.39\n"
    .ascii "Load an exported pointer, take a proven static address, or use lean_obj_once.\n"
    .ascii "Static values require the matching pointer declaration and module aliases.\n"
.endm
.macro compiler_state
    .balign 16
cell_kind:   .long 0
ref_count:   .long 0
ref_size:    .skip 16
ref_data:    .skip 4*STRIDE
pool_bytes:  .skip 8192
.endm
.include "lean4/c-driver.inc"
.include "lean4/c-syntax.inc"
.include "lean4/global-parse.inc"
.include "lean4/global-code.inc"
.include "lean4/global-object.inc"
