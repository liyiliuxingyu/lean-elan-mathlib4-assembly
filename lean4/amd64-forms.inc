# SPDX-License-Identifier: Apache-2.0
# Intel assembly forms used in the fixed Lean and Elan x86-64 objects.
# M+size denotes memory, X XMM and I an immediate or relative branch.
# A row is 28 bytes. The first 20 form the key: a 16-byte padded mnemonic
# and four operand classes. Unused operand slots are zero.
.equ M,32
.equ X,16
.equ I,64
.equ ESC,0x100                     # secondary 0F opcode map
.equ W,0x200                       # REX.W
.equ P66,0x400
.equ PF2,0x800
.equ PF3,0xc00
.equ STORE,1                       # r/m, reg
.equ LOAD,2                        # reg, r/m
.equ GROUP,3                       # r/m with /digit
.equ OPREG,4                       # low three bits of opcode
.equ ACC,5                         # accumulator only
.equ REL,6                         # target displacement
.equ CLCOUNT,7                     # r/m, cl
.equ SIGN8,9
.equ SIGN32,12
.equ SHIFTCL,8                     # r/m, reg, cl
.equ LIT0,32                       # implicit compare predicate
.equ LIT1,33
.equ LIT3,35
.equ LIT4,36
.set _ev_len,0
.set _ev_scale,0
.set _ev_mask,0
# Count emitted rows during macro expansion. The width of the .zero
# padding may not yet be absolute in LLVM's integrated assembler.
.set .Lenc_form_count,0
.macro enc_row name,a,b,c,opcode,mode=0,ext=0,tail=0,d=0
    .set .Lenc_form_count,.Lenc_form_count+1
1:  .ascii "\name"
    .zero 16-(.-1b)
    .byte \a,\b,\c,\d
    .short \opcode
    .byte \mode,\ext,\tail,_ev_len,_ev_scale,_ev_mask
.endm
.macro enc_group n,w,op,digit
    enc_row \n,\w,0,0,\op,GROUP,\digit
    enc_row \n,M+\w,0,0,\op,GROUP,\digit
.endm
.macro enc_load n,w,r,op
    enc_row \n,\w,\r,0,\op,LOAD
    enc_row \n,\w,M+\r,0,\op,LOAD
.endm
.macro enc_store n,w,op
    enc_row \n,\w,\w,0,\op,STORE
    enc_row \n,M+\w,\w,0,\op,STORE
.endm
.macro enc_regmem n,w,op
    enc_store \n,\w,\op
    enc_row \n,\w,M+\w,0,(\op)+2,LOAD
.endm
.macro enc_gimm n,w,op,digit,bytes
    enc_row \n,\w,I,0,\op,GROUP,\digit,\bytes
    enc_row \n,M+\w,I,0,\op,GROUP,\digit,\bytes
.endm
.macro enc_alu n,idx
    enc_regmem \n,1,8*\idx
    enc_row \n,1,I,0,8*\idx+4,ACC,0,1
    enc_gimm \n,1,0x80,\idx,1
    .irp w,2,4,8
        enc_width \w
        enc_regmem \n,\w,_ex+8*\idx+1
        # LLVM prefers the shorter signed immediate before an accumulator
        # form, then the long accumulator form before the generic ModR/M.
        enc_gimm \n,\w,_ex+0x83,\idx,SIGN8
        enc_row \n,\w,I,0,_ex+8*\idx+5,ACC,0,_wide
        enc_gimm \n,\w,_ex+0x81,\idx,_wide
    .endr
.endm
.macro enc_width w
    .set _ex,0
    .set _wide,\w
    .set _nz,1
    .if \w==1
        .set _nz,0
    .elseif \w==2
        .set _ex,P66
    .elseif \w==8
        .set _ex,W
        .set _wide,SIGN32
    .endif
.endm

