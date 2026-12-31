# SPDX-License-Identifier: Apache-2.0
# Intel syntax for the x86-64 instructions used by the fixed Lean builds.
# No system calls, runtime tables, LLVM dependency or input code execution.
# Private SysV ABI, shared by Windows and Linux. RDI = input, RSI = bytes
# available, RDX = output, RCX = capacity (at least 192). Return length
# 1..15 or zero. A successful line begins with a tab, with no final LF.
# Section ownership, labels and relocation expressions belong to the caller.
# NOP padding is reported as nop plus its original length.

.intel_syntax noprefix
.ifdef LEANASM_COFF
.section .rdata,"dr"
.else
.section .rodata
.endif

.macro dx_table group,words:vararg
.Ldx_tbl_\group:
    .irp word,\words
1:      .asciz "\word"
        .if (.-1b)<12
            .zero 12-(.-1b)
        .endif
    .endr
.endm
dx_table byte,al,cl,dl,bl,spl,bpl,sil,dil,r8b,r9b,r10b,r11b,r12b,r13b,r14b,r15b
dx_table high,ah,ch,dh,bh
dx_table word,ax,cx,dx,bx,sp,bp,si,di,r8w,r9w,r10w,r11w,r12w,r13w,r14w,r15w
dx_table dword,eax,ecx,edx,ebx,esp,ebp,esi,edi,r8d,r9d,r10d,r11d,r12d,r13d,r14d,r15d
dx_table qword,rax,rcx,rdx,rbx,rsp,rbp,rsi,rdi,r8,r9,r10,r11,r12,r13,r14,r15,rip
dx_table xmm,xmm0,xmm1,xmm2,xmm3,xmm4,xmm5,xmm6,xmm7,xmm8,xmm9,xmm10,xmm11,xmm12,xmm13,xmm14,xmm15,xmm16,xmm17,xmm18,xmm19,xmm20,xmm21,xmm22,xmm23,xmm24,xmm25,xmm26,xmm27,xmm28,xmm29,xmm30,xmm31
dx_table arith,add,or,adc,sbb,and,sub,xor,cmp
dx_table shift,rol,ror,rcl,rcr,shl,shr,invalid,sar
dx_table unary,test,invalid,not,neg,mul,imul,div,idiv
dx_table ff,inc,dec,call,invalid,jmp,invalid,push,invalid
dx_table jcc,jo,jno,jb,jae,je,jne,jbe,ja,js,jns,jp,jnp,jl,jge,jle,jg
dx_table cmov,cmovo,cmovno,cmovb,cmovae,cmove,cmovne,cmovbe,cmova,cmovs,cmovns,cmovp,cmovnp,cmovl,cmovge,cmovle,cmovg
dx_table set,seto,setno,setb,setae,sete,setne,setbe,seta,sets,setns,setp,setnp,setl,setge,setle,setg
.macro dx_names names:vararg
    .irp n,\names
.Ldx_m_\n: .asciz "\n"
    .endr
.endm
.ifdef ELAN_TEXT
dx_names cmpltpd,cmpnless,cmpnlesd
.endif
dx_names ret,int3,lock,cdqe,cwde,cbw,cqo,cdq,cwd,push,pop,mov,movabs,movsxd,xchg,lea,test,imul,call,jmp,nop
dx_names movzx,movsx,bt,bts,tzcnt,movups,movupd,movaps,movapd,movsd,movss,movlps,movlpd,movlhps
dx_names movq,movd,movdqa,movdqu,ucomisd,ucomiss,pinsrw,shufps,shufpd,pshufd,pshuflw,pshufhw
dx_names unpcklpd,unpckhpd,punpcklbw,punpcklwd,punpckldq,punpckhdq,punpcklqdq,packuswb
dx_names subpd,divpd,paddq,pand,por,pxor,pmuludq,cvttsd2si,cvttss2si,cvtsi2sd,cvtsi2ss,sqrtsd,sqrtss
dx_names andps,andnps,orps,xorps,andpd,andnpd,orpd,xorpd
dx_names addsd,mulsd,cvtsd2ss,subsd,minsd,divsd,maxsd,addss,mulss,cvtss2sd,subss,minss,divss,maxss
dx_names cmpeqsd,cmpeqss,cmpunordsd,cmpunordss,cmpneqpd,cmpltsd,cmpneqsd
.ifdef SCALAR_ELF
dx_names syscall
.endif
dx_names ud2,pause,prefetcht2,shld,shrd,bsr,btr,cmpxchg,xadd,psllw,psrad,psrlq
dx_names addpd,mulpd,packsswb,packssdw,paddd,pandn,pcmpeqb,pcmpeqd,pcmpgtd,psubd,psubq
dx_names unpcklps,cvtdq2pd,movhpd,movmskpd,movmskps,pmovmskb,pextrw
dx_names bsf,bswap,cmpxchg16b,int,cpuid,lzcnt
dx_table bits,bt,bts,btr,btc
dx_table shift71,invalid,invalid,psrlw,invalid,psraw,invalid,psllw,invalid
dx_table shift72,invalid,invalid,psrld,invalid,psrad,invalid,pslld,invalid
dx_table shift73,invalid,invalid,psrlq,psrldq,invalid,invalid,psllq,pslldq
dx_names cmplesd,cmpltss,cmpneqss
dx_names cmpnltps,cmpunordps,cmplepd,cmpunordpd,cmpnltpd,cmpnltsd,cmpnltss
dx_names jrcxz,loop,rdrand,rdseed,btc,clflush,ldmxcsr,stmxcsr
dx_table hint,prefetchnta,prefetcht0,prefetcht1,prefetcht2
.include "lean4/amd64-literals.inc"
.Ldx_addrprefix: .asciz "addr32 "
.Ldx_dsprefix: .asciz "ds "
.Ldx_dataprefix: .asciz "data16 "
.Ldx_byteptr:  .asciz "byte ptr "
.Ldx_wordptr:  .asciz "word ptr "
.Ldx_dwordptr: .asciz "dword ptr "
.Ldx_tbyteptr: .asciz "tbyte ptr "
.macro x87_mem name,code,group,width
1:  .byte \code,\group,\width
    .asciz "\name"
    .zero 12-(.-1b)
.endm
.Ldx_fpu_mem:
.include "lean4/amd64-x87.inc"
.Ldx_fpu_end:
.purgem x87_mem
.Ldx_qwordptr: .asciz "qword ptr "
.Ldx_xmmptr:   .asciz "xmmword ptr "
.Ldx_plus:     .asciz " + "
.Ldx_minus:    .asciz " - "
.Ldx_comma:    .asciz ", "
.Ldx_cl:       .asciz "cl"

