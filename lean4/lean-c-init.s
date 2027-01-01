# SPDX-License-Identifier: Apache-2.0
# Compile generated module initialization with private data, local
# branches, external calls and reference release on the success path.
.intel_syntax noprefix
.equ MODULE_INIT, 1
.equ INIT_MAX, 9216
.equ INIT_NAME, 192
.equ INIT_SYMS, INIT_MAX+8
.macro describe_tool
    .ascii "lean-c-init    x86-64    Lean 4.39\n"
    .ascii "One module initializer. Non-mimalloc object layout.\n"
.endm
.macro compiler_state
    .balign 8
category:       .long 0
starter:        .long 0
num_deps:       .long 0
num_symbols:    .long 0
num_relocs:     .long 0
pool_length:    .long 0
drop_symbol:    .long 0
ok_fix:         .long 0
guard_label:    .long 0
ok_label:       .long 0
exit_label:     .long 0
sym_begin:      .long 0
str_begin:      .long 0
rel_begin:      .long 0
sym_length:     .long 0
rel_length:     .long 0
.endm

.macro module_buffers
    .balign 16
# Each deps entry holds a span (address, length) and the resulting
# unique external symbol number. Aliases are kept in the call order.
deps:           .skip INIT_MAX*16
exits:          .skip INIT_MAX*4
name_offsets:   .skip INIT_SYMS*4
# The tag is the monotonically increasing frame number.
intern:         .skip 32768*8
rels:           .skip (INIT_MAX*2+4)*8
pool:           .skip 2097152
code:           .skip 655360
assembly:       .skip 8388608
object:         .skip 4194304
.endm

.include "lean4/c-driver.inc"
.include "lean4/init-parse.inc"
.include "lean4/init-symbols.inc"
.include "lean4/init-code.inc"
.include "lean4/init-object.inc"
