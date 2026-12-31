# SPDX-License-Identifier: Apache-2.0
# x86-64 encoder for the canonical Intel lines emitted by the object readers.
# Private SysV ABI: RDI = line, RSI = line length excluding LF, RDX = 16-byte
# output, RCX = 32-byte fixup. Returns 1..15 or 0. No assembler subprocess.
# Fixup fields: offset, width, identifier length, kind (1 branch, 2 RIP),
# identifier pointer into the line, signed addend. No symbol means length 0.
# The caller resolves local labels or emits the relocation for its platform.
# Form index initialization is single-threaded, as are the two CLI programs.
.intel_syntax noprefix
.bss
.balign 16
.Lenc_index: .skip 4096*8
.Lenc_ready: .skip 4
.ifdef LEANASM_COFF
.section .rdata,"dr"
.else
.section .rodata
.endif
.include "lean4/amd64-forms.inc"
.include "lean4/amd64-literals.inc"

# Register or operand-width tokens. Each name occupies a full little-endian
# word so a prefix match (e.g. r8 in r8d) can never select a register.
.macro enc_token name,width,id,flag=0
1:  .ascii "\name"
    .zero 8-(.-1b)
    .byte \width,\id,\flag,0
.endm
.macro enc_regs width,names:vararg
    .set _r,0
    .irp reg,\names
        .if (\width==1) && (_r>=4) && (_r<=7)
            enc_token \reg,\width,_r,1
        .else
            enc_token \reg,\width,_r
        .endif
        .set _r,_r+1
    .endr
.endm
.Lenc_names:
enc_regs 8,rax,rcx,rdx,rbx,rsp,rbp,rsi,rdi,r8,r9,r10,r11,r12,r13,r14,r15,rip
enc_regs 4,eax,ecx,edx,ebx,esp,ebp,esi,edi,r8d,r9d,r10d,r11d,r12d,r13d,r14d,r15d
enc_regs 1,al,cl,dl,bl,spl,bpl,sil,dil,r8b,r9b,r10b,r11b,r12b,r13b,r14b,r15b
enc_regs 2,ax,cx,dx,bx,sp,bp,si,di,r8w,r9w,r10w,r11w,r12w,r13w,r14w,r15w
enc_regs X,xmm0,xmm1,xmm2,xmm3,xmm4,xmm5,xmm6,xmm7,xmm8,xmm9,xmm10,xmm11,xmm12,xmm13,xmm14,xmm15,xmm16,xmm17,xmm18,xmm19,xmm20,xmm21,xmm22,xmm23,xmm24,xmm25,xmm26,xmm27,xmm28,xmm29,xmm30,xmm31
enc_regs XA_Y,ymm0,ymm1,ymm2,ymm3,ymm4,ymm5,ymm6,ymm7,ymm8,ymm9,ymm10,ymm11,ymm12,ymm13,ymm14,ymm15,ymm16,ymm17,ymm18,ymm19,ymm20,ymm21,ymm22,ymm23,ymm24,ymm25,ymm26,ymm27,ymm28,ymm29,ymm30,ymm31
enc_regs XA_Z,zmm0,zmm1,zmm2,zmm3,zmm4,zmm5,zmm6,zmm7,zmm8,zmm9,zmm10,zmm11,zmm12,zmm13,zmm14,zmm15,zmm16,zmm17,zmm18,zmm19,zmm20,zmm21,zmm22,zmm23,zmm24,zmm25,zmm26,zmm27,zmm28,zmm29,zmm30,zmm31
enc_regs XA_K,k0,k1,k2,k3,k4,k5,k6,k7
enc_regs XA_MM,mm0,mm1,mm2,mm3,mm4,mm5,mm6,mm7
enc_token ah,1,4,2
enc_token ch,1,5,2
enc_token dh,1,6,2
enc_token bh,1,7,2
enc_token byte,M+1,0
enc_token word,M+2,0
enc_token dword,M+4,0
enc_token qword,M+8,0
enc_token tbyte,M+10,0
enc_token xmmword,M+16,0
enc_token ymmword,M+XA_Y,0
enc_token zmmword,M+XA_Z,0
.Lenc_names_end:

# LLVM's +fast-15bytenop patterns. Non-padding data is not encoded here.
.Lenc_nops:
    .byte 0x90,0x66,0x90
    .byte 0x0f,0x1f,0
    .byte 0x0f,0x1f,0x40,0
    .byte 0x0f,0x1f,0x44,0,0
    .byte 0x66,0x0f,0x1f,0x44,0,0
    .byte 0x0f,0x1f,0x80,0,0,0,0
    .byte 0x0f,0x1f,0x84,0,0,0,0,0
    .byte 0x66,0x0f,0x1f,0x84,0,0,0,0,0

# Scratch offsets. Bytes 0..19 are the key (as in amd64-forms.inc).
.equ E_N,104
.equ E_REG,20
.equ E_BASE,24                      # 16 RIP, 17 absent
.equ E_INDEX,28                     # 16 absent
.equ E_SCALE,32
.equ E_DISP,36
.equ E_IMM,40
.equ E_BYTE,48                      # 1 force REX, 2 forbid REX
.equ E_LONG,49
.equ E_MEM,50
.equ E_NEG,51
.equ E_REX,52
.equ E_MOD,56
.equ E_SIB,60
.equ E_DISPN,64
.equ E_OPCODE,68
.equ E_IMMN,72
.equ E_HASMOD,76
.equ E_HASSIB,77
.equ E_HASIMM,78
.equ E_ISREL,79
.equ E_TOKEN,80
.equ E_SLOT,88
.equ E_SEG,92
.equ E_DATA16,93                   # 1 = TLS LEA, 2 = padded TLS CALL
.equ E_REX64,94                    # retain REX.W on indirect jumps
.equ E_SAVED,96
.equ E_ADDR32,108
.equ E_V,109
.equ E_EV,110
.equ E_MASK,111
.equ E_LL,112
.equ E_TUPLE,113
.equ E_SHORT,114
.equ E_EXTRA,115
.equ E_REPEAT,116
.equ E_ALT,117
.equ E_NOIMM8,118
.equ E_FRAME,120