.text
# The first 32 bytes are a private, zero-padded window. Even a truncated
# ModR/M + SIB + disp32 + imm64 cannot cause an out-of-bounds source read.
.equ DX_OUT,32
.equ DX_LEN,40
.equ DX_PFX,44                       # none, 66, F2, F3
.equ DX_PAD,48                       # CS or repeated 66 for NOPs and TLS
.equ DX_M,52
.equ DX_REG,56
.equ DX_RM,60
.equ DX_BASE,64                      # 16 = RIP, 17 = absent
.equ DX_INDEX,68                     # 16 = absent
.equ DX_SCALE,72
.equ DX_DISP,76
.equ DX_REGW,80                      # register width override
.equ DX_RMW,84                       # direct r/m register width override
.equ DX_MEMW,88                      # memory width override, -1 for lea
.equ DX_DIR,92                       # 1 = register first
.equ DX_IMM,96                       # byte count, -1 = u8, -2 = CL
.equ DX_EXT,100                      # /digit without REX.R
.equ DX_SEG,104                      # FS/GS memory override
.equ DX_ADDR32,108
.equ DX_V,112
.equ DX_EV,116
.equ DX_MASK,117
.equ DX_EXTRA,118
.equ DX_FRAME,120

.macro dx_name name
    lea rbx,[rip+.Ldx_m_\name]
.endm
.macro dx_select group
    lea rbx,[rip+.Ldx_tbl_\group]
    imul eax,eax,12
    add rbx,rax
.endm
.macro dx_put text
    .ifc \text,comma
        cmp byte ptr [rbp+DX_MASK],0
        je .Ldx_comma_\@
        call .Ldx_ev_decorate
.Ldx_comma_\@:
    .endif
    lea rsi,[rip+.Ldx_\text]
    call .Ldx_string
.endm
.macro dx_char val
    mov byte ptr [rdi],\val
    inc rdi
.endm

.globl lean_asm_decode_x64
lean_asm_decode_x64:
    xor eax,eax
    test rdi,rdi
    jz .Ldx_return
    test rsi,rsi
    jz .Ldx_return
    test rdx,rdx
    jz .Ldx_return
    cmp rcx,192
    jb .Ldx_return
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp,DX_FRAME
    mov rbp,rsp
    mov r8,rdi
    mov r9,rsi
    mov rdi,rbp
    mov ecx,DX_FRAME/8
    rep stosq
    mov ecx,15
    cmp r9,rcx
    cmovb ecx,r9d
    mov [rbp+DX_LEN],ecx
    mov [rbp+DX_OUT],rdx
    mov rdi,rbp
    mov rsi,r8
    rep movsb
    mov rdi,rdx
    dx_char 9
    mov r12,rbp
    xor r15d,r15d                    # REX byte, zero if absent
    mov r14d,4                       # default width in bytes
    movzx eax,word ptr [rbp]
    .ifdef ELAN_TEXT
    cmp ax,0x9248
    je .Ldx_literal
    .endif
    cmp ax,0xf266
    je .Ldx_literal
    cmp ax,0xf366
    je .Ldx_literal
    cmp ax,0x66f3
    je .Ldx_literal
    cmp al,0xf3
    jne 1f
    and ah,0xfc
    cmp ah,0x6c
    je .Ldx_literal
    mov ah,[rbp+1]
1:  cmp al,0x66
    jne 2f
    cmp ah,0xed
    je .Ldx_literal
    cmp ah,0xef
    je .Ldx_literal
2:  mov ecx,eax
    and cl,0xfc
    cmp cl,0xec
    je .Ldx_literal
    mov ecx,eax
    cmp al,0x44
    jne 3f
    mov cx,[rbp+1]
3:  and cx,0xfdff
    cmp cx,0x200f
    je .Ldx_literal
    cmp ax,0xc3f3
    je .Ldx_literal
    cmp ax,0xf066
    je .Ldx_literal
    cmp dword ptr [rbp],0xfa1e0ff3
    je .Ldx_literal
    cmp al,0x9c
    je .Ldx_literal
    cmp al,0x9d
    je .Ldx_literal
    cmp al,0xf5
    je .Ldx_literal
    and al,0xfe
    cmp al,0xf8
    je .Ldx_literal
    cmp al,0xfc
    je .Ldx_literal
    movzx eax,word ptr [rbp]
    # Keep the scheduling prefixes used by the pinned hand-written
    # routines. Do not drop real address-size overrides on memory.
    cmp al,0x67
    jne .Ldx_ds_test
    cmp ah,0x8d
    je .Ldx_prefix
    mov cl,ah
    and cl,0xf0
    cmp cl,0x40
    jne .Ldx_extra_addr
    cmp byte ptr [rbp+2],0x8d
    je .Ldx_prefix
.Ldx_extra_addr:
    inc byte ptr [rbp+DX_EXTRA]
    cmp byte ptr [rbp+DX_EXTRA],3
    ja .Ldx_bad
    dx_put addrprefix
    inc r12
    cmp byte ptr [r12],0x67
    je .Ldx_extra_addr
    jmp .Ldx_prefix
.Ldx_ds_test:
    cmp al,0x3e
    jne .Ldx_data_test
    dx_put dsprefix
    jmp .Ldx_ignore_one
.Ldx_data_test:
    cmp al,0x66
    jne .Ldx_prefix
    cmp ah,0x66
    jne 1f
    mov ecx,[rbp+3]
    and ecx,0xffffff
    cmp ecx,0xf6380f
    je 2f
    jmp .Ldx_prefix
1:  and ah,0xf8
    cmp ah,0x48
    jne .Ldx_prefix
    cmp byte ptr [rbp+2],0x8b
    je 2f
    cmp byte ptr [rbp+2],3
    jne .Ldx_prefix
2:  dx_put dataprefix
.Ldx_ignore_one:
    mov byte ptr [rbp+DX_EXTRA],1
    inc r12
.Ldx_prefix:
    movzx r13d,byte ptr [r12]
    inc r12
    cmp r13d,0x67
    je .Ldx_addr32
    cmp r13d,0x64
    je .Ldx_segment
    cmp r13d,0x65
    je .Ldx_segment
    cmp r13d,0x66
    je .Ldx_66
    cmp r13d,0x2e
    je .Ldx_cs
    cmp r13d,0xf2
    je .Ldx_rep
    cmp r13d,0xf3
    je .Ldx_rep
    mov eax,r13d
    and eax,0xf0
    cmp eax,0x40
    jne .Ldx_dispatch
    mov r15d,r13d
    test r15b,8
    jz 1f
    mov r14d,8
1:  movzx r13d,byte ptr [r12]
    inc r12
    jmp .Ldx_dispatch
.Ldx_addr32:
    cmp word ptr [rbp],0x6765
    je 1f
    cmp byte ptr [rbp],0x67
    jne .Ldx_bad
1:
    cmp dword ptr [rbp+DX_ADDR32],0
    jne .Ldx_bad
    mov dword ptr [rbp+DX_ADDR32],1
    jmp .Ldx_prefix
.Ldx_segment:
    cmp dword ptr [rbp+DX_SEG],0
    jne .Ldx_bad
    mov [rbp+DX_SEG],r13d
    jmp .Ldx_prefix
.Ldx_66:
    cmp dword ptr [rbp+DX_PFX],1
    ja .Ldx_bad
    jb 1f
    mov dword ptr [rbp+DX_PAD],1
1:  mov dword ptr [rbp+DX_PFX],1
    mov r14d,2
    jmp .Ldx_prefix
.Ldx_cs:
    cmp dword ptr [rbp+DX_PFX],1
    jne .Ldx_bad
    mov dword ptr [rbp+DX_PAD],1
    jmp .Ldx_prefix
