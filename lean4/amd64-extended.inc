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
.ifdef ELAN_TEXT
.equ XA_FMA4,15                    # reg, vvvv, register in imm8, rm
.endif
.equ XA_BLEND,14                   # reg, vvvv, rm, register in imm8
.equ XA_K,25
.equ XA_MM,26
.equ XA_Z,28
.equ XA_Y,24                       # YMM operand tag below M=32
.endif

.set _ev_len,0
.set _ev_scale,0
.set _ev_mask,0
# xa name, opcode, order, reg width, direct rm width, memory width,
#    vvvv width, immediate byte count, group selector
# A zero rm or memory width disallows that kind of operand. XMM is 16.
.ifdef ELAN_TEXT
xa psrlw,   XA0+XA66+0xd1
xa psllw,   XA0+XA66+0xf1
xa comiss,  XA0+0x2f, XA_LOAD,16,16,4
xa vpextrd, XAV+XA3A+XA66+0x16, XA_STORE,16,4,4,0,1
xa vfmadd213sd,XAV+XA38+XA66+XAW+0xa9,XA_MID,16,16,8,16
xa vfmadd213ss,XAV+XA38+XA66+0xa9,XA_MID,16,16,4,16
xa vfmaddsd,XAV+XA3A+XA66+XAW+0x6b,XA_FMA4,16,16,0,16
xa vfmaddss,XAV+XA3A+XA66+XAW+0x6a,XA_FMA4,16,16,0,16
.endif
xa addps,   XA0+0x58
xa mulps,   XA0+0x59
xa subps,   XA0+0x5c
xa divps,   XA0+0x5e
xa movhpd,  XA0+XA66+0x16, XA_LOAD,16,0,8
xa movsldup,XA0+XAF3+0x12
xa movshdup,XA0+XAF3+0x16
xa cvttpd2dq,XA0+XA66+0xe6
xa pcmpgtw, XA0+XA66+0x65
xa pmullw,  XA0+XA66+0xd5
xa pmulhuw, XA0+XA66+0xe4
xa pmaxsw,  XA0+XA66+0xee
xa pslld,   XA0+XA66+0xf2
xa psllq,   XA0+XA66+0xf3
xa aesdec,  XA38+XA66+0xde
xa aesdeclast,XA38+XA66+0xdf
xa movbe,   XA38+0xf0, XA_LOAD,4,0,4
xa movbe,   XA38+0xf1, XA_STORE,4,0,4
xa movbe,   XA38+XAW+0xf0, XA_LOAD,8,0,8
xa movbe,   XA38+XAW+0xf1, XA_STORE,8,0,8
xa adcx,    XA38+XA66+0xf6, XA_LOAD,4,4,4
xa adcx,    XA38+XA66+XAW+0xf6, XA_LOAD,8,8,8
xa adox,    XA38+XAF3+0xf6, XA_LOAD,4,4,4
xa adox,    XA38+XAF3+XAW+0xf6, XA_LOAD,8,8,8
xa mulx,    XAV+XA38+XAF2+XAW+0xf6,XA_MID,8,8,8,8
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

# MMX and opmask register files have eight entries each.
xa movd,  XA0+0x6e, XA_LOAD,XA_MM,4,4
xa movq,  XA0+0x6f, XA_LOAD,XA_MM,XA_MM,8
xa movq,  XA0+0x7f, XA_STORE,XA_MM,0,8
xa por,   XA0+0xeb, XA_LOAD,XA_MM,XA_MM,8
xa psrlq, XA0+0xd3, XA_LOAD,XA_MM,XA_MM,8
xa psllq, XA0+0xf3, XA_LOAD,XA_MM,XA_MM,8
xa kmovb, XAV+XA0+XA66+0x90, XA_LOAD,XA_K,XA_K,1
xa kmovw, XAV+XA0+0x90, XA_LOAD,XA_K,XA_K,2
xa kmovq, XAV+XA0+XAW+0x90, XA_LOAD,XA_K,XA_K,8
xa kmovb, XAV+XA0+XA66+0x92, XA_LOAD,XA_K,4,0
xa kmovb, XAV+XA0+XA66+0x93, XA_LOAD,4,XA_K,0
xa kmovd, XAV+XA0+XAF2+0x92, XA_LOAD,XA_K,4,0
xa kmovq, XAV+XA0+XAF2+XAW+0x92, XA_LOAD,XA_K,8,0