.text
.globl lean_asm_encode_x64
lean_asm_encode_x64:
    xor eax,eax
    test rdi,rdi
    jz .Lenc_ret
    test rsi,rsi
    jz .Lenc_ret
    cmp rsi,131072
    ja .Lenc_ret
    test rdx,rdx
    jz .Lenc_ret
    test rcx,rcx
    jz .Lenc_ret
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp,E_FRAME
    mov rbp,rsp
    mov r12,rdi
    lea r13,[rdi+rsi]
    mov r14,rdx
    mov r15,rcx
    mov rdi,rcx
    mov ecx,4
    rep stosq
    mov rdi,rbp
    mov ecx,E_FRAME/8
    rep stosq
    mov dword ptr [rbp+E_BASE],17
    mov dword ptr [rbp+E_INDEX],16
    cmp dword ptr [rip+.Lenc_ready],0
    jne .Lenc_begin
    call .Lenc_init
.Lenc_begin:
    call .Lenc_space
    cmp r12,r13
    jae .Lenc_bad
    # Explicit string lines for implicit pointers must match in full.
    mov r9,r13
    sub r9,r12
    .ifdef ELAN_TEXT
    cmp byte ptr [r12],120          # XCHG accumulator short form
    je .Lenc_literal
    .endif
    cmp byte ptr [r12],102          # x87 stack and implicit forms
    je .Lenc_literal
    cmp r9,3
    jne 1f
    cmp byte ptr [r12],99          # cld, cmc, clc
    je .Lenc_literal
    cmp word ptr [r12],0x7473      # stc, std
    je .Lenc_literal
1:  cmp r9,4
    jb .Lenc_prefix
    cmp dword ptr [r12],0x736f7473  # stos
    je .Lenc_literal
    cmp dword ptr [r12],0x73646f6c  # lods
    je .Lenc_literal
    cmp dword ptr [r12],0x73616373  # scas
    je .Lenc_literal
    cmp dword ptr [r12],0x73706d63  # cmps
    je .Lenc_literal
    cmp dword ptr [r12],0x7661656c  # leave
    je .Lenc_literal
    cmp dword ptr [r12],0x65706572  # repe
    je .Lenc_literal
    cmp dword ptr [r12],0x6e706572  # repne
    je .Lenc_literal
    cmp dword ptr [r12],0x736d6d65  # emms
    je .Lenc_literal
    cmp dword ptr [r12],0x736d6472  # rdmsr
    je .Lenc_literal
    cmp dword ptr [r12],0x736d7277  # wrmsr
    je .Lenc_literal
    cmp dword ptr [r12],0x73746472  # rdtsc
    je .Lenc_literal
    cmp dword ptr [r12],0x66706f70  # popfq
    je .Lenc_literal
    cmp dword ptr [r12],0x74696177  # wait
    je .Lenc_literal
    cmp dword ptr [r12],0x66686173  # sahf
    je .Lenc_literal
    cmp r9,6
    jb .Lenc_prefix
    cmp dword ptr [r12],0x68737570  # pushfq only
    jne 1f
    cmp r9,6
    je .Lenc_literal
1:  cmp dword ptr [r12],0x62646e65  # endbr64
    je .Lenc_literal
    cmp dword ptr [r12],0x6e65666d  # mfence
    je .Lenc_literal
    cmp dword ptr [r12],0x6e656673  # sfence
    je .Lenc_literal
    cmp dword ptr [r12],0x61746164  # data16 lock
    je .Lenc_literal
    cmp dword ptr [r12],0x09706572   # rep + tab
    je .Lenc_literal
    cmp dword ptr [r12],0x74656778   # xget
    je .Lenc_literal
    cmp word ptr [r12],0x6e69      # in
    je .Lenc_literal
    cmp dword ptr [r12],0x0974756f  # out
    je .Lenc_literal
    cmp r9,12
    jne 2f
    cmp dword ptr [r12],0x09766f6d  # mov
    jne 2f
    cmp word ptr [r12+4],0x7263    # crN, rcx
    je .Lenc_literal
    cmp word ptr [r12+9],0x7263    # rax, crN
    je .Lenc_literal
2:  cmp dword ptr [r12],0x73766f6d   # movs
    jne .Lenc_prefix
    cmp byte ptr [r12+4],100       # movsd with implicit addresses or XMM
    je .Lenc_literal
    cmp byte ptr [r12+4],113      # movsq
    je .Lenc_literal
    cmp byte ptr [r12+4],98
    jne .Lenc_prefix
.Lenc_literal:
    lea rbx,[rip+.Lx64_literals]
1:  cmp byte ptr [rbx],0
    je .Lenc_prefix                 # same mnemonic may use memory instead
    movzx r8d,byte ptr [rbx+1]
    cmp r8,r9
    jne 2f
    mov rsi,r12
    lea rdi,[rbx+6]
    mov ecx,r8d
    repe cmpsb
    je 3f
2:  lea rbx,[rbx+r8+7]
    jmp 1b
