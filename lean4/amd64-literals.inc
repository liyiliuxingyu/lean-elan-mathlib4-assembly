# SPDX-License-Identifier: Apache-2.0
# Instructions with implicit operands or fixed register encodings in the pinned x64 builds.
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
    x64_literal 1,0xa5,"movsd\tdword ptr es:[rdi], dword ptr [rsi]"
    x64_literal 1,0x9b,"wait"
    x64_literal 1,0x9e,"sahf"
    x64_literal 2,0xe0d9,"fchs"
    x64_literal 2,0xe1d9,"fabs"
    x64_literal 2,0xe5d9,"fxam"
    x64_literal 2,0xe8d9,"fld1"
    x64_literal 2,0xeed9,"fldz"
    x64_literal 2,0xf0d9,"f2xm1"
    x64_literal 2,0xf1d9,"fyl2x"
    x64_literal 2,0xf8d9,"fprem"
    x64_literal 2,0xf9d9,"fyl2xp1"
    x64_literal 2,0xfad9,"fsqrt"
    x64_literal 2,0xfcd9,"frndint"
    x64_literal 2,0xfdd9,"fscale"
    x64_literal 2,0xe3db,"fninit"
    x64_literal 2,0xe0df,"fnstsw\tax"
    # The three low bits select one of eight x87 stack positions.
.irp i,0,1,2,3,4,5,6,7
    x64_literal 2,0xc0d9+256*\i,"fld\tst(\i)"
    x64_literal 2,0xc8d9+256*\i,"fxch\tst(\i)"
    x64_literal 2,0xd8dd+256*\i,"fstp\tst(\i)"
    x64_literal 2,0xc8db+256*\i,"fcmovne\tst, st(\i)"
    x64_literal 2,0xe0d8+256*\i,"fsub\tst, st(\i)"
    x64_literal 2,0xe8dc+256*\i,"fsub\tst(\i), st"
    x64_literal 2,0xc0de+256*\i,"faddp\tst(\i), st"
    x64_literal 2,0xc8de+256*\i,"fmulp\tst(\i), st"
.endr
    .byte 0
.endif
