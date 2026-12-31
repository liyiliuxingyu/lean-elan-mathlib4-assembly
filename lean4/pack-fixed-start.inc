# SPDX-License-Identifier: Apache-2.0
# Reuse the packer's two native host frontends without linking the
# platform-specific module assemblers. One decoder handles both layouts.
.ifdef PAYLOAD_TEXT
.equ SYMBOL_TEXT,1
.equ TABLE_TEXT,1
.endif
.equ SCALAR_ELF,1
.bss
.balign 8
lean_asm_error_line: .skip 8
fx_export: .skip 4
fx_target: .skip 4
fx_cursor: .skip 8
fx_stop: .skip 8
fx_record: .skip 8
fx_length: .skip 8
.text
.Lca_ret:
    ret
.include "lean4/amd64-decode.inc"
.include "lean4/image-dump.inc"