3:  movzx eax,byte ptr [rbx]
    mov ecx,eax
    mov rdi,r14
    lea rsi,[rbx+2]
    rep movsb
    jmp .Lenc_leave
.Lenc_prefix:
    # Only accept the extra prefix combinations used in the exported code.
    # Spot exact tokens including their trailing space without reading
    # beyond the caller's line.
    lea rax,[r12+7]
    cmp rax,r13
    jae .Lenc_try_rex
    cmp dword ptr [r12],0x61746164  # data16
    jne .Lenc_try_rex
    cmp word ptr [r12+4],0x3631
    jne .Lenc_bad
    cmp byte ptr [r12+6],32
    jne .Lenc_bad
    add r12,7
    mov byte ptr [rbp+E_DATA16],1
    lea rax,[r12+7]
    cmp rax,r13
    jae .Lenc_opcode
    cmp dword ptr [r12],0x61746164
    jne .Lenc_opcode
    cmp word ptr [r12+4],0x3631
    jne .Lenc_bad
    cmp byte ptr [r12+6],32
    jne .Lenc_bad
    add r12,7
    mov byte ptr [rbp+E_DATA16],2
.Lenc_try_rex:
    lea rax,[r12+6]
    cmp rax,r13
    jae .Lenc_try_long
    cmp dword ptr [r12],0x36786572  # rex64
    jne .Lenc_try_long
    cmp word ptr [r12+4],0x2034
    jne .Lenc_bad
    add r12,6
    mov byte ptr [rbp+E_REX64],1
    jmp .Lenc_opcode
.Lenc_try_long:
    cmp byte ptr [rbp+E_DATA16],0
    jne .Lenc_bad
    cmp byte ptr [r12],123           # {disp32}
    jne .Lenc_opcode
    lea rax,[r12+8]
    cmp rax,r13
    jae .Lenc_bad
    movabs rax,0x207d38707369647b    # {disp8} with trailing space
    cmp [r12],rax
    jne 1f
    add r12,8
    mov byte ptr [rbp+E_SHORT],1
    call .Lenc_space
    jmp .Lenc_opcode
1:  movabs rax,0x7d3233707369647b
    cmp [r12],rax
    jne .Lenc_try_wide
    add r12,8
    mov byte ptr [rbp+E_LONG],1
    call .Lenc_space
    jmp .Lenc_opcode
.Lenc_try_wide:
    # Retain a full immediate on a 16-, 32- or 64-bit register ALU operation.
    lea rax,[r12+10]
    cmp rax,r13
    jae .Lenc_bad
    movabs rax,0x73386d6d696f6e7b    # {noimm8s
    cmp [r12],rax
    jne .Lenc_opcode
    cmp word ptr [r12+8],0x207d
    jne .Lenc_bad
    add r12,10
    mov byte ptr [rbp+E_NOIMM8],1
    jmp .Lenc_mnemonic
.Lenc_opcode:
    lea rax,[r12+3]
    cmp rax,r13
    jae .Lenc_try_evex
    cmp word ptr [r12],0x7364        # ds
    jne .Lenc_try_addr
    cmp byte ptr [r12+2],32
    jne .Lenc_bad
    mov byte ptr [rbp+E_EXTRA],0x3e
    mov byte ptr [rbp+E_REPEAT],1
    add r12,3
    jmp .Lenc_try_evex
.Lenc_try_addr:
    lea rax,[r12+7]
    cmp rax,r13
    jae .Lenc_try_evex
    cmp dword ptr [r12],0x72646461   # addr32
    jne .Lenc_try_evex
    cmp word ptr [r12+4],0x3233
    jne .Lenc_bad
    cmp byte ptr [r12+6],32
    jne .Lenc_bad
    add r12,7
    inc byte ptr [rbp+E_REPEAT]
    cmp byte ptr [rbp+E_REPEAT],3
    ja .Lenc_bad
    mov byte ptr [rbp+E_EXTRA],0x67
    jmp .Lenc_try_addr
.Lenc_try_evex:
    lea rax,[r12+7]
    cmp rax,r13
    ja .Lenc_mnemonic
    cmp dword ptr [r12],0x6576657b  # {evex}
    jne .Lenc_mnemonic
    cmp word ptr [r12+4],0x7d78
    jne .Lenc_bad
    cmp byte ptr [r12+6],32
    jne .Lenc_bad
    mov byte ptr [rbp+E_EV],1
    add r12,7
    call .Lenc_space
    lea rax,[r12+8]
    cmp rax,r13
    ja .Lenc_mnemonic
    movabs rax,0x207d65726f74737b    # {store}
    cmp [r12],rax
    jne 1f
    add r12,8
    mov byte ptr [rbp+E_ALT],8
    jmp .Lenc_mnemonic
1:  cmp dword ptr [r12],0x616f6c7b  # {load}
    jne .Lenc_mnemonic
    cmp word ptr [r12+4],0x7d64
    jne .Lenc_bad
    cmp byte ptr [r12+6],32
    jne .Lenc_bad
    add r12,7
    mov byte ptr [rbp+E_ALT],4
.Lenc_mnemonic:
    xor ecx,ecx
1:  cmp r12,r13
    jae 2f
    mov al,[r12]
    cmp al,32
    je 2f
    cmp al,9
    je 2f
    cmp ecx,15
    jae .Lenc_bad
    test al,al
    jz .Lenc_bad
    mov [rbp+rcx],al
    inc r12
    inc ecx
    jmp 1b