.Ldx_rep:
    cmp dword ptr [rbp+DX_PFX],0
    jne .Ldx_bad
    and r13d,3
    mov [rbp+DX_PFX],r13d
    jmp .Ldx_prefix
.Ldx_dispatch:
    cmp r13b,0x62
    je .Ldx_evex
    cmp r13b,0x8f
    jne .Ldx_not_pop
    # In 8F /0 the low five bits of ModR/M are less than 8. Preserve
    # the XOP decoder for the other maps. Only accept qword memory.
    test byte ptr [r12],0x18
    jnz .Ldx_vex
    test byte ptr [r12],0x20
    jnz .Ldx_bad
    cmp byte ptr [r12],0xc0
    jae .Ldx_bad
    cmp dword ptr [rbp+DX_PFX],0
    jne .Ldx_bad
    cmp dword ptr [rbp+DX_SEG],0
    jne .Ldx_bad
    cmp dword ptr [rbp+DX_ADDR32],0
    jne .Ldx_bad
    mov r14d,8
    call .Ldx_modrm
    dx_name pop
    jmp .Ldx_single
.Ldx_not_pop:
    cmp r13b,0xc4
    je .Ldx_vex
    cmp r13b,0xc5
    je .Ldx_vex
    cmp dword ptr [rbp+DX_ADDR32],0
    je 1f
    cmp dword ptr [rbp+DX_SEG],0x65
    je 2f
    cmp r13d,0x8d                   # 32-bit LEA base, no EIP-relative form
    jne .Ldx_bad
    cmp r14d,4
    jne .Ldx_bad
2:  mov al,[r12]
    and al,0xc7
    cmp al,5
    je .Ldx_bad
1:  cmp r13d,0xa4
    je .Ldx_literal
    cmp r13d,0xa5
    je .Ldx_literal
    cmp r13d,0xa6
    je .Ldx_literal
    cmp r13d,0xa7
    je .Ldx_literal
    lea eax,[r13-0xaa]
    cmp eax,5
    jbe .Ldx_literal
    cmp r13d,0xc9
    je .Ldx_literal
    cmp dword ptr [rbp+DX_SEG],0
    je 1f
    cmp dword ptr [rbp+DX_ADDR32],0
    je 2f
    lea eax,[r13-0x88]               # GS-relative MOV via a 32-bit base
    cmp eax,3
    ja .Ldx_bad
    cmp byte ptr [r12],0xc0
    jae .Ldx_bad
    jmp 1f
2:  # FS/GS loads and ALU r64, m64. GCC uses SUB for the stack guard.
    cmp dword ptr [rbp+DX_PFX],0
    jne .Ldx_bad
    .ifdef ELAN_TEXT
    cmp r13d,0x89                   # store through segment register
    je 3f
    cmp r13d,0x80                   # cmp byte ptr fs:[...], imm8
    jne 4f
    movzx eax,byte ptr [r12]
    cmp al,0xc0
    jae .Ldx_bad
    and eax,0x38
    cmp eax,0x38
    jne .Ldx_bad
    jmp 1f
4:
    .endif
    cmp r13d,0x8b
    je 3f
    mov eax,r13d
    and eax,~0x38                   # 03, 0b, 13, 1b, 23, 2b, 33 or 3b
    cmp eax,0x03
    jne .Ldx_bad
3:  cmp r14d,8
    jne .Ldx_bad
    cmp byte ptr [r12],0xc0
    jae .Ldx_bad
1:  cmp r13d,0x0f
    je .Ldx_escape
    # ELF general-dynamic TLS uses a padded near call.
    cmp dword ptr [rbp],0xe8486666
    je .Ldx_call
    cmp word ptr [rbp],0x90f3
    jne 2f
    dx_name pause
    jmp .Ldx_one
2:  cmp dword ptr [rbp+DX_PAD],0
    jne .Ldx_bad
    cmp dword ptr [rbp+DX_PFX],1
    ja .Ldx_bad
    cmp r13d,0x40
    jb .Ldx_alu
    cmp r13d,0x50
    jb .Ldx_bad
    cmp r13d,0x60
    jb .Ldx_stack
    cmp r13d,0x63
    je .Ldx_movsxd
    cmp r13d,0x68
    jb .Ldx_bad
    cmp r13d,0x6b
    jbe .Ldx_pushmul
    cmp r13d,0x70
    jb .Ldx_bad
    cmp r13d,0x80
    jb .Ldx_short
    cmp r13d,0x84
    jb .Ldx_alu_imm
    cmp r13d,0x86
    jb .Ldx_test
    cmp r13d,0x88
    jb .Ldx_xchg
    cmp r13d,0x8c
    jb .Ldx_mov
    cmp r13d,0x8d
    je .Ldx_lea
    cmp r13d,0x90
    je .Ldx_nop
    cmp r13d,0x9b
    je .Ldx_literal
    cmp r13d,0x9e
    je .Ldx_literal
    cmp r13d,0x98
    je .Ldx_extend
    cmp r13d,0x99
    je .Ldx_sign
    cmp r13d,0xa8
    je .Ldx_test_acc
    cmp r13d,0xa9
    je .Ldx_test_acc
    cmp r13d,0xb0
    jb .Ldx_bad
    cmp r13d,0xc0
    jb .Ldx_load_imm
    cmp r13d,0xc1
    jbe .Ldx_shift
    cmp r13d,0xc3
    je .Ldx_ret
    cmp r13d,0xc6
    je .Ldx_store
    cmp r13d,0xc7
    je .Ldx_store
    cmp r13d,0xcc
    je .Ldx_int3
    cmp r13d,0xcd
    je .Ldx_int
    cmp r13d,0xd0
    jb .Ldx_bad
    cmp r13d,0xd3
    jbe .Ldx_shift
    lea eax,[r13-0xd8]
    cmp eax,7
    jbe .Ldx_fpu
    cmp r13d,0xe3
    je .Ldx_loop
    cmp r13d,0xe2
    je .Ldx_loop
    cmp r13d,0xe8
    je .Ldx_call
    cmp r13d,0xe9
    je .Ldx_jmp
    cmp r13d,0xeb
    je .Ldx_jmp
    cmp r13d,0xf0
    je .Ldx_lock
    cmp r13d,0xf6
    je .Ldx_unary
    cmp r13d,0xf7
    je .Ldx_unary
    cmp r13d,0xfe
    jae .Ldx_ff
    jmp .Ldx_bad

# Integer encodings. Width bit zero selects a byte operand. The direction
# bit controls whether the ModR/M register is source or destination.
.macro dx_width
    test r13b,1
    jnz 1f
    mov r14d,1
1:
.endm
.macro dx_immsize
    mov eax,4
    cmp r14d,eax
    cmovb eax,r14d
    mov [rbp+DX_IMM],eax
.endm
.Ldx_alu:
    mov eax,r13d
    shr eax,3
    dx_select arith
    mov eax,r13d
    and eax,7
    cmp eax,5
    ja .Ldx_bad
    cmp eax,4
    jae .Ldx_acc
.Ldx_direction:
    test r13b,2
    jz .Ldx_width
    mov dword ptr [rbp+DX_DIR],1
.Ldx_width:
    dx_width
    jmp .Ldx_binary