.balign 8
.Lenc_forms:
# Transfers and integer operations.
.irp w,8,4,1,2
    enc_width \w
    enc_regmem mov,\w,_ex+0x88+_nz
    .if \w==8
        enc_row mov,8,I,0,W+0xc7,GROUP,0,SIGN32
        enc_row movabs,8,I,0,W+0xb8,OPREG,0,8
    .else
        enc_row mov,\w,I,0,_ex+0xb0+8*_nz,OPREG,0,\w
    .endif
    enc_row mov,M+\w,I,0,_ex+0xc6+_nz,GROUP,0,_wide
    enc_store test,\w,_ex+0x84+_nz
    enc_row test,\w,I,0,_ex+0xa8+_nz,ACC,0,_wide
    enc_gimm test,\w,_ex+0xf6+_nz,0,_wide
    enc_row xchg,M+\w,\w,0,_ex+0x86+_nz,STORE
    enc_row xchg,\w,\w,0,_ex+0x86+_nz,LOAD
    enc_group inc,\w,_ex+0xfe+_nz,0
    enc_group dec,\w,_ex+0xfe+_nz,1
    enc_group not,\w,_ex+0xf6+_nz,2
    enc_group neg,\w,_ex+0xf6+_nz,3
    enc_group mul,\w,_ex+0xf6+_nz,4
    enc_group imul,\w,_ex+0xf6+_nz,5
    enc_group div,\w,_ex+0xf6+_nz,6
    enc_group idiv,\w,_ex+0xf6+_nz,7
.endr
enc_alu add,0
enc_alu or,1
enc_alu adc,2
enc_alu sbb,3
enc_alu and,4
enc_alu sub,5
enc_alu xor,6
enc_alu cmp,7

.irp w,2,4,8
    enc_width \w
    enc_row lea,\w,M,0,_ex+0x8d,LOAD
    enc_load movzx,\w,1,_ex+ESC+0xb6
    enc_load movsx,\w,1,_ex+ESC+0xbe
    .if \w!=2
        enc_load movzx,\w,2,_ex+ESC+0xb7
        enc_load movsx,\w,2,_ex+ESC+0xbf
    .endif
    enc_load imul,\w,\w,_ex+ESC+0xaf
    enc_load tzcnt,\w,\w,_ex+PF3+ESC+0xbc
    enc_store bt,\w,_ex+ESC+0xa3
    enc_store bts,\w,_ex+ESC+0xab
    enc_load bsr,\w,\w,_ex+ESC+0xbd
    enc_load bsf,\w,\w,_ex+ESC+0xbc
    .if \w!=2
        enc_load lzcnt,\w,\w,_ex+PF3+ESC+0xbd
        enc_row bswap,\w,0,0,_ex+ESC+0xc8,OPREG
    .endif
    enc_store btr,\w,_ex+ESC+0xb3
    enc_store btc,\w,_ex+ESC+0xbb
    enc_store cmpxchg,\w,_ex+ESC+0xb1
    enc_store xadd,\w,_ex+ESC+0xc1
    enc_gimm bt,\w,_ex+ESC+0xba,4,1
    enc_gimm bts,\w,_ex+ESC+0xba,5,1
    enc_gimm btr,\w,_ex+ESC+0xba,6,1
    enc_gimm btc,\w,_ex+ESC+0xba,7,1
    .irp m,0,M
        enc_row shld,\m+\w,\w,I,_ex+ESC+0xa4,STORE,0,1
        enc_row shrd,\m+\w,\w,I,_ex+ESC+0xac,STORE,0,1
        enc_row shld,\m+\w,\w,1,_ex+ESC+0xa5,SHIFTCL
        enc_row shrd,\m+\w,\w,1,_ex+ESC+0xad,SHIFTCL
        enc_row imul,\w,\m+\w,I,_ex+0x6b,LOAD,0,SIGN8
        enc_row imul,\w,\m+\w,I,_ex+0x69,LOAD,0,_wide
    .endr
.endr
enc_load movsxd,8,4,W+0x63
.macro enc_shift name,digit
    .irp w,1,2,4,8
        enc_width \w
        enc_group \name,\w,_ex+0xd0+_nz,\digit
        enc_gimm \name,\w,_ex+0xc0+_nz,\digit,1
        enc_row \name,\w,1,0,_ex+0xd2+_nz,CLCOUNT,\digit
        enc_row \name,M+\w,1,0,_ex+0xd2+_nz,CLCOUNT,\digit
    .endr
.endm
enc_shift rol,0
enc_shift ror,1
enc_shift rcl,2
enc_shift rcr,3
enc_shift shl,4
enc_shift shr,5
enc_shift sar,7