# The two XOP rotate instructions use map 8. Reserve internal map tag 3.
xa vprotd,XAV+0x3100+0xc2,XA_LOAD,16,16,16,0,1
xa vprotq,XAV+0x3100+0xc3,XA_LOAD,16,16,16,0,1
xa vmovq,XAV+XA0+XAF3+0x7e,XA_LOAD,16,16,8
xa vmovq,XAV+XA0+XA66+0xd6,XA_STORE,16,0,8
xa vpextrb,XAV+XA3A+XA66+0x14,XA_STORE,16,4,1,0,1
xa vpextrw,XAV+XA3A+XA66+0x15,XA_STORE,16,0,2,0,1
xa vpinsrq,XAV+XA3A+XA66+XAW+0x22,XA_MID,16,8,8,16,1
xa vbroadcastss,XAV+XAL+XA38+XA66+0x18,XA_LOAD,XA_Y,0,4
xa vpermq,XAV+XAL+XA3A+XA66+XAW+0x00,XA_LOAD,XA_Y,XA_Y,XA_Y,0,1
xa vpermd,XAV+XAL+XA38+XA66+0x36,XA_MID,XA_Y,XA_Y,XA_Y,XA_Y
xa vsm3msg1,XAV+XA38+0xda,XA_MID,16,16,16,16
xa vsm3msg2,XAV+XA38+XA66+0xda,XA_MID,16,16,16,16
xa vsm3rnds2,XAV+XA3A+XA66+0xde,XA_MID,16,16,16,16,1
xa vsm4key4,XAV+XA38+XAF3+0xda,XA_MID,16,16,16,16
xa vsm4rnds4,XAV+XA38+XAF2+0xda,XA_MID,16,16,16,16
xa vsha512rnds2,XAV+XAL+XA38+XAF2+0xcb,XA_MID,XA_Y,16,16,XA_Y
xa vsha512msg1,XAV+XAL+XA38+XAF2+0xcc,XA_LOAD,XA_Y,16,16
xa vsha512msg2,XAV+XAL+XA38+XAF2+0xcd,XA_LOAD,XA_Y,XA_Y,XA_Y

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
    xa vmovupd,_a+0x10,XA_LOAD,\q,\q,\q
    xa vmovupd,_a+0x11,XA_STORE,\q,0,\q
    xa vmovapd,_a+0x28,XA_LOAD,\q,\q,\q
    xa vmovapd,_a+0x29,XA_STORE,\q,0,\q
    xa vmovmskpd,_a+0x50,XA_LOAD,4,\q,0
    xa vmovshdup,_xa+XA0+XAF3+0x16,XA_LOAD,\q,\q,\q
    xa vpmuludq,_a+0xf4,XA_MID,\q,\q,\q,\q
    xa vpmulhuw,_a+0xe4,XA_MID,\q,\q,\q,\q
    xa vpandn,_a+0xdf,XA_MID,\q,\q,\q,\q
    xa vpcmpgtb,_a+0x64,XA_MID,\q,\q,\q,\q
    xa vpunpckldq,_a+0x62,XA_MID,\q,\q,\q,\q
    xa vpunpcklqdq,_a+0x6c,XA_MID,\q,\q,\q,\q
    xa vpunpckhqdq,_a+0x6d,XA_MID,\q,\q,\q,\q
    xa vpsubb,_a+0xf8,XA_MID,\q,\q,\q,\q
    xa vpsubq,_a+0xfb,XA_MID,\q,\q,\q,\q
    xa vpsubusb,_a+0xd8,XA_MID,\q,\q,\q,\q
    xa vpsllw,_a+0x71,XA_SHIFT,0,\q,0,\q,1,6
    xa vpslldq,_a+0x73,XA_SHIFT,0,\q,0,\q,1,7
    xa vpsrldq,_a+0x73,XA_SHIFT,0,\q,0,\q,1,3
    xa vpcmpeqq,_b+0x29,XA_MID,\q,\q,\q,\q
    xa vaesenc,_b+0xdc,XA_MID,\q,\q,\q,\q
    xa vaesenclast,_b+0xdd,XA_MID,\q,\q,\q,\q
    xa vaesdec,_b+0xde,XA_MID,\q,\q,\q,\q
    xa vaesdeclast,_b+0xdf,XA_MID,\q,\q,\q,\q
    xa vpmadd52luq,_b+XAW+0xb4,XA_MID,\q,\q,\q,\q
    xa vpmadd52huq,_b+XAW+0xb5,XA_MID,\q,\q,\q,\q
    xa vpblendd,_c+0x02,XA_MID,\q,\q,\q,\q,1
    xa vpblendw,_c+0x0e,XA_MID,\q,\q,\q,\q,1
    xa vpclmulqdq,_c+0x44,XA_MID,\q,\q,\q,\q,1
    xa vblendpd,_c+0x0d,XA_MID,\q,\q,\q,\q,1
    xa vblendvpd,_c+0x4b,XA_BLEND,\q,\q,\q,\q
    xa vpblendvb,_c+0x4c,XA_BLEND,\q,\q,\q,\q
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
.include "lean4/amd64-evex.inc"
