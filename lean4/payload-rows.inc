# SPDX-License-Identifier: Apache-2.0
# Fixed records emitted from non-executable sections. A format of 0 is
# common to COFF and ELF. All widths below are on-disk bytes.
.equ PL_OP,13
.equ PL_HIGH,14
.equ PL_LOW,15
.equ PL_VERSION,16
.equ PL_FLAGS,17
pl_pdata_row:
    sy_row .pdata,12,IM_COFF,SY_LONG,0,SY_LONG,4,SY_LONG,8
pl_unwind_row:
    sy_row .unwind,4,IM_COFF,PL_VERSION,0,PL_FLAGS,0,SY_BYTE,1,SY_BYTE,2,PL_LOW,3,PL_HIGH,3
pl_op_row:
    sy_row .uwop,2,IM_COFF,SY_BYTE,0,PL_OP,1,PL_HIGH,1
    sy_row .uwop2,4,IM_COFF,SY_BYTE,0,PL_OP,1,PL_HIGH,1,SY_WORD,2
    sy_row .uwop3,6,IM_COFF,SY_BYTE,0,PL_OP,1,PL_HIGH,1,SY_LONG,2
pl_uwpad_row:
    sy_row .uwpad,2,IM_COFF,SY_WORD,0
pl_handler_row:
    sy_row .handler,4,IM_COFF,SY_LONG,0
pl_group_row:
    sy_row .group,4,IM_ELF,SY_LONG,0
pl_member_row:
    sy_row .member,4,IM_ELF,SY_LONG,0
pl_init_row:
    sy_row .initptr,8,IM_ELF,SY_QUAD,0
pl_comp_row:
    sy_row .chdr,24,IM_ELF,SY_LONG,0,SY_LONG,4,SY_QUAD,8,SY_QUAD,16
pl_fix32_row:
    sy_row .fix32,4,0,SY_LONG,0
pl_fix64_row:
    sy_row .fix64,8,0,SY_QUAD,0
pl_byte_row:
    sy_row .byte,1,0,SY_BYTE,0
pl_word_row:
    sy_row .word,2,0,SY_WORD,0
pl_long_row:
    sy_row .long,4,0,SY_LONG,0
pl_quad_row:
    sy_row .quad,8,0,SY_QUAD,0