2:  test ecx,ecx
    jz .Lenc_bad
    call .Lenc_space
    cmp r12,r13
    jae .Lenc_select
    cmp dword ptr [rbp],0x706f6e2e  # .nops
    jne .Lenc_arg
    cmp byte ptr [rbp+E_NOIMM8],0
    jne .Lenc_bad
    cmp byte ptr [rbp+E_EV],0
    jne .Lenc_bad
    cmp word ptr [rbp+E_SHORT],0
    jne .Lenc_bad
    cmp dword ptr [rbp+4],115
    jne .Lenc_bad
    cmp qword ptr [rbp+8],0
    jne .Lenc_bad
    cmp byte ptr [rbp+E_LONG],0
    jne .Lenc_bad
    cmp word ptr [rbp+E_DATA16],0
    jne .Lenc_bad
    call .Lenc_int
    cmp rax,1
    jb .Lenc_bad
    cmp rax,15
    ja .Lenc_bad
    mov ebx,eax
    call .Lenc_space
    cmp r12,r13
    jne .Lenc_bad
    mov rdi,r14
    lea rsi,[rip+.Lenc_nops]
    cmp ebx,9
    ja 1f
    lea eax,[rbx-1]
    imul eax,ebx
    shr eax,1
    add rsi,rax
    mov ecx,ebx
    jmp 2f
1:  lea ecx,[rbx-9]
    mov al,0x66
    rep stosb
    mov al,0x2e
    stosb
    add rsi,28
    mov ecx,8
2:  rep movsb
    mov eax,ebx
    jmp .Lenc_leave

.Lenc_arg:
    cmp dword ptr [rbp+E_N],4
    jae .Lenc_bad
    cmp r12,r13
    jae .Lenc_bad
    movzx eax,byte ptr [r12]
    cmp al,91
    je .Lenc_bare_mem
    cmp al,45
    je .Lenc_imm
    sub eax,48
    cmp eax,9
    jbe .Lenc_imm
    mov [rbp+E_SAVED],r12
    call .Lenc_register
    test eax,eax
    jz .Lenc_direct
    cmp eax,M
    jae .Lenc_mem
    cmp edx,16
    jb .Lenc_arg_done
    cmp eax,16                       # never admit RIP as a GPR
    jb .Lenc_bad
    cmp byte ptr [rbp+E_EV],0
    je .Lenc_bad
    jmp .Lenc_arg_done
.Lenc_direct:
    mov r12,[rbp+E_SAVED]
    cmp dword ptr [rbp+E_N],0
    jne .Lenc_bad
    mov dword ptr [r15+12],1
    call .Lenc_symbol
    jmp 1f
.Lenc_imm:
    cmp byte ptr [rbp+E_HASIMM],0
    jne .Lenc_bad
    call .Lenc_int
    mov [rbp+E_IMM],rax
1:  mov byte ptr [rbp+E_HASIMM],1
    mov eax,I
    xor edx,edx
.Lenc_arg_done:
    mov ecx,[rbp+E_N]
    mov [rbp+rcx+16],al
    mov [rbp+rcx+E_REG],dl
    inc dword ptr [rbp+E_N]
    call .Lenc_space
    cmp r12,r13
    je .Lenc_select
    cmp byte ptr [r12],123
    jne 1f
    call .Lenc_ev_mask
1:  cmp byte ptr [r12],44
    jne .Lenc_bad
    inc r12
    call .Lenc_space
    jmp .Lenc_arg

# Token operations always stop at the end pointer, without reading a NUL.
.Lenc_space:
    cmp r12,r13
    jae .Lenc_ret
    cmp byte ptr [r12],32
    je 1f
    cmp byte ptr [r12],9
    jne .Lenc_ret
1:  inc r12
    jmp .Lenc_space
.Lenc_word:
    mov qword ptr [rbp+E_TOKEN],0
    xor ecx,ecx
1:  cmp r12,r13
    jae 3f
    mov al,[r12]
    cmp al,48
    jb 3f
    cmp al,57
    jbe 2f
    cmp al,97
    jb 3f
    cmp al,122
    ja 3f
2:  cmp ecx,8
    jae 3f
    mov [rbp+rcx+E_TOKEN],al
    inc r12
    inc ecx
    jmp 1b
3:  mov rax,[rbp+E_TOKEN]
    ret
.Lenc_register:
    call .Lenc_word
    lea rsi,[rip+.Lenc_names]
    lea rdx,[rip+.Lenc_names_end]
1:  cmp [rsi],rax
    je 2f
    add rsi,12
    cmp rsi,rdx
    jb 1b
    xor eax,eax
    ret
2:  movzx edx,byte ptr [rsi+9]
    movzx eax,byte ptr [rsi+8]
    mov cl,[rsi+10]
    or [rbp+E_BYTE],cl
    ret
.Lenc_int:
    xor r8d,r8d
    cmp r12,r13
    jae .Lenc_bad
    cmp byte ptr [r12],45
    jne .Lenc_uint
    inc r12
    mov r8d,1
.Lenc_uint:
    xor eax,eax
    mov r9d,10
    mov r10,r12
1:  cmp r12,r13
    jae 2f
    movzx ecx,byte ptr [r12]
    sub ecx,48
    cmp ecx,9
    ja 2f
    mul r9
    test rdx,rdx
    jnz .Lenc_bad
    add rax,rcx
    jc .Lenc_bad
    inc r12
    jmp 1b
2:  cmp r12,r10
    je .Lenc_bad
    movabs rdx,0x7fffffffffffffff
    add rdx,r8
    cmp rax,rdx
    ja .Lenc_bad
    test r8d,r8d
    jz .Lenc_ret
    neg rax
    ret

# Direct and RIP-relative symbol operands can have a signed decimal addend.
# Include @PLT or @GOTPCREL in the spelling for the ELF caller to split off.
.Lenc_symbol:
    cmp dword ptr [r15+8],0
    jne .Lenc_bad
    mov [r15+16],r12
