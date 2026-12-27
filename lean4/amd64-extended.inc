# SPDX-License-Identifier: Apache-2.0
# Shared description of extra SIMD and BMI forms in the Elan objects.
# The reader indexes by opcode and ModR/M, the writer by typed operands.
# The low 12 bits retain the ordinary 0F, W, and mandatory prefix flags.
.ifndef XA_DEFINED
.equ XA_DEFINED,1
.equ XA0,  0x0100                  # 0F
.equ XAW,  0x0200
.equ XA66, 0x0400
.equ XAF2, 0x0800
.equ XAF3, 0x0c00
.equ XA38, 0x1100                  # 0F 38
.equ XA3A, 0x2100                  # 0F 3A
.equ XAV,  0x4000                  # VEX
.equ XAL,  0x8000                  # VEX.L
.equ XA_STORE,1                    # rm, reg
.equ XA_LOAD,2                     # reg, rm
.equ XA_MID,9                      # reg, vvvv, rm
.equ XA_LAST,10                    # reg, rm, vvvv
.equ XA_MASK_STORE,11              # rm, vvvv, reg
.equ XA_SHIFT,12                   # vvvv, rm, imm8, with /digit
.equ XA_ZERO,13                    # reg, rm, implicit xmm0
.equ XA_BLEND,14                   # reg, vvvv, rm, register in imm8
.equ XA_Y,24                       # YMM operand tag below M=32
.endif

# xa name, opcode, order, reg width, direct rm width, memory width,
#    vvvv width, immediate byte count, group selector
# A zero rm or memory width disallows that kind of operand. XMM is 16.
xa movhlps, XA0+0x12, XA_LOAD,16,16,0
xa movhps,  XA0+0x16, XA_LOAD,16,0,8
xa movddup, XA0+XAF2+0x12, XA_LOAD,16,16,8
xa comisd,  XA0+XA66+0x2f, XA_LOAD,16,16,8
xa cvttps2dq,XA0+XAF3+0x5b
xa haddpd,  XA0+XA66+0x7c
xa pcmpgtb, XA0+XA66+0x64
xa punpckhbw,XA0+XA66+0x68
xa punpckhwd,XA0+XA66+0x69
xa punpckhqdq,XA0+XA66+0x6d
xa pcmpeqw, XA0+XA66+0x75
xa psrld,   XA0+XA66+0xd2
xa psubusb, XA0+XA66+0xd8
xa psubusw, XA0+XA66+0xd9
xa pminub,  XA0+XA66+0xda
xa pmaxub,  XA0+XA66+0xde
xa pmaddwd, XA0+XA66+0xf5
xa psadbw,  XA0+XA66+0xf6
xa psubb,   XA0+XA66+0xf8
xa psubw,   XA0+XA66+0xf9
xa paddb,   XA0+XA66+0xfc
xa paddw,   XA0+XA66+0xfd
xa pshufb,  XA38+XA66+0x00
xa pmaddubsw,XA38+XA66+0x04
xa blendvps,XA38+XA66+0x14, XA_ZERO
xa pmovzxdq,XA38+XA66+0x35, XA_LOAD,16,16,8
xa pmaxsd,  XA38+XA66+0x3d
xa sha1nexte,XA38+0xc8
xa sha1msg1,XA38+0xc9
xa sha1msg2,XA38+0xca
xa sha256rnds2,XA38+0xcb, XA_ZERO
xa sha256msg1,XA38+0xcc
xa sha256msg2,XA38+0xcd
xa aesimc,  XA38+XA66+0xdb
xa aesenc,  XA38+XA66+0xdc
xa aesenclast,XA38+XA66+0xdd
xa pblendw, XA3A+XA66+0x0e,XA_LOAD,16,16,16,0,1
xa palignr, XA3A+XA66+0x0f,XA_LOAD,16,16,16,0,1
xa pextrd,  XA3A+XA66+0x16,XA_STORE,16,4,4,0,1
xa pinsrd,  XA3A+XA66+0x22,XA_LOAD,16,4,4,0,1
xa pclmulqdq,XA3A+XA66+0x44,XA_LOAD,16,16,16,0,1
xa sha1rnds4,XA3A+0xcc,XA_LOAD,16,16,16,0,1
xa aeskeygenassist,XA3A+XA66+0xdf,XA_LOAD,16,16,16,0,1