# Control flow. Local long branches are explicitly marked {disp32}.
enc_row ret,0,0,0,0xc3
enc_row int3,0,0,0,0xcc
enc_row int,I,0,0,0xcd,0,0,1
enc_row cpuid,0,0,0,ESC+0xa2
enc_row prefetcht0,M+1,0,0,ESC+0x18,GROUP,1
enc_row prefetcht1,M+1,0,0,ESC+0x18,GROUP,2
enc_row prefetchnta,M+1,0,0,ESC+0x18,GROUP,0
enc_store cmpxchg,1,ESC+0xb0
enc_store xadd,1,ESC+0xc0
enc_row jrcxz,I,0,0,0xe3,REL,0,SIGN8
enc_row loop,I,0,0,0xe2,REL,0,SIGN8
enc_row ldmxcsr,M+4,0,0,ESC+0xae,GROUP,2
enc_row stmxcsr,M+4,0,0,ESC+0xae,GROUP,3
enc_row clflush,M+1,0,0,ESC+0xae,GROUP,7
enc_row rdrand,8,0,0,W+ESC+0xc7,GROUP,6
enc_row rdseed,8,0,0,W+ESC+0xc7,GROUP,7
enc_row cmpxchg16b,M+16,0,0,W+ESC+0xc7,GROUP,1
enc_row cbw,0,0,0,P66+0x98
enc_row cwde,0,0,0,0x98
.ifdef SCALAR_ELF
enc_row syscall,0,0,0,ESC+0x05
.endif
enc_row ud2,0,0,0,ESC+0x0b
enc_row pause,0,0,0,PF3+0x90
enc_row prefetcht2,M+1,0,0,ESC+0x18,GROUP,3
enc_row nop,0,0,0,0x90
enc_row lock,0,0,0,0xf0
enc_row cdqe,0,0,0,W+0x98
enc_row cwd,0,0,0,P66+0x99
enc_row cdq,0,0,0,0x99
enc_row cqo,0,0,0,W+0x99
enc_row push,8,0,0,0x50,OPREG
enc_row pop,8,0,0,0x58,OPREG
enc_row push,I,0,0,0x6a,0,0,SIGN8
enc_row push,I,0,0,0x68,0,0,SIGN32
enc_row push,M+8,0,0,0xff,GROUP,6
enc_row pop,M+8,0,0,0x8f,GROUP,0
enc_group call,8,0xff,2
enc_group jmp,8,0xff,4
enc_row call,I,0,0,0xe8,REL,0,SIGN32
enc_row jmp,I,0,0,0xeb,REL,0,SIGN8
enc_row jmp,I,0,0,0xe9,REL,0,SIGN32
.set _cc,0
.irp cc,o,no,b,ae,e,ne,be,a,s,ns,p,np,l,ge,le,g
    enc_row j\cc,I,0,0,0x70+_cc,REL,0,SIGN8
    enc_row j\cc,I,0,0,ESC+0x80+_cc,REL,0,SIGN32
    enc_group set\cc,1,ESC+0x90+_cc,0
    enc_load cmov\cc,4,4,ESC+0x40+_cc
    enc_load cmov\cc,8,8,W+ESC+0x40+_cc
    enc_load cmov\cc,2,2,P66+ESC+0x40+_cc
    .set _cc,_cc+1
.endr

# SSE/SSE2. The size of an XMM register is independent of the memory width.
.macro enc_vec name,op,mem=16,imm=0
    .if \imm==1
        enc_row \name,X,X,I,ESC+\op,LOAD,0,1
        enc_row \name,X,M+\mem,I,ESC+\op,LOAD,0,1
    .else
        enc_row \name,X,X,0,ESC+\op,LOAD,0,\imm
        enc_row \name,X,M+\mem,0,ESC+\op,LOAD,0,\imm
    .endif
.endm
.macro enc_copy name,load,store,mem
    enc_vec \name,\load,\mem
    enc_row \name,M+\mem,X,0,ESC+\store,STORE