.Ldx_test_acc:
    dx_name test
.Ldx_acc:
    dx_width
    dx_immsize
    xor eax,eax
    jmp .Ldx_reg_imm
.Ldx_test:
    dx_name test
    jmp .Ldx_width
.Ldx_xchg:
    dx_name xchg
    cmp byte ptr [r12],0xc0
    jb .Ldx_width
    mov dword ptr [rbp+DX_DIR],1
    jmp .Ldx_width
.Ldx_mov:
    dx_name mov
    jmp .Ldx_direction
.Ldx_movsxd:
    cmp r14d,8
    jne .Ldx_bad
    dx_name movsxd
    mov dword ptr [rbp+DX_REGW],8
    mov r14d,4
    jmp .Ldx_reg_first
.Ldx_lea:
    dx_name lea
    cmp byte ptr [r12],0xc0
    jae .Ldx_bad
    mov dword ptr [rbp+DX_MEMW],-1
    jmp .Ldx_reg_first
.Ldx_stack:
    dx_name push
    test r13b,8
    jz 1f
    dx_name pop
1:  cmp r14d,2
    je .Ldx_opreg
    mov r14d,8
    jmp .Ldx_opreg
.Ldx_load_imm:
    dx_name mov
    cmp r13d,0xb8
    jae 1f
    mov r14d,1
1:  cmp r14d,8
    jne 2f
    dx_name movabs
2:  mov [rbp+DX_IMM],r14d
.Ldx_opreg:
    mov eax,r13d
    and eax,7
    test r15b,1
    jz .Ldx_reg_imm
    add eax,8
.Ldx_reg_imm:
    mov [rbp+DX_REG],eax
    call .Ldx_mnemonic
    call .Ldx_reg_field
    jmp .Ldx_imm_tail
.Ldx_store:
    dx_name mov
    dx_width
    dx_immsize
    call .Ldx_modrm
    cmp dword ptr [rbp+DX_EXT],0
    jne .Ldx_bad
    jmp .Ldx_single
.Ldx_alu_imm:
    cmp r13d,0x82
    je .Ldx_bad
    dx_width
    dx_immsize
    cmp r13d,0x83
    jne 1f
    mov dword ptr [rbp+DX_IMM],1
1:  call .Ldx_modrm
    mov eax,[rbp+DX_EXT]
    dx_select arith
    jmp .Ldx_single
.Ldx_pushmul:
    dx_immsize
    test r13b,2
    jz 1f
    mov dword ptr [rbp+DX_IMM],1
1:  test r13b,1
    jz 2f
    dx_name imul
    jmp .Ldx_reg_first
2:  dx_name push
    jmp .Ldx_immediate
.Ldx_shift:
    dx_width
    call .Ldx_modrm
    mov eax,[rbp+DX_EXT]
    cmp eax,6
    je .Ldx_bad
    dx_select shift
    cmp r13d,0xd0
    jae 1f
    mov dword ptr [rbp+DX_IMM],-1
    jmp .Ldx_single
1:  test r13b,2
    jz .Ldx_single
    mov dword ptr [rbp+DX_IMM],-2
    jmp .Ldx_single
.Ldx_unary:
    dx_width
    call .Ldx_modrm
    mov eax,[rbp+DX_EXT]
    cmp eax,1
    je .Ldx_bad
    dx_select unary
    cmp dword ptr [rbp+DX_EXT],0
    jne .Ldx_single
    dx_immsize
    jmp .Ldx_single
.Ldx_ff:
    dx_width
    call .Ldx_modrm
    mov eax,[rbp+DX_EXT]
    cmp eax,1
    jbe 1f
    test eax,1
    jnz .Ldx_bad
    cmp r13d,0xff
    jne .Ldx_bad
    mov r14d,8
1:  dx_select ff
    jmp .Ldx_single
.Ldx_loop:
    dx_name jrcxz
    cmp r13d,0xe3
    je 1f
    dx_name loop
1:  mov dword ptr [rbp+DX_IMM],1
    jmp .Ldx_immediate
.Ldx_ret:
    dx_name ret
    jmp .Ldx_one
.Ldx_int:
    dx_name int
    mov dword ptr [rbp+DX_IMM],-1
    jmp .Ldx_immediate
.Ldx_fpu:
    cmp byte ptr [r12],0xc0
    jae .Ldx_literal
    cmp dword ptr [rbp+DX_PFX],0
    jne .Ldx_bad
    test r15d,r15d
    jz 1f
    lea eax,[r15-0x41]                # allow only REX.X and REX.B
    cmp eax,2
    ja .Ldx_bad
1:  call .Ldx_modrm
    mov eax,[rbp+DX_EXT]
    shl eax,8
    or eax,r13d
    lea rbx,[rip+.Ldx_fpu_mem]
    lea rsi,[rip+.Ldx_fpu_end]
2:  cmp [rbx],ax
    je 3f
    add rbx,12
    cmp rbx,rsi
    jb 2b
    jmp .Ldx_bad
3:  movzx edx,byte ptr [rbx+2]
    test edx,edx
    jnz 4f
    dec edx                         # environment operand has no size prefix
4:  mov [rbp+DX_MEMW],edx
    add rbx,3
    jmp .Ldx_single

.Ldx_literal:
    lea rbx,[rip+.Lx64_literals]
1:  movzx ecx,byte ptr [rbx]
    test ecx,ecx
    jz .Ldx_bad
    mov rsi,rbp
    lea rdi,[rbx+2]
    repe cmpsb
    je 2f
    movzx eax,byte ptr [rbx+1]
    lea rbx,[rbx+rax+7]
    jmp 1b
2:  movzx r12d,byte ptr [rbx]
    add r12,rbp
    mov rdi,[rbp+DX_OUT]
    inc rdi
    add rbx,6
    jmp .Ldx_one
.Ldx_int3:
    dx_name int3
    jmp .Ldx_one
.Ldx_lock:
    # LLVM prints the LOCK prefix as its own line. The next section
    # iteration will decode the associated instruction.
    dx_name lock
    jmp .Ldx_one
.Ldx_extend:
    dx_name cdqe
    cmp r14d,8
    je .Ldx_one
    dx_name cwde
    cmp r14d,4
    je .Ldx_one
    dx_name cbw
    jmp .Ldx_one
.Ldx_sign:
    dx_name cqo
    cmp r14d,8
    je .Ldx_one
    dx_name cdq
    cmp r14d,4
    je .Ldx_one
    dx_name cwd
    jmp .Ldx_one
.Ldx_nop:
    test r15b,1
    jnz .Ldx_bad
    dx_name nop
.Ldx_one:
    mov rsi,rbx
    call .Ldx_string
    jmp .Ldx_done

.Ldx_short:
    mov dword ptr [rbp+DX_IMM],1
    jmp .Ldx_jcc
.Ldx_near:
    mov dword ptr [rbp+DX_IMM],4
.Ldx_jcc:
    mov eax,r13d
    and eax,15
    dx_select jcc
    jmp .Ldx_immediate
.Ldx_call:
    dx_name call
    jmp .Ldx_rel32
