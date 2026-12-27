# SPDX-License-Identifier: Apache-2.0
# x87 memory forms shared by the Intel text reader and writer.
# x87_mem mnemonic, primary opcode, ModR/M group, operand size in bytes
x87_mem fld,   0xd9,0,4
x87_mem fst,   0xd9,2,4
x87_mem fstp,  0xd9,3,4
x87_mem fldcw, 0xd9,5,2
x87_mem fnstcw,0xd9,7,2
x87_mem fld,   0xdb,5,10
x87_mem fstp,  0xdb,7,10
x87_mem fld,   0xdd,0,8
x87_mem fst,   0xdd,2,8
x87_mem fstp,  0xdd,3,8
x87_mem fnstsw,0xdd,7,2
.macro x87_real code,width
    x87_mem fadd, \code,0,\width
    x87_mem fmul, \code,1,\width
    x87_mem fcom, \code,2,\width
    x87_mem fcomp,\code,3,\width
    x87_mem fsub, \code,4,\width
    x87_mem fsubr,\code,5,\width
    x87_mem fdiv, \code,6,\width
    x87_mem fdivr,\code,7,\width
.endm
x87_real 0xd8,4
x87_real 0xdc,8
.purgem x87_real
