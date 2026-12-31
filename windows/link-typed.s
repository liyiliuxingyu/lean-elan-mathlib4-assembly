# SPDX-License-Identifier: Apache-2.0
# Assemble all regular library members through the same verified reader.
.intel_syntax noprefix
.equ WIN64,1
.equ LEANASM_COFF,1
.equ SCALAR_ELF,1
.equ RELOC_TEXT,1
.equ RELOC_LIBRARY,1
.ifdef PAYLOAD_TEXT
.equ SYMBOL_TEXT,1
.equ TABLE_TEXT,1
.endif
.bss
lean_asm_error_line: .skip 8
.include "lean4/amd64-decode.inc"
.include "lean4/image-dump.inc"
.equ PACK_FIXED,1
.include "lean4/image-build.inc"
.include "lean4/reloc-records.inc"
.ifdef PAYLOAD_TEXT
.include "lean4/symbol-records.inc"
.include "lean4/table-records.inc"
.include "lean4/payload-records.inc"
.endif
.include "windows/link-inputs.s"