1:  cmp r12,r13
    jae 3f
    movzx eax,byte ptr [r12]
    cmp al,46
    je 2f
    cmp al,95
    je 2f
    cmp al,36
    je 2f
    cmp al,64
    je 2f
    cmp al,48
    jb 3f
    cmp al,57
    jbe 2f
    or al,32
    cmp al,97
    jb 3f
    cmp al,122
    ja 3f
2:  inc r12
    jmp 1b
3:  mov rax,r12
    sub rax,[r15+16]
    jz .Lenc_bad
    cmp rax,65536
    ja .Lenc_bad
    mov [r15+8],eax
    call .Lenc_space
    cmp r12,r13
    jae .Lenc_ret
    xor r8d,r8d
    cmp byte ptr [r12],43
    je 4f
    cmp byte ptr [r12],45
    jne .Lenc_ret
    inc r8d
4:  inc r12
    call .Lenc_space
    call .Lenc_uint
    mov [r15+24],rax
    ret

.Lenc_mem:
    mov [rbp+E_MEM],al
    call .Lenc_space
    call .Lenc_word
    cmp rax,0x727470                 # ptr
    jne .Lenc_bad
    call .Lenc_space
    lea rax,[r12+3]
    cmp rax,r13
    jae 1f
    cmp word ptr [r12+1],0x3a73      # s:
    jne 1f
    mov al,[r12]
    sub al,2
    cmp al,0x64
    jb .Lenc_bad
    cmp al,0x65
    ja .Lenc_bad
    mov [rbp+E_SEG],al
    add r12,3
    jmp 1f
.Lenc_bare_mem:
    mov byte ptr [rbp+E_MEM],M
1:  cmp dword ptr [rbp+E_N],2
    ja .Lenc_bad
    cmp byte ptr [rbp+16],M
    jae .Lenc_bad
    cmp byte ptr [rbp+17],M
    jae .Lenc_bad
    cmp r12,r13
    jae .Lenc_bad
    cmp byte ptr [r12],91
    jne .Lenc_bad
    inc r12
    call .Lenc_space
    cmp r12,r13
    jae .Lenc_bad
    movzx eax,byte ptr [r12]
    cmp al,45
    je .Lenc_abs
    sub eax,48
    cmp eax,9
    ja 2f
    lea rcx,[r12+1]
    cmp rcx,r13
    jae .Lenc_bad
    cmp byte ptr [rcx],42
    je .Lenc_scaled
    jmp .Lenc_abs
2:  call .Lenc_register
    cmp eax,8
    je 4f
    cmp eax,4
    jne .Lenc_bad
    cmp byte ptr [rbp+E_SEG],0x65
    je .Lenc_set_addr32
    cmp dword ptr [rbp],0x61656c    # lea
    jne .Lenc_bad
    cmp byte ptr [rbp+16],4
    jne .Lenc_bad
.Lenc_set_addr32:
    mov byte ptr [rbp+E_ADDR32],1
4:  mov [rbp+E_BASE],edx
    call .Lenc_space
    cmp r12,r13
    jae .Lenc_bad
    cmp byte ptr [r12],93
    je .Lenc_close
    cmp byte ptr [r12],45
    je .Lenc_minus
    cmp byte ptr [r12],43
    jne .Lenc_bad
    inc r12
    call .Lenc_space
    cmp r12,r13
    jae .Lenc_bad
    movzx eax,byte ptr [r12]
    sub eax,48
    cmp eax,9
    ja 3f
    lea rcx,[r12+1]
    cmp rcx,r13
    jae .Lenc_bad
    cmp byte ptr [rcx],42
    je .Lenc_scaled
    jmp .Lenc_abs
3:  cmp dword ptr [rbp+E_BASE],16
    jne .Lenc_index_reg
    mov dword ptr [r15+12],2
    call .Lenc_symbol
    jmp .Lenc_close
.Lenc_scaled:
    test eax,eax
    jz .Lenc_bad
    lea ecx,[rax-1]
    test ecx,eax
    jnz .Lenc_bad
    bsf eax,eax
    mov [rbp+E_SCALE],eax
    add r12,2
.Lenc_index_reg:
    cmp dword ptr [rbp+E_BASE],16
    je .Lenc_bad
    call .Lenc_register
    mov ecx,8
    cmp byte ptr [rbp+E_ADDR32],0
    je 1f
    mov ecx,4
1:  cmp eax,ecx
    jne .Lenc_bad
    cmp edx,16
    jae .Lenc_bad
    cmp edx,4
    je .Lenc_bad
    mov [rbp+E_INDEX],edx
    call .Lenc_space
    cmp r12,r13
    jae .Lenc_bad
    cmp byte ptr [r12],93
    je .Lenc_close
    cmp byte ptr [r12],45
    je .Lenc_minus
    cmp byte ptr [r12],43
    jne .Lenc_bad
    inc r12
    call .Lenc_space
.Lenc_abs:
    call .Lenc_int
    jmp 1f
.Lenc_minus:
    inc r12
    call .Lenc_space
    mov r8d,1
    call .Lenc_uint
1:  movsxd rdx,eax
    cmp rdx,rax
    jne .Lenc_bad
    mov [rbp+E_DISP],eax
.Lenc_close:
    call .Lenc_space
    cmp r12,r13
    jae .Lenc_bad
    cmp byte ptr [r12],93
    jne .Lenc_bad
    inc r12
    movzx eax,byte ptr [rbp+E_MEM]
    xor edx,edx
    jmp .Lenc_arg_done

