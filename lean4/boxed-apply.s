# SPDX-License-Identifier: Apache-2.0
# Lean 4.39 constructor and closure runtime, no CRT. Assemble with
# as --64 -I lean4 [--defsym WIN64=1] -o Runtime.o lean4/boxed-apply.s
.include "boxed-abi.inc"
.include "boxed-memory.inc"
.include "boxed-refs.inc"
.include "boxed-call.inc"
box_stack_note
