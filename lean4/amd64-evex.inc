# SPDX-License-Identifier: Apache-2.0
# EVEX forms used by the pinned Windows libraries. These use no embedded
# broadcast, rounding or SAE. Tuple scale is the byte width of the memory
# operand, which may differ from the register width. LL is recorded plus 1
# to leave 0 for the ordinary and VEX tables. Flags in _ev_mask are
# writemask (1), zeroing (2) and the alternate memory forms of VMOVQ
# with the scalar-register opcode, selected by {load} (4) / {store} (8).
.macro xe name,code,mode,reg,rm,mem,v=0,imm=0,digit=0,mask=0
    .set _ev_mask,\mask
    .set _ev_scale,\mem
    .if (\mem)==XA_Z
        .set _ev_scale,64
    .elseif (\mem)==XA_Y
        .set _ev_scale,32
    .endif
    xa \name,\code,\mode,\reg,\rm,\mem,\v,\imm,\digit
.endm
.macro xe3 name,code,imm=0,mask=0
    xe \name,\code,XA_MID,_ev_width,_ev_width,_ev_width,_ev_width,\imm,0,\mask
.endm
.macro xemove name,code
    xe \name,\code+0x6f,XA_LOAD,_ev_width,_ev_width,_ev_width,0,0,0,3
    xe \name,\code+0x7f,XA_STORE,_ev_width,0,_ev_width,0,0,0,1
.endm
.irp width,16,XA_Y,XA_Z
    .set _ev_width,\width
    .set _ev_len,1
    .if \width==XA_Y
        .set _ev_len,2
    .elseif \width==XA_Z
        .set _ev_len,3
    .endif
    .set _a,XAV+XA0+XA66
    .set _b,XAV+XA38+XA66
    .set _c,XAV+XA3A+XA66
    xemove vmovdqa32,_a
    xemove vmovdqa64,_a+XAW
    xemove vmovdqu8,XAV+XA0+XAF2
    xemove vmovdqu32,XAV+XA0+XAF3
    xemove vmovdqu64,XAV+XA0+XAF3+XAW
    xe3 vpunpcklqdq,_a+XAW+0x6c
    xe3 vpxord,_a+0xef,0,3
    xe3 vpxorq,_a+XAW+0xef,0,3
    xe3 vporq,_a+XAW+0xeb
    xe3 vpandq,_a+XAW+0xdb
    xe3 vpsubq,_a+XAW+0xfb,0,3
    xe3 vpaddq,_a+XAW+0xd4
    xe3 vpaddd,_a+0xfe
    xe vpsrldq,_a+0x73,XA_SHIFT,0,\width,\width,\width,1,3
    xe vpslldq,_a+0x73,XA_SHIFT,0,\width,\width,\width,1,7
    xe vpsrlq,_a+XAW+0x73,XA_SHIFT,0,\width,\width,\width,1,2
    xe vpsllq,_a+XAW+0x73,XA_SHIFT,0,\width,\width,\width,1,6
    xe vpsraq,_a+XAW+0x72,XA_SHIFT,0,\width,\width,\width,1,4
    xe vprolq,_a+XAW+0x72,XA_SHIFT,0,\width,\width,\width,1,1
    xe3 vpshufb,_b+0x00
    xe3 vpblendmb,_b+0x66,0,3
    xe3 vpblendmq,_b+XAW+0x64,0,3
    xe3 vaesenc,_b+0xdc
    xe3 vaesenclast,_b+0xdd
    xe3 vaesdec,_b+0xde
    xe3 vaesdeclast,_b+0xdf
    xe vpbroadcastq,_b+XAW+0x59,XA_LOAD,\width,16,8
    xe vpbroadcastq,_b+XAW+0x7c,XA_LOAD,\width,8,0
    xe3 vpsrlvq,_b+XAW+0x45
    xe3 vpsllvq,_b+XAW+0x47
    xe3 vpermt2q,_b+XAW+0x7e
    xe3 vpmadd52luq,_b+XAW+0xb4
    xe3 vpmadd52huq,_b+XAW+0xb5
    xe3 vpclmulqdq,_c+0x44,1
    xe3 vpternlogq,_c+XAW+0x25,1
    xe3 vpshrdq,_c+XAW+0x73,1
    xe3 valignq,_c+XAW+0x03,1
    xe vpcmpuq,_c+XAW+0x1e,XA_MID,XA_K,\width,\width,\width,1
    xe vpcmpq,_c+XAW+0x1f,XA_MID,XA_K,\width,\width,\width,1
    .if _ev_len==1
        xe vmovq,XAV+XA0+XAF3+XAW+0x7e,XA_LOAD,16,16,8
        xe vmovq,_a+XAW+0xd6,XA_STORE,16,0,8
        xe vmovq,_a+XAW+0x6e,XA_LOAD,16,8,8,0,0,0,4
        xe vmovq,_a+XAW+0x7e,XA_STORE,16,8,8,0,0,0,8
        xe vpextrq,_c+XAW+0x16,XA_STORE,16,8,8,0,1
        xe vpinsrq,_c+XAW+0x22,XA_MID,16,8,8,16,1
    .else
        xe vbroadcasti32x4,_b+0x5a,XA_LOAD,\width,0,16
        xe vbroadcastf64x2,_b+XAW+0x1a,XA_LOAD,\width,0,16
        xe vinserti32x4,_c+0x38,XA_MID,\width,16,16,\width,1
        xe vextracti32x4,_c+0x39,XA_STORE,\width,16,16,0,1
        xe vinserti64x2,_c+XAW+0x38,XA_MID,\width,16,16,\width,1
        xe vextracti64x2,_c+XAW+0x39,XA_STORE,\width,16,16,0,1
        xe3 vshufi32x4,_c+0x43,1
        xe3 vshufi64x2,_c+XAW+0x43,1
    .endif
    .if _ev_len==3
        xe vinserti64x4,_c+XAW+0x3a,XA_MID,\width,XA_Y,XA_Y,\width,1
        xe vextracti64x4,_c+XAW+0x3b,XA_STORE,\width,XA_Y,XA_Y,0,1
    .endif
.endr
.purgem xemove
.purgem xe3
.purgem xe
.set _ev_len,0
.set _ev_scale,0
.set _ev_mask,0