# Integer operations. W selects 32-bit or 64-bit GPRs.
.irp g,4,8
    .set _xa,XAV
    .if \g==8
        .set _xa,_xa+XAW
    .endif
    xa andn,_xa+XA38+0xf2,XA_MID,\g,\g,\g,\g
    xa bzhi,_xa+XA38+0xf5,XA_LAST,\g,\g,\g,\g
    xa shlx,_xa+XA38+XA66+0xf7,XA_LAST,\g,\g,\g,\g
    xa sarx,_xa+XA38+XAF3+0xf7,XA_LAST,\g,\g,\g,\g
    xa shrx,_xa+XA38+XAF2+0xf7,XA_LAST,\g,\g,\g,\g
    xa rorx,_xa+XA3A+XAF2+0xf0,XA_LOAD,\g,\g,\g,0,1
.endr

# Scalar transfers and lane extraction/insertion.
xa vmovd,XAV+XA0+XA66+0x6e,XA_LOAD,16,4,4
xa vmovd,XAV+XA0+XA66+0x7e,XA_STORE,16,4,4
xa vmovq,XAV+XAW+XA0+XA66+0x6e,XA_LOAD,16,8,0
xa vmovq,XAV+XAW+XA0+XA66+0x7e,XA_STORE,16,8,0
xa vmovss,XAV+XA0+XAF3+0x11,XA_STORE,16,0,4
xa vpextrq,XAV+XAW+XA3A+XA66+0x16,XA_STORE,16,8,8,0,1
xa vextractps,XAV+XA3A+XA66+0x17,XA_STORE,16,4,4,0,1
xa vpinsrd,XAV+XA3A+XA66+0x22,XA_MID,16,4,4,16,1
xa vbroadcasti128,XAV+XAL+XA38+XA66+0x5a,XA_LOAD,XA_Y,0,16
xa vinserti128,XAV+XAL+XA3A+XA66+0x38,XA_MID,XA_Y,16,16,XA_Y,1
xa vextracti128,XAV+XAL+XA3A+XA66+0x39,XA_STORE,XA_Y,16,16,0,1
xa vperm2i128,XAV+XAL+XA3A+XA66+0x46,XA_MID,XA_Y,XA_Y,XA_Y,XA_Y,1