.endm
enc_copy movups,0x10,0x11,16
enc_copy movupd,P66+0x10,P66+0x11,16
enc_copy movaps,0x28,0x29,16
enc_copy movapd,P66+0x28,P66+0x29,16
enc_copy movdqa,P66+0x6f,P66+0x7f,16
enc_copy movdqu,PF3+0x6f,PF3+0x7f,16
enc_copy movss,PF3+0x10,PF3+0x11,4
enc_copy movsd,PF2+0x10,PF2+0x11,8
enc_row movlhps,X,X,0,ESC+0x16,LOAD
enc_row movlps,M+8,X,0,ESC+0x13,STORE
enc_row movlpd,M+8,X,0,P66+ESC+0x13,STORE
enc_load movd,X,4,P66+ESC+0x6e
enc_row movd,4,X,0,P66+ESC+0x7e,STORE
enc_row movd,M+4,X,0,P66+ESC+0x7e,STORE
enc_row movq,X,8,0,P66+W+ESC+0x6e,LOAD
enc_row movq,8,X,0,P66+W+ESC+0x7e,STORE
enc_row movq,X,M+8,0,PF3+ESC+0x7e,LOAD
enc_row movq,M+8,X,0,P66+ESC+0xd6,STORE
enc_row pinsrw,X,4,I,P66+ESC+0xc4,LOAD,0,1
enc_row pinsrw,X,M+2,I,P66+ESC+0xc4,LOAD,0,1
enc_row movq,X,X,0,PF3+ESC+0x7e,LOAD
enc_row movlps,X,M+8,0,ESC+0x12,LOAD
enc_vec cmpunordps,0xc2,16,35
enc_vec cmpnltps,0xc2,16,37
enc_vec cmplepd,P66+0xc2,16,34
enc_vec cmpunordpd,P66+0xc2,16,35
enc_vec cmpnltpd,P66+0xc2,16,37
enc_vec cmpnltsd,PF2+0xc2,8,37
enc_vec cmpnltss,PF3+0xc2,4,37
enc_vec shufps,0xc6,16,1
enc_vec shufpd,P66+0xc6,16,1
enc_vec pshufd,P66+0x70,16,1
enc_vec pshufhw,PF3+0x70,16,1
enc_vec pshuflw,PF2+0x70,16,1
enc_vec punpcklbw,P66+0x60
enc_vec punpcklwd,P66+0x61
enc_vec punpckldq,P66+0x62
enc_vec punpckhdq,P66+0x6a
enc_vec punpcklqdq,P66+0x6c
enc_vec packuswb,P66+0x67
enc_vec paddq,P66+0xd4
enc_vec pand,P66+0xdb
enc_vec por,P66+0xeb
enc_vec pxor,P66+0xef
enc_vec pmuludq,P66+0xf4
enc_vec addpd,P66+0x58
enc_vec mulpd,P66+0x59
enc_vec packsswb,P66+0x63
enc_vec packssdw,P66+0x6b
enc_vec paddd,P66+0xfe
enc_vec pandn,P66+0xdf
enc_vec pcmpeqb,P66+0x74
enc_vec pcmpeqd,P66+0x76
enc_vec pcmpgtd,P66+0x66
enc_vec psubd,P66+0xfa
enc_vec psubq,P66+0xfb
enc_vec psrlq,P66+0xd3
enc_vec unpcklps,0x14
enc_vec cvtdq2pd,PF3+0xe6,8
enc_row movhpd,M+8,X,0,P66+ESC+0x17,STORE
enc_row movmskpd,4,X,0,P66+ESC+0x50,LOAD
enc_row movmskps,4,X,0,ESC+0x50,LOAD
enc_row pmovmskb,4,X,0,P66+ESC+0xd7,LOAD
enc_row pextrw,4,X,I,P66+ESC+0xc5,LOAD,0,1
enc_row psllw,X,I,0,P66+ESC+0x71,GROUP,6,1
enc_row psrad,X,I,0,P66+ESC+0x72,GROUP,4,1
enc_row psrlq,X,I,0,P66+ESC+0x73,GROUP,2,1
enc_vec cmpneqpd,P66+0xc2,16,LIT4
enc_vec cmpltsd,PF2+0xc2,8,LIT1
enc_vec cmpneqsd,PF2+0xc2,8,LIT4
enc_vec subpd,P66+0x5c
enc_vec divpd,P66+0x5e
enc_vec ucomiss,0x2e,4
enc_vec ucomisd,P66+0x2e,8
enc_vec unpcklpd,P66+0x14
enc_vec unpckhpd,P66+0x15
enc_vec xorps,0x57
enc_vec xorpd,P66+0x57
enc_vec andps,0x54
enc_vec andpd,P66+0x54
enc_vec andnps,0x55
enc_vec andnpd,P66+0x55
enc_vec orps,0x56
enc_vec orpd,P66+0x56
enc_vec cvtsd2ss,PF2+0x5a,8
enc_vec cvtss2sd,PF3+0x5a,4
.macro enc_scalar suf,p,w
    enc_vec add\suf,\p+0x58,\w
    enc_vec mul\suf,\p+0x59,\w
    enc_vec sub\suf,\p+0x5c,\w
    enc_vec min\suf,\p+0x5d,\w
    enc_vec div\suf,\p+0x5e,\w
    enc_vec max\suf,\p+0x5f,\w
    enc_vec sqrt\suf,\p+0x51,\w
    enc_vec cmpeq\suf,\p+0xc2,\w,LIT0
    enc_vec cmpunord\suf,\p+0xc2,\w,LIT3
    enc_row cvtt\suf\()2si,4,X,0,\p+ESC+0x2c,LOAD
    enc_row cvtt\suf\()2si,8,X,0,\p+W+ESC+0x2c,LOAD
    enc_load cvtsi2\suf,X,4,\p+ESC+0x2a
    enc_load cvtsi2\suf,X,8,\p+W+ESC+0x2a