# Open addressing keeps alternatives for a key in declaration order.
# Compare the complete mnemonic and all four operand classes.
.Lenc_hash:
    mov eax,[rsi]
    rol eax,11
    xor eax,[rsi+4]
    rol eax,7
    xor eax,[rsi+8]
    rol eax,13
    xor eax,[rsi+12]
    rol eax,11
    xor eax,[rsi+16]
    imul eax,eax,0x9e3779b1
    shr eax,20
    ret
.Lenc_init:
    lea rsi,[rip+.Lenc_forms]
    lea rdi,[rip+.Lenc_index]
    lea r8,[rip+.Lenc_forms_end]
1:  call .Lenc_hash
2:  cmp qword ptr [rdi+rax*8],0
    je 3f
    inc eax
    and eax,4095
    jmp 2b
3:  mov [rdi+rax*8],rsi
    add rsi,28
    cmp rsi,r8
    jb 1b
    mov dword ptr [rip+.Lenc_ready],1
    ret

.Lenc_select:
    mov rsi,rbp
    call .Lenc_hash
    mov [rbp+E_SLOT],eax
.Lenc_try:
    mov eax,[rbp+E_SLOT]
    lea rdx,[rip+.Lenc_index]
    mov rbx,[rdx+rax*8]
    test rbx,rbx
    jz .Lenc_bad
    inc eax
    and eax,4095
    mov [rbp+E_SLOT],eax
    mov rax,[rbx]
    cmp rax,[rbp]
    jne .Lenc_try
    mov rax,[rbx+8]
    cmp rax,[rbp+8]
    jne .Lenc_try
    mov eax,[rbx+16]
    cmp eax,[rbp+16]
    jne .Lenc_try
    cmp byte ptr [rbp+E_NOIMM8],0
    je .Lenc_width_ready
    cmp byte ptr [rbx+17],I
    jne .Lenc_bad
    movzx eax,byte ptr [rbx+16]
    cmp al,2
    je 1f
    cmp al,4
    je 1f
    cmp al,8
    jne .Lenc_bad
1:  cmp byte ptr [rbx+20],0x81
    jne .Lenc_try
    cmp byte ptr [rbx+22],GROUP
    jne .Lenc_bad
.Lenc_width_ready:
    cmp byte ptr [rbx+25],0
    setne al
    cmp al,[rbp+E_EV]
    jne .Lenc_try
    xor eax,eax
    cmp byte ptr [rbp+E_MEM],0
    je .Lenc_have_alt
    mov al,[rbx+27]
    and al,12
.Lenc_have_alt:
    cmp al,[rbp+E_ALT]
    jne .Lenc_try
    mov ax,[rbx+25]
    mov [rbp+E_LL],ax
    cmp byte ptr [rbp+E_MASK],0
    je .Lenc_mask_ok
    test byte ptr [rbx+27],1
    jz .Lenc_bad
    test byte ptr [rbp+E_MASK],0x80
    jz .Lenc_mask_ok
    test byte ptr [rbx+27],2
    jz .Lenc_bad
.Lenc_mask_ok:
    movzx edx,byte ptr [rbx+22]
    cmp edx,ACC
    jne 1f
    cmp byte ptr [rbp+E_REG],0
    jne .Lenc_try
1:  cmp edx,CLCOUNT
    jne 2f
    cmp byte ptr [rbp+E_REG+1],1
    jne .Lenc_bad
2:  cmp edx,REL
    je .Lenc_branch
    cmp byte ptr [rbp+E_LONG],0
    je 3f
    cmp byte ptr [rbp+E_MEM],0
    je .Lenc_bad
3:  cmp dword ptr [r15+12],1
    je .Lenc_bad
    jmp .Lenc_tail_size
.Lenc_branch:
    mov byte ptr [rbp+E_ISREL],1
    cmp byte ptr [rbx+24],SIGN8
    jne .Lenc_tail_size
    cmp byte ptr [rbp+E_LONG],0
    jne .Lenc_try
    cmp dword ptr [r15+8],0
    je .Lenc_tail_size
    # Short jumps are reserved for our section-local branch labels.
    cmp dword ptr [r15+8],8
    jb .Lenc_try
    mov rax,[r15+16]
    movabs rcx,0x68636e6172624c2e    # .Lbranch
    cmp [rax],rcx
    jne .Lenc_try

.Lenc_tail_size:
    movzx ecx,byte ptr [rbx+24]
    mov rax,[rbp+E_IMM]
    test ecx,ecx
    jz .Lenc_plan
    cmp ecx,SIGN8
    jne 1f
    movsx rdx,al
    cmp rdx,rax
    jne .Lenc_try
    mov ecx,1
    jmp .Lenc_set_size
1:  cmp ecx,SIGN32
    jne 2f
    movsxd rdx,eax
    cmp rdx,rax
    jne .Lenc_bad
    mov ecx,4
    jmp .Lenc_set_size
2:  cmp ecx,LIT0
    jb 3f
    and ecx,7
    mov [rbp+E_IMM],rcx
    mov ecx,1
    jmp .Lenc_set_size
3:  cmp ecx,8
    je .Lenc_set_size
    cmp ecx,4
    je 5f
    cmp ecx,2
    je 4f
    cmp rax,-128
    jl .Lenc_bad
    cmp rax,255
    jg .Lenc_bad
    jmp .Lenc_set_size
4:  cmp rax,-32768
    jl .Lenc_bad
    cmp rax,65535
    jg .Lenc_bad
    jmp .Lenc_set_size
5:  cmp rax,-2147483648
    jl .Lenc_bad
    mov edx,0xffffffff
    cmp rax,rdx
    jg .Lenc_bad