# VEX.L selects the register size and usually the memory size as well.
.irp q,16,XA_Y
    .set _xa,XAV
    .set _half,8
    .if \q==XA_Y
        .set _xa,_xa+XAL
        .set _half,16
    .endif
    .set _a,_xa+XA0+XA66
    .set _b,_xa+XA38+XA66
    .set _c,_xa+XA3A+XA66
    xa vmovups,_xa+XA0+0x10,XA_LOAD,\q,\q,\q
    xa vmovups,_xa+XA0+0x11,XA_STORE,\q,0,\q
    xa vmovaps,_xa+XA0+0x28,XA_LOAD,\q,\q,\q
    xa vmovaps,_xa+XA0+0x29,XA_STORE,\q,0,\q
    xa vmovdqa,_a+0x6f,XA_LOAD,\q,\q,\q
    xa vmovdqa,_a+0x7f,XA_STORE,\q,\q,\q
    xa vmovdqu,_xa+XA0+XAF3+0x6f,XA_LOAD,\q,\q,\q
    xa vmovdqu,_xa+XA0+XAF3+0x7f,XA_STORE,\q,0,\q
    xa vpmovmskb,_a+0xd7,XA_LOAD,4,\q,0
    xa vpshufd,_a+0x70,XA_LOAD,\q,\q,\q,0,1
    xa vpshufhw,_xa+XA0+XAF3+0x70,XA_LOAD,\q,\q,\q,0,1
    xa vpshuflw,_xa+XA0+XAF2+0x70,XA_LOAD,\q,\q,\q,0,1
    xa vptest,_b+0x17,XA_LOAD,\q,\q,\q
    xa vpmovzxbq,_b+0x32,XA_LOAD,\q,16,(_half/4)
    xa vpmovzxwd,_b+0x33,XA_LOAD,\q,16,_half
    xa vpmovzxdq,_b+0x35,XA_LOAD,\q,16,_half
    xa vpbroadcastb,_b+0x78,XA_LOAD,\q,16,1
    xa vpbroadcastw,_b+0x79,XA_LOAD,\q,16,2
    xa vpbroadcastd,_b+0x58,XA_LOAD,\q,16,4
    xa vpbroadcastq,_b+0x59,XA_LOAD,\q,16,8
    xa vpmaskmovd,_b+0x8c,XA_MID,\q,0,\q,\q
    xa vpmaskmovd,_b+0x8e,XA_MASK_STORE,\q,0,\q,\q
    xa vxorps,_xa+XA0+0x57,XA_MID,\q,\q,\q,\q
    xa vshufps,_xa+XA0+0xc6,XA_MID,\q,\q,\q,\q,1
    xa vpunpcklbw,_a+0x60,XA_MID,\q,\q,\q,\q
    xa vpcmpgtd,_a+0x66,XA_MID,\q,\q,\q,\q
    xa vpackuswb,_a+0x67,XA_MID,\q,\q,\q,\q
    xa vpunpckhbw,_a+0x68,XA_MID,\q,\q,\q,\q
    xa vpunpckhdq,_a+0x6a,XA_MID,\q,\q,\q,\q
    xa vpackssdw,_a+0x6b,XA_MID,\q,\q,\q,\q
    xa vpcmpeqb,_a+0x74,XA_MID,\q,\q,\q,\q
    xa vpcmpeqd,_a+0x76,XA_MID,\q,\q,\q,\q
    xa vpaddq,_a+0xd4,XA_MID,\q,\q,\q,\q
    xa vpsubusw,_a+0xd9,XA_MID,\q,\q,\q,\q
    xa vpand,_a+0xdb,XA_MID,\q,\q,\q,\q
    xa vpor,_a+0xeb,XA_MID,\q,\q,\q,\q
    xa vpxor,_a+0xef,XA_MID,\q,\q,\q,\q
    xa vpmaddwd,_a+0xf5,XA_MID,\q,\q,\q,\q
    xa vpsadbw,_a+0xf6,XA_MID,\q,\q,\q,\q
    xa vpsubd,_a+0xfa,XA_MID,\q,\q,\q,\q
    xa vpaddb,_a+0xfc,XA_MID,\q,\q,\q,\q
    xa vpaddd,_a+0xfe,XA_MID,\q,\q,\q,\q
    xa vpshufb,_b+0x00,XA_MID,\q,\q,\q,\q
    xa vpmaddubsw,_b+0x04,XA_MID,\q,\q,\q,\q
    xa vpackusdw,_b+0x2b,XA_MID,\q,\q,\q,\q
    xa vpcmpgtq,_b+0x37,XA_MID,\q,\q,\q,\q
    xa vpmaxsd,_b+0x3d,XA_MID,\q,\q,\q,\q
    xa vpalignr,_c+0x0f,XA_MID,\q,\q,\q,\q,1
    xa vblendvps,_c+0x4a,XA_BLEND,\q,\q,\q,\q
    xa vpsrlw,_a+0x71,XA_SHIFT,0,\q,0,\q,1,2
    xa vpsrld,_a+0x72,XA_SHIFT,0,\q,0,\q,1,2
    xa vpsrad,_a+0x72,XA_SHIFT,0,\q,0,\q,1,4
    xa vpslld,_a+0x72,XA_SHIFT,0,\q,0,\q,1,6
    xa vpsrlq,_a+0x73,XA_SHIFT,0,\q,0,\q,1,2
    xa vpsllq,_a+0x73,XA_SHIFT,0,\q,0,\q,1,6
.endr