.Ldx_jmp:
    dx_name jmp
    cmp r13d,0xeb
    jne .Ldx_rel32
    mov dword ptr [rbp+DX_IMM],1
    jmp .Ldx_immediate
.Ldx_rel32:
    mov dword ptr [rbp+DX_IMM],4
.Ldx_immediate:
    mov r14d,8                         # signed push or branch displacement
    call .Ldx_mnemonic
    jmp .Ldx_read_imm

.include "lean4/amd64-decode-ext.inc"

.Ldx_escape:
    movzx r13d,byte ptr [r12]
    inc r12
    cmp r13d,1
    je .Ldx_literal
    cmp r13d,0x77
    je .Ldx_literal
    lea eax,[r13-0x30]
    cmp eax,2
    jbe .Ldx_literal
    cmp r13d,0x1f
    je .Ldx_nop_modrm
    cmp r13d,0xbd
    jne 1f
    cmp dword ptr [rbp+DX_PFX],3
    jne 1f
    dx_name lzcnt
    jmp .Ldx_reg_first
1:
    cmp dword ptr [rbp+DX_PAD],0
    jne .Ldx_bad
    cmp dword ptr [rbp+DX_PFX],1
    ja .Ldx_simd
    .ifdef SCALAR_ELF
    cmp r13d,0x05
    jne 1f
    dx_name syscall
    jmp .Ldx_one
1:
    .endif
    cmp r13d,0x0b
    je .Ldx_ud2
    cmp r13d,0x18
    je .Ldx_prefetch
    cmp r13d,0x40
    jb .Ldx_simd
    cmp r13d,0x50
    jb .Ldx_cmov
    cmp r13d,0x80
    jb .Ldx_simd
    cmp r13d,0x90
    jb .Ldx_near
    cmp r13d,0xa0
    jb .Ldx_set
    cmp r13d,0xae
    je .Ldx_env
    cmp r13d,0xbb
    jne 1f
    dx_name btc
    jmp .Ldx_binary
1:  cmp r13d,0xc0
    jne 1f
    mov r14d,1
    jmp .Ldx_xadd
1:  cmp r13d,0xa2
    je .Ldx_cpuid
    cmp r13d,0xa3
    je .Ldx_bt
    cmp r13d,0xa5
    je .Ldx_double_shift
    cmp r13d,0xad
    je .Ldx_double_shift
    cmp r13d,0xbc
    je .Ldx_bsf
    cmp r13d,0xb0
    je .Ldx_cmpxchg
    cmp r13d,0xc7
    je .Ldx_cmpxchg16b
    lea eax,[r13-0xc8]
    cmp eax,7
    jbe .Ldx_bswap
    cmp r13d,0xa4
    je .Ldx_double_shift
    cmp r13d,0xac
    je .Ldx_double_shift
    cmp r13d,0xbd
    je .Ldx_bsr
    cmp r13d,0xb3
    je .Ldx_btr
    cmp r13d,0xb1
    je .Ldx_cmpxchg
    cmp r13d,0xc1
    je .Ldx_xadd
    cmp r13d,0xab
    je .Ldx_bts
    cmp r13d,0xaf
    je .Ldx_imul
    cmp r13d,0xba
    je .Ldx_bt_imm
    mov eax,r13d
    and eax,0xf6
    cmp eax,0xb6
    je .Ldx_extmov
    jmp .Ldx_simd
.Ldx_cpuid:
    dx_name cpuid
    jmp .Ldx_one
.Ldx_bsf:
    dx_name bsf
    jmp .Ldx_reg_first
.Ldx_bswap:
    cmp r14d,2
    je .Ldx_bad
    dx_name bswap
    jmp .Ldx_opreg
.Ldx_env:
    cmp dword ptr [rbp+DX_PFX],0
    jne .Ldx_bad
    cmp byte ptr [r12],0xc0
    jae .Ldx_literal
    call .Ldx_modrm
    mov r14d,4
    dx_name ldmxcsr
    cmp dword ptr [rbp+DX_EXT],2
    je .Ldx_single
    dx_name stmxcsr
    cmp dword ptr [rbp+DX_EXT],3
    je .Ldx_single
    cmp dword ptr [rbp+DX_EXT],7
    jne .Ldx_bad
    mov r14d,1
    dx_name clflush
    jmp .Ldx_single
.Ldx_cmpxchg16b:
    cmp byte ptr [r12],0xf0
    jb 1f
    cmp r14d,8
    jne .Ldx_bad
    call .Ldx_modrm
    dx_name rdrand
    cmp dword ptr [rbp+DX_EXT],6
    je .Ldx_single
    dx_name rdseed
    jmp .Ldx_single
1:  cmp r14d,8
    jne .Ldx_bad
    cmp byte ptr [r12],0xc0
    jae .Ldx_bad
    call .Ldx_modrm
    cmp dword ptr [rbp+DX_EXT],1
    jne .Ldx_bad
    dx_name cmpxchg16b
    mov dword ptr [rbp+DX_MEMW],16
    jmp .Ldx_single
.Ldx_ud2:
    dx_name ud2
    jmp .Ldx_one
.Ldx_prefetch:
    cmp byte ptr [r12],0xc0
    jae .Ldx_bad
    call .Ldx_modrm
    mov eax,[rbp+DX_EXT]
    cmp eax,3
    ja .Ldx_bad
    mov r14d,1
    dx_select hint
    jmp .Ldx_single
.Ldx_double_shift:
    mov dword ptr [rbp+DX_IMM],-1
    test r13b,1
    jz 1f
    mov dword ptr [rbp+DX_IMM],-2
1:  dx_name shld
    test r13b,8
    jz .Ldx_binary
    dx_name shrd
    jmp .Ldx_binary
.Ldx_bsr:
    dx_name bsr
    jmp .Ldx_reg_first
.Ldx_btr:
    dx_name btr
    jmp .Ldx_binary
.Ldx_cmpxchg:
    dx_name cmpxchg
    jmp .Ldx_width
.Ldx_xadd:
    dx_name xadd
    jmp .Ldx_binary
.Ldx_nop_modrm:
    call .Ldx_modrm
    cmp dword ptr [rbp+DX_EXT],0
    jne .Ldx_bad
    jmp .Ldx_nop
.Ldx_cmov:
    mov eax,r13d
    and eax,15
    dx_select cmov
    jmp .Ldx_reg_first
.Ldx_set:
    mov eax,r13d
    and eax,15
    dx_select set
    mov r14d,1
    call .Ldx_modrm
    jmp .Ldx_single
.Ldx_bt:
    dx_name bt
    jmp .Ldx_binary
.Ldx_bts:
    dx_name bts
    jmp .Ldx_binary
.Ldx_bt_imm:
    call .Ldx_modrm
    mov eax,[rbp+DX_EXT]
    sub eax,4
    jb .Ldx_bad
    dx_select bits
    mov dword ptr [rbp+DX_IMM],-1
    jmp .Ldx_single
.Ldx_imul:
    dx_name imul
    jmp .Ldx_reg_first
.Ldx_extmov:
    dx_name movzx
    test r13b,8
    jz 1f
    dx_name movsx
1:  mov [rbp+DX_REGW],r14d
    and r13d,1
    lea r14d,[r13+1]
    jmp .Ldx_reg_first