.Lenc_set_size:
    mov [rbp+E_IMMN],ecx

.Lenc_plan:
    movzx eax,word ptr [rbx+20]
    mov [rbp+E_OPCODE],eax
    test eax,W
    jz 1f
    mov byte ptr [rbp+E_REX],8
1:  movzx eax,byte ptr [rbx+22]
    test eax,eax
    jz .Lenc_emit
    cmp eax,ACC
    je .Lenc_emit
    cmp eax,REL
    je .Lenc_emit
    cmp eax,OPREG
    jne 2f
    mov dl,[rbp+E_REG]
    test dl,8
    jz 3f
    or byte ptr [rbp+E_REX],1
3:  and dl,7
    or [rbp+E_OPCODE],dl
    jmp .Lenc_emit
2:  mov byte ptr [rbp+E_HASMOD],1
    movzx ecx,byte ptr [rbx+23]
    xor r8d,r8d
    cmp eax,XA_MID
    jae .Lenc_extended
    cmp eax,SHIFTCL
    jne 8f
    cmp byte ptr [rbp+E_REG+2],1
    jne .Lenc_bad
    jmp 4f
8:  cmp eax,STORE
    je 4f
    cmp eax,LOAD
    jne .Lenc_digit
    cmp byte ptr [rbp+E_EV],0
    jne .Lenc_load
    # vmovdqa low, high: reverse the ModR/M fields and use 7F to
    # put the high register in R instead of B, saving a prefix byte.
    mov edx,[rbp+E_OPCODE]
    and edx,0x7fff
    cmp edx,XAV+XA0+XA66+0x6f
    jne .Lenc_load
    cmp byte ptr [rbp+17],M
    jae .Lenc_load
    cmp byte ptr [rbp+E_REG],8
    jae .Lenc_load
    cmp byte ptr [rbp+E_REG+1],8
    jb .Lenc_load
    mov byte ptr [rbp+E_OPCODE],0x7f
    jmp 4f
.Lenc_load:
    inc r8d                         # r/m is the second operand
    movzx ecx,byte ptr [rbp+E_REG]
    jmp 5f
4:  movzx ecx,byte ptr [rbp+E_REG+1]
5:
.Lenc_reg_bits:
    test ecx,16
    jz 6f
    or byte ptr [rbp+E_REX],16
6:  test ecx,8
    jz .Lenc_digit
    or byte ptr [rbp+E_REX],4
.Lenc_digit:
    and ecx,7
    shl ecx,3
    mov [rbp+E_MOD],ecx
    cmp byte ptr [rbp+r8+16],M
    jae .Lenc_address
    movzx eax,byte ptr [rbp+r8+E_REG]
    test eax,16
    jz 6f
    or byte ptr [rbp+E_REX],2
6:  test eax,8
    jz 7f
    or byte ptr [rbp+E_REX],1
7:  and eax,7
    or eax,0xc0
    or [rbp+E_MOD],eax
    jmp .Lenc_emit

.include "lean4/amd64-encode-ext.inc"

.Lenc_address:
    mov eax,[rbp+E_BASE]
    cmp eax,16
    je .Lenc_rip
    mov edx,[rbp+E_INDEX]
    cmp eax,17
    je .Lenc_no_base
    test al,8
    jz 1f
    or byte ptr [rbp+E_REX],1
1:  and eax,7
    mov ecx,[rbp+E_DISP]
    cmp byte ptr [rbp+E_LONG],0
    jne 3f
    cmp byte ptr [rbp+E_SHORT],0
    jne 2f
    test ecx,ecx
    jnz 2f
    cmp eax,5                        # [rbp] and [r13] use a zero disp8
    jne 4f
2:  movzx r10d,byte ptr [rbp+E_TUPLE]
    test r10d,r10d
    jz .Lenc_signed_byte
    # Only exact multiples have an EVEX disp8*N encoding. Keep E_DISP
    # unchanged until the quotient is known to fit a signed byte.
    mov r11d,ecx
    lea esi,[r10-1]
    test esi,r11d
    jnz 3f
    bsf ecx,r10d
    sar r11d,cl
    mov ecx,r11d
.Lenc_signed_byte:
    movsx esi,cl
    cmp esi,ecx
    jne 3f
    mov [rbp+E_DISP],ecx
    or byte ptr [rbp+E_MOD],0x40
    mov dword ptr [rbp+E_DISPN],1
    jmp 4f
3:  or byte ptr [rbp+E_MOD],0x80
    mov dword ptr [rbp+E_DISPN],4
4:  cmp eax,4
    je .Lenc_sib
    cmp edx,16
    jne .Lenc_sib
    or [rbp+E_MOD],al
    jmp .Lenc_emit
.Lenc_rip:
    or byte ptr [rbp+E_MOD],5
    mov dword ptr [rbp+E_DISPN],4
    jmp .Lenc_emit
.Lenc_no_base:
    mov eax,5
    mov dword ptr [rbp+E_DISPN],4
.Lenc_sib:
    or byte ptr [rbp+E_MOD],4
    mov byte ptr [rbp+E_HASSIB],1
    cmp edx,16
    jne 1f
    mov edx,4
1:  test dl,8
    jz 2f
    or byte ptr [rbp+E_REX],2
2:  and edx,7
    shl edx,3
    or eax,edx
    mov edx,[rbp+E_SCALE]
    shl edx,6
    or eax,edx
    mov [rbp+E_SIB],eax