.endm
enc_scalar sd,PF2,8
enc_scalar ss,PF3,4
.macro x87_mem name,code,group,width
    enc_row \name,M+\width,0,0,\code,GROUP,\group
.endm
.include "lean4/amd64-x87.inc"
.purgem x87_mem

# Form expansion for a single direct or memory r/m argument.
.macro xa_row name,code,mode,r,b,v,imm,digit
    .set _tailkey,0
    .if \imm
        .set _tailkey,I
    .endif
    .if \mode==XA_LOAD
        enc_row \name,\r,\b,_tailkey,\code,LOAD,0,\imm
    .elseif \mode==XA_STORE
        enc_row \name,\b,\r,_tailkey,\code,STORE,0,\imm
    .elseif \mode==XA_MID
        enc_row \name,\r,\v,\b,\code,XA_MID,0,\imm,_tailkey
    .elseif \mode==XA_LAST
        enc_row \name,\r,\b,\v,\code,XA_LAST
    .elseif \mode==XA_MASK_STORE
        enc_row \name,\b,\v,\r,\code,XA_MASK_STORE
    .elseif \mode==XA_SHIFT
        enc_row \name,\v,\b,I,\code,XA_SHIFT,\digit,1
    .elseif \mode==XA_ZERO
        enc_row \name,\r,\b,X,\code,XA_ZERO
    .elseif \mode==XA_BLEND
        enc_row \name,\r,\v,\b,\code,XA_BLEND,0,0,\r
    .elseif \mode==XA_FMA4
        enc_row \name,\r,\v,\r,\code,XA_FMA4,0,0,\b
    .else
        .error "unsupported extended x64 form"
    .endif
.endm
.macro xa name,code,mode=XA_LOAD,reg=16,rm=16,mem=16,v=0,imm=0,ext=0
    .if \rm
        xa_row \name,\code,\mode,\reg,\rm,\v,\imm,\ext
    .endif
    .if \mem
        xa_row \name,\code,\mode,\reg,M+(\mem),\v,\imm,\ext
    .endif
.endm
.include "lean4/amd64-extended.inc"
.purgem xa
.purgem xa_row
enc_row vzeroall,0,0,0,XAV+XAL+XA0+0x77
enc_row vzeroupper,0,0,0,XAV+XA0+0x77
.ifdef ELAN_TEXT
enc_vec cmpltpd,P66+0xc2,16,LIT1
enc_vec cmpnless,PF3+0xc2,4,38
enc_vec cmpnlesd,PF2+0xc2,8,38
.endif
enc_vec cmplesd,PF2+0xc2,8,34
enc_vec cmpltss,PF3+0xc2,4,LIT1
enc_vec cmpneqss,PF3+0xc2,4,LIT4
enc_row psrlw,X,I,0,P66+ESC+0x71,GROUP,2,1
enc_row psraw,X,I,0,P66+ESC+0x71,GROUP,4,1
enc_row psrld,X,I,0,P66+ESC+0x72,GROUP,2,1
enc_row pslld,X,I,0,P66+ESC+0x72,GROUP,6,1
enc_row psrldq,X,I,0,P66+ESC+0x73,GROUP,3,1
enc_row psllq,X,I,0,P66+ESC+0x73,GROUP,6,1
enc_row pslldq,X,I,0,P66+ESC+0x73,GROUP,7,1
.Lenc_forms_end:
.if .Lenc_form_count>=4096
    .error "x64 form index is full"
.endif