# Mandatory prefix, opcode, Intel operand order, memory width, register
# width, r/m register width and optional imm8. Zero width means a GPR
# whose width is set by REX.W, not by the mandatory SIMD prefix.
.ifdef LEANASM_COFF
.section .rdata,"dr"
.else
.section .rodata
.endif
.macro dx_sse p,o,n,d=1,m=16,r=16,b=16,i=0
    .byte \o,\p,\d,\m,\r,\b,\i,0
    .long .Ldx_m_\n-.Ldx_simd_table
.endm
.balign 4
.Ldx_simd_table:
    dx_sse 0,0x10,movups
    dx_sse 0,0x11,movups,0
    dx_sse 0,0x13,movlps,0,8
    dx_sse 0,0x16,movlhps
    dx_sse 0,0x28,movaps
    dx_sse 0,0x29,movaps,0
    dx_sse 0,0x2e,ucomiss,1,4
    dx_sse 0,0x54,andps
    dx_sse 0,0x55,andnps
    dx_sse 0,0x56,orps
    dx_sse 0,0x57,xorps
    dx_sse 0,0xc2,cmpunordps
    dx_sse 0,0xc6,shufps,1,16,16,16,-1
    dx_sse 1,0x10,movupd
    dx_sse 1,0x11,movupd,0
    dx_sse 1,0x13,movlpd,0,8
    dx_sse 1,0x14,unpcklpd
    dx_sse 1,0x15,unpckhpd
    dx_sse 1,0x28,movapd
    dx_sse 1,0x29,movapd,0
    dx_sse 1,0x2e,ucomisd,1,8
    dx_sse 1,0x54,andpd
    dx_sse 1,0x55,andnpd
    dx_sse 1,0x56,orpd
    dx_sse 1,0x57,xorpd
    dx_sse 1,0x5c,subpd
    dx_sse 1,0x5e,divpd
    dx_sse 1,0x60,punpcklbw
    dx_sse 1,0x61,punpcklwd
    dx_sse 1,0x62,punpckldq
    dx_sse 1,0x67,packuswb
    dx_sse 1,0x6a,punpckhdq
    dx_sse 1,0x6c,punpcklqdq
    dx_sse 1,0x6e,movd,1,0,16,0
    dx_sse 1,0x6f,movdqa
    dx_sse 1,0x70,pshufd,1,16,16,16,-1
    dx_sse 1,0x7e,movd,0,0,16,0
    dx_sse 1,0x7f,movdqa,0
    dx_sse 1,0xc4,pinsrw,1,2,16,4,-1
    dx_sse 1,0xc6,shufpd,1,16,16,16,-1
    dx_sse 1,0xd4,paddq
    dx_sse 1,0xd6,movq,0,8
    dx_sse 1,0xdb,pand
    dx_sse 1,0xeb,por
    dx_sse 1,0xef,pxor
    dx_sse 1,0xf4,pmuludq
    dx_sse 2,0x10,movsd,1,8
    dx_sse 2,0x11,movsd,0,8
    dx_sse 2,0x2a,cvtsi2sd,1,0,16,0
    dx_sse 2,0x2c,cvttsd2si,1,8,0,16
    dx_sse 2,0x51,sqrtsd,1,8
    dx_sse 2,0x58,addsd,1,8
    dx_sse 2,0x59,mulsd,1,8
    dx_sse 2,0x5a,cvtsd2ss,1,8
    dx_sse 2,0x5c,subsd,1,8
    dx_sse 2,0x5d,minsd,1,8
    dx_sse 2,0x5e,divsd,1,8
    dx_sse 2,0x5f,maxsd,1,8
    dx_sse 2,0x70,pshuflw,1,16,16,16,-1
    dx_sse 2,0xc2,cmpeqsd,1,8
    dx_sse 3,0x10,movss,1,4
    dx_sse 3,0x11,movss,0,4
    dx_sse 3,0x2a,cvtsi2ss,1,0,16,0
    dx_sse 3,0x2c,cvttss2si,1,4,0,16
    dx_sse 3,0x51,sqrtss,1,4
    dx_sse 3,0x58,addss,1,4
    dx_sse 3,0x59,mulss,1,4
    dx_sse 3,0x5a,cvtss2sd,1,4
    dx_sse 3,0x5c,subss,1,4
    dx_sse 3,0x5d,minss,1,4
    dx_sse 3,0x5e,divss,1,4
    dx_sse 3,0x5f,maxss,1,4
    dx_sse 3,0x6f,movdqu
    dx_sse 3,0x70,pshufhw,1,16,16,16,-1
    dx_sse 3,0x7e,movq,1,8
    dx_sse 3,0x7f,movdqu,0
    dx_sse 3,0xbc,tzcnt,1,0,0,0
    dx_sse 3,0xc2,cmpeqss,1,4
    dx_sse 0,0x14,unpcklps
    dx_sse 0,0x50,movmskps,1,16,4
    dx_sse 1,0x17,movhpd,0,8
    dx_sse 1,0x50,movmskpd,1,16,4
    dx_sse 1,0x58,addpd
    dx_sse 1,0x59,mulpd
    dx_sse 1,0x63,packsswb
    dx_sse 1,0x66,pcmpgtd
    dx_sse 1,0x6b,packssdw
    dx_sse 1,0x74,pcmpeqb
    dx_sse 1,0x76,pcmpeqd
    dx_sse 1,0xc2,cmpneqpd
    dx_sse 1,0xc5,pextrw,1,16,4,16,-1
    dx_sse 1,0xd3,psrlq
    dx_sse 1,0xd7,pmovmskb,1,16,4
    dx_sse 1,0xdf,pandn
    dx_sse 1,0xfa,psubd
    dx_sse 1,0xfb,psubq
    dx_sse 1,0xfe,paddd
    dx_sse 3,0xe6,cvtdq2pd,1,8
.Ldx_simd_end:
.text
.Ldx_vec_shift:
    cmp byte ptr [r12],0xc0
    jb .Ldx_bad
    call .Ldx_modrm
    mov dword ptr [rbp+DX_RMW],16
    mov dword ptr [rbp+DX_IMM],-1
    mov eax,[rbp+DX_EXT]
    cmp r13b,0x73
    je 2f
    cmp eax,2
    je 1f
    cmp eax,4
    je 1f
    cmp eax,6
    jne .Ldx_bad
1:  cmp r13b,0x71
    jne 3f
    dx_select shift71
    jmp .Ldx_single
3:  dx_select shift72
    jmp .Ldx_single
2:  mov ecx,0xcc                   # /2, /3, /6, /7
    bt ecx,eax
    jnc .Ldx_bad
    dx_select shift73
    jmp .Ldx_single
.Ldx_simd:
    cmp r13b,0x12
    jne 2f
    cmp dword ptr [rbp+DX_PFX],0
    jne 2f
    cmp byte ptr [r12],0xc0
    jae 2f
    dx_name movlps
    mov dword ptr [rbp+DX_REGW],16
    mov dword ptr [rbp+DX_MEMW],8
    jmp .Ldx_reg_first
2:  cmp r13b,0x16
    jne 1f
    cmp byte ptr [r12],0xc0
    jb .Ldx_extended_legacy