# Compute the complete layout before writing a pending reference. The offset
# is relative to the first byte, including all legacy and REX prefixes.
.Lenc_emit:
    mov rdi,r14
    mov edx,[rbp+E_OPCODE]
    cmp byte ptr [rbp+E_SHORT],0
    je 1f
    cmp dword ptr [rbp+E_DISPN],1
    jne .Lenc_bad
1:  movzx ecx,byte ptr [rbp+E_REPEAT]
    test ecx,ecx
    jz .Lenc_no_extra
    cmp dword ptr [rbp+E_SEG],0
    jne .Lenc_bad
    mov al,[rbp+E_EXTRA]
    cmp al,0x67
    jne 2f
    cmp byte ptr [rbp+E_HASMOD],0
    je .Lenc_bad
    cmp byte ptr [rbp+E_MEM],0
    jne .Lenc_bad
    jmp 3f
2:  cmp edx,0x75                     # DS or branch hint
    je 3f
    cmp byte ptr [rbp+E_MEM],0
    je .Lenc_bad
3:  rep stosb
.Lenc_no_extra:
    cmp dword ptr [rbp+E_SEG],0
    je .Lenc_standard
    mov al,[rbp+E_SEG]
    test al,al
    jz .Lenc_data16
    cmp byte ptr [rbp+E_ADDR32],0
    je 1f
    mov ecx,edx
    and ecx,~(W+P66+3)
    cmp ecx,0x88                    # mov [gs:ecx], r or mov r, [gs:ecx]
    jne .Lenc_bad
    stosb
    jmp .Lenc_data16
1:
    .ifdef ELAN_TEXT
    cmp edx,W+0x89
    je 2f
    cmp edx,0x80
    jne 3f
    cmp byte ptr [rbx+23],7
    jne .Lenc_bad
    jmp 2f
3:
    .endif
    cmp edx,W+0x8b                  # MOV or ALU r64, qword ptr fs:/gs:[...]
    je 2f
    mov ecx,edx
    and ecx,~0x38                   # keep the width and memory-source direction
    cmp ecx,W+0x03
    jne .Lenc_bad
2:  stosb
.Lenc_data16:
    movzx ecx,byte ptr [rbp+E_DATA16]
    test ecx,ecx
    jz .Lenc_force_w
    cmp ecx,2
    je 1f
    cmp edx,W+0x8b
    je 2f
    cmp edx,W+0x03
    je 2f
    cmp edx,XA38+XA66+XAW+0xf6
    je 2f
    cmp edx,W+0x8d
    jne .Lenc_bad
    cmp dword ptr [rbp+E_BASE],16
    jne .Lenc_bad
    jmp 2f
1:  cmp edx,0xe8
    jne .Lenc_bad
2:  mov al,0x66
    rep stosb
.Lenc_force_w:
    cmp byte ptr [rbp+E_REX64],0
    je .Lenc_standard
    cmp byte ptr [rbp+E_DATA16],2
    je 3f
    cmp edx,0xff
    jne .Lenc_bad
    cmp byte ptr [rbx+23],4
    jne .Lenc_bad
3:  or byte ptr [rbp+E_REX],8
.Lenc_standard:
    test edx,XAV
    jnz .Lenc_vex
    cmp byte ptr [rbp+E_ADDR32],0
    je 1f
    cmp byte ptr [rbp+E_SEG],0x65
    je 2f
    cmp edx,0x8d
    jne .Lenc_bad
2:  mov al,0x67
    stosb
1:
    mov ecx,edx
    and ecx,0xc00
    jz .Lenc_rex
    mov al,0x66
    cmp ecx,P66
    je 1f
    mov al,0xf2
    cmp ecx,PF2
    je 1f
    mov al,0xf3
1:  stosb
.Lenc_rex:
    mov al,[rbp+E_REX]
    test al,al
    jnz 1f
    test byte ptr [rbp+E_BYTE],1
    jz 2f
1:  test byte ptr [rbp+E_BYTE],2
    jnz .Lenc_bad
    or al,0x40
    stosb
2:  test edx,ESC
    jz 3f
    mov al,0x0f
    stosb
    test edx,0x3000
    jz .Lenc_op_byte
    mov al,0x38
    test edx,0x1000
    jnz 4f
    mov al,0x3a
4:  stosb
3:
.Lenc_op_byte:
    mov al,dl
    stosb
    cmp byte ptr [rbp+E_HASMOD],0
    je .Lenc_immediate
    mov al,[rbp+E_MOD]
    stosb
    cmp byte ptr [rbp+E_HASSIB],0
    je 4f
    mov al,[rbp+E_SIB]
    stosb
4:  mov ecx,[rbp+E_DISPN]
    test ecx,ecx
    jz .Lenc_immediate
    cmp dword ptr [r15+12],2
    jne 5f
    mov rax,rdi
    sub rax,r14
    mov [r15],eax
    mov [r15+4],ecx
5:  lea rsi,[rbp+E_DISP]
    rep movsb
.Lenc_immediate:
    mov ecx,[rbp+E_IMMN]
    test ecx,ecx
    jz .Lenc_done
    cmp dword ptr [r15+12],1
    jne 1f
    mov rax,rdi
    sub rax,r14
    mov [r15],eax
    mov [r15+4],ecx
1:  mov rax,rdi
    sub rax,r14
    add eax,ecx
    cmp eax,15
    ja .Lenc_bad
    lea rsi,[rbp+E_IMM]
    rep movsb
.Lenc_done:
    mov rax,rdi
    sub rax,r14
    jmp .Lenc_leave
.Lenc_bad:
    xor eax,eax
    mov rsp,rbp
.Lenc_leave:
    add rsp,E_FRAME
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
.Lenc_ret:
    ret
