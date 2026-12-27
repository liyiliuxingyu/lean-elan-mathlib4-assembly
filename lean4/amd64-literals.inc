# SPDX-License-Identifier: Apache-2.0
# Instructions with a fully implicit operand list in the pinned x64 builds.
# The operand spellings (including the REP separator) match the Intel printer.
# Each record has the instruction length, text length, a four-byte instruction
# slot in little-endian order, then the NUL-terminated text without the first tab.
.ifndef X64_LITERAL_ROWS
.equ X64_LITERAL_ROWS,1
.macro x64_literal size,bytes,spelling
    .byte \size,2f-1f-1
    .long \bytes
1:  .asciz "\spelling"
2:
.endm
.Lx64_literals:
    x64_literal 1,0xa4,"movsb\tbyte ptr es:[rdi], byte ptr [rsi]"
    x64_literal 2,0xa4f3,"rep\t\tmovsb\tbyte ptr es:[rdi], byte ptr [rsi]"
    x64_literal 2,0xa5f3,"rep\t\tmovsd\tdword ptr es:[rdi], dword ptr [rsi]"
    x64_literal 3,0xa548f3,"rep\t\tmovsq\tqword ptr es:[rdi], qword ptr [rsi]"
    x64_literal 2,0xaaf3,"rep\t\tstosb\tbyte ptr es:[rdi], al"
    x64_literal 2,0xabf3,"rep\t\tstosd\tdword ptr es:[rdi], eax"
    x64_literal 3,0xd0010f,"xgetbv"
    .byte 0
.endif