1:  mov edx,[rbp+DX_PFX]
    cmp edx,1
    jne .Ldx_lookup
    lea eax,[r13-0x71]
    cmp eax,2
    jbe .Ldx_vec_shift
.Ldx_lookup:
    shl edx,8
    or edx,r13d
    lea rbx,[rip+.Ldx_simd_table]
    mov rax,rbx
    lea rcx,[rip+.Ldx_simd_end]
1:  cmp word ptr [rax],dx
    je 2f
    add rax,12
    cmp rax,rcx
    jb 1b
    jmp .Ldx_extended_legacy
2:  mov r14d,4
    test r15b,8
    jz 3f
    mov r14d,8
3:  movzx ecx,byte ptr [rax+2]
    mov [rbp+DX_DIR],ecx
    movzx ecx,byte ptr [rax+3]
    mov [rbp+DX_MEMW],ecx
    movzx ecx,byte ptr [rax+4]
    mov [rbp+DX_REGW],ecx
    movzx ecx,byte ptr [rax+5]
    mov [rbp+DX_RMW],ecx
    movsx ecx,byte ptr [rax+6]
    mov [rbp+DX_IMM],ecx
    movsxd rax,dword ptr [rax+8]
    add rbx,rax
    cmp r13b,0x50
    je .Ldx_require_xmm
    cmp r13b,0xc5
    je .Ldx_require_xmm
    cmp r13b,0xd7
    je .Ldx_require_xmm
    cmp r13b,0x16
    jne 4f
.Ldx_require_xmm:
    cmp byte ptr [r12],0xc0
    jb .Ldx_bad
4:  cmp r13b,0x13
    je .Ldx_require_mem
    cmp r13b,0x17
    jne 5f
.Ldx_require_mem:
    cmp byte ptr [r12],0xc0
    jae .Ldx_bad
5:  cmp r13b,0xc2
    je .Ldx_simd_cmp
    cmp dword ptr [rbp+DX_PFX],1
    jne .Ldx_binary
    cmp r14d,8
    jne .Ldx_binary
    cmp r13b,0x6e
    je 6f
    cmp r13b,0x7e
    jne .Ldx_binary
6:  dx_name movq
    jmp .Ldx_binary
.Ldx_simd_cmp:
    call .Ldx_modrm
    movzx eax,byte ptr [r12]
    inc r12
    mov edx,[rbp+DX_PFX]
    cmp edx,1
    ja .Ldx_cmp_scalar
    test edx,edx
    jnz 1f
    dx_name cmpunordps
    cmp eax,3
    je .Ldx_pair
    dx_name cmpnltps
    cmp eax,5
    je .Ldx_pair
    jmp .Ldx_bad
1:  cmp eax,4
    je .Ldx_pair
    .ifdef ELAN_TEXT
    dx_name cmpltpd
    cmp eax,1
    je .Ldx_pair
    .endif
    dx_name cmplepd
    cmp eax,2
    je .Ldx_pair
    dx_name cmpunordpd
    cmp eax,3
    je .Ldx_pair
    dx_name cmpnltpd
    cmp eax,5
    je .Ldx_pair
    jmp .Ldx_bad
.Ldx_cmp_scalar:
    .ifdef ELAN_TEXT
    cmp eax,6
    jne 7f
    dx_name cmpnless
    cmp edx,3
    je .Ldx_pair
    dx_name cmpnlesd
    jmp .Ldx_pair
7:
    .endif
    cmp eax,5
    jne 1f
    dx_name cmpnltss
    cmp edx,3
    je .Ldx_pair
    dx_name cmpnltsd
    jmp .Ldx_pair
1:  cmp dword ptr [rbp+DX_PFX],2
    jne 4f
    cmp eax,1
    je 3f
    dx_name cmplesd
    cmp eax,2
    je .Ldx_pair
    cmp eax,4
    jne 5f
    dx_name cmpneqsd
    jmp .Ldx_pair
3:  dx_name cmpltsd
    jmp .Ldx_pair
5:  dx_name cmpeqsd
    jmp 2f
4:  cmp eax,1
    jne 6f
    dx_name cmpltss
    jmp .Ldx_pair
6:  cmp eax,4
    jne 2f
    dx_name cmpneqss
    jmp .Ldx_pair
2:  test eax,eax
    jz .Ldx_pair
    cmp eax,3
    jne .Ldx_bad
    dx_name cmpunordss
    cmp dword ptr [rbp+DX_PFX],3
    je .Ldx_pair
    dx_name cmpunordsd
    jmp .Ldx_pair

.Ldx_reg_first:
    mov dword ptr [rbp+DX_DIR],1
.Ldx_binary:
    call .Ldx_modrm
.Ldx_pair:
    call .Ldx_mnemonic
    cmp dword ptr [rbp+DX_DIR],0
    jne 1f
    call .Ldx_rm_field
    dx_put comma
    call .Ldx_reg_field
    jmp .Ldx_imm_tail
1:  call .Ldx_reg_field
    dx_put comma
    call .Ldx_rm_field
    jmp .Ldx_imm_tail
.Ldx_single:
    call .Ldx_mnemonic
    call .Ldx_rm_field
.Ldx_imm_tail:
    cmp dword ptr [rbp+DX_IMM],0
    je .Ldx_done
    dx_put comma
.Ldx_read_imm:
    mov ecx,[rbp+DX_IMM]
    cmp ecx,-2
    jne 1f
    dx_put cl
    jmp .Ldx_done
1:  cmp ecx,-1
    jne 2f
    movzx eax,byte ptr [r12]
    inc r12
    jmp .Ldx_imm_number
2:  movsx rax,byte ptr [r12]
    cmp ecx,1
    je 3f
    movzx eax,word ptr [r12]
    cmp ecx,2
    je 3f
    mov eax,dword ptr [r12]
    cmp r14d,8
    jne 4f
    movsxd rax,eax
4:  cmp ecx,4
    je 3f
    mov rax,[r12]
3:  add r12,rcx
.Ldx_imm_number:
    call .Ldx_signed
.Ldx_done:
    cmp byte ptr [rbp+DX_EXTRA],0
    je 1f
    cmp byte ptr [rbp],0x67
    jne 1f
    cmp dword ptr [rbp+DX_M],3
    jne .Ldx_bad
1:  sub r12,rbp
    cmp r12d,[rbp+DX_LEN]
    ja .Ldx_bad
    mov byte ptr [rdi],0
    mov eax,r12d
    jmp .Ldx_leave
.Ldx_bad:
    mov rsp,rbp                     # a nested register/field check may fail
    mov rdi,[rbp+DX_OUT]
    mov byte ptr [rdi],0
    xor eax,eax
.Ldx_leave:
    add rsp,DX_FRAME
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
.Ldx_return:
    ret

# Parse the address once so immediate fields and symbolic displacements
# retain their correct offsets. REX.R never extends a /digit selector.
.Ldx_modrm:
    movzx eax,byte ptr [r12]
    inc r12
    mov ecx,eax
    shr ecx,3
    and ecx,7
    mov [rbp+DX_EXT],ecx
    test r15b,4
    jz 1f
    add ecx,8
1:  mov [rbp+DX_REG],ecx
    mov edx,eax
    shr edx,6
    mov [rbp+DX_M],edx
    and eax,7
    mov ecx,eax
    test r15b,1
    jz 2f
    add ecx,8
2:  mov [rbp+DX_RM],ecx
    cmp edx,3
    je .Ldx_mdone
    mov dword ptr [rbp+DX_INDEX],16
    cmp eax,4
    je .Ldx_sib
    mov [rbp+DX_BASE],ecx
    cmp eax,5
    jne .Ldx_disp
    test edx,edx
    jnz .Ldx_disp
    mov dword ptr [rbp+DX_BASE],16
    jmp .Ldx_disp32
.Ldx_sib:
    movzx eax,byte ptr [r12]
    inc r12
    mov ecx,eax
    shr ecx,6
    mov [rbp+DX_SCALE],ecx
    mov ecx,eax
    shr ecx,3
    and ecx,7
    test r15b,2
    jz 1f
    add ecx,8
1:  cmp ecx,4
    je 2f
    mov [rbp+DX_INDEX],ecx
2:  and eax,7
    cmp eax,5
    jne 3f
    test edx,edx
    jnz 3f
    mov dword ptr [rbp+DX_BASE],17
    jmp .Ldx_disp32
3:  test r15b,1
    jz 4f
    add eax,8
4:  mov [rbp+DX_BASE],eax
.Ldx_disp:
    test edx,edx
    jz .Ldx_mdone
    cmp edx,1
    jne .Ldx_disp32
    movsx eax,byte ptr [r12]
    inc r12
    mov [rbp+DX_DISP],eax
.Ldx_mdone:
    ret
.Ldx_disp32:
    mov eax,[r12]
    add r12,4
    mov [rbp+DX_DISP],eax
    ret

.Ldx_mnemonic:
    mov rsi,rbx
    call .Ldx_string
    dx_char 9
    ret
.Ldx_reg_field:
    mov eax,[rbp+DX_REG]
    mov ecx,[rbp+DX_REGW]
    jmp .Ldx_register
.Ldx_rm_field:
    cmp dword ptr [rbp+DX_M],3
    jne .Ldx_memory
    mov eax,[rbp+DX_RM]
    mov ecx,[rbp+DX_RMW]
.Ldx_register:
    test ecx,ecx
    cmovz ecx,r14d
    cmp ecx,8
    ja .Ldx_non_gpr
    cmp eax,16
    jae .Ldx_bad
    cmp ecx,8
    lea rsi,[rip+.Ldx_tbl_qword]
    je .Ldx_register_name
.Ldx_non_gpr:
    lea rsi,[rip+.Ldx_tbl_mask]
    cmp ecx,XA_K
    je .Ldx_small_reg
    lea rsi,[rip+.Ldx_tbl_mmx]
    cmp ecx,XA_MM
    jne 1f
.Ldx_small_reg:
    cmp eax,8
    jae .Ldx_bad
    jmp .Ldx_register_name
1:  lea rsi,[rip+.Ldx_tbl_zmm]
    cmp ecx,XA_Z
    je .Ldx_register_name
    lea rsi,[rip+.Ldx_tbl_ymm]
    cmp ecx,XA_Y
    je .Ldx_register_name
    lea rsi,[rip+.Ldx_tbl_xmm]
    cmp ecx,16
    je .Ldx_register_name
    lea rsi,[rip+.Ldx_tbl_dword]
    cmp ecx,4
    je .Ldx_register_name
    lea rsi,[rip+.Ldx_tbl_word]
    cmp ecx,2
    je .Ldx_register_name
    lea rsi,[rip+.Ldx_tbl_byte]
    cmp eax,4
    jb .Ldx_register_name
    test r15d,r15d
    jnz .Ldx_register_name
    lea rsi,[rip+.Ldx_tbl_high-48]
    jmp .Ldx_register_name
.Ldx_address_reg:
    lea rsi,[rip+.Ldx_tbl_qword]
    cmp dword ptr [rbp+DX_ADDR32],0
    je .Ldx_register_name
    lea rsi,[rip+.Ldx_tbl_dword]
.Ldx_register_name:
    imul eax,eax,12
    add rsi,rax
.Ldx_string:
    lodsb
    test al,al
    jz 1f
    stosb
    jmp .Ldx_string
1:  ret

.Ldx_memory:
    mov ecx,[rbp+DX_MEMW]
    test ecx,ecx
    js .Ldx_bracket
    cmovz ecx,r14d
    lea rsi,[rip+.Ldx_zmmptr]
    cmp ecx,XA_Z
    je 1f
    lea rsi,[rip+.Ldx_ymmptr]
    cmp ecx,XA_Y
    je 1f
    lea rsi,[rip+.Ldx_xmmptr]
    cmp ecx,16
    je 1f
    lea rsi,[rip+.Ldx_tbyteptr]
    cmp ecx,10
    je 1f
    lea rsi,[rip+.Ldx_qwordptr]
    cmp ecx,8
    je 1f
    lea rsi,[rip+.Ldx_dwordptr]
    cmp ecx,4
    je 1f
    lea rsi,[rip+.Ldx_wordptr]
    cmp ecx,2
    je 1f
    lea rsi,[rip+.Ldx_byteptr]
1:  call .Ldx_string
.Ldx_bracket:
    mov eax,[rbp+DX_SEG]
    test eax,eax
    jz 1f
    add al,2                        # 0x64/0x65 -> f/g
    stosb
    dx_char 115
    dx_char 58
1:  dx_char 91
    mov eax,[rbp+DX_BASE]
    cmp eax,17
    je .Ldx_no_base
    call .Ldx_address_reg
    cmp dword ptr [rbp+DX_INDEX],16
    je .Ldx_offset
    dx_put plus
    jmp .Ldx_index
.Ldx_no_base:
    cmp dword ptr [rbp+DX_INDEX],16
    jne .Ldx_index
    movsxd rax,dword ptr [rbp+DX_DISP]
    call .Ldx_signed
    jmp .Ldx_close
.Ldx_index:
    mov ecx,[rbp+DX_SCALE]
    cmp dword ptr [rbp+DX_BASE],17
    je 2f                             # 1*index preserves a base-less SIB
    test ecx,ecx
    jz 1f
2:  mov eax,1
    shl eax,cl
    add al,48
    stosb
    dx_char 42
1:  mov eax,[rbp+DX_INDEX]
    call .Ldx_address_reg
.Ldx_offset:
    cmp dword ptr [rbp+DX_DISP],0
    je .Ldx_close
    jl .Ldx_negative
    dx_put plus
    mov eax,[rbp+DX_DISP]
    jmp 1f
.Ldx_negative:
    dx_put minus
    mov eax,[rbp+DX_DISP]
    neg eax
1:  call .Ldx_unsigned
.Ldx_close:
    dx_char 93
    ret

.Ldx_signed:
    test rax,rax
    jns .Ldx_unsigned
    dx_char 45
    neg rax
.Ldx_unsigned:
    mov ecx,10
    xor r8d,r8d
1:  xor edx,edx
    div rcx
    add dl,48
    push rdx
    inc r8d
    test rax,rax
    jnz 1b
2:  pop rax
    stosb
    dec r8d
    jnz 2b
    ret
