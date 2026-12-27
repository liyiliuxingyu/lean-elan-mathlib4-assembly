# SPDX-License-Identifier: Apache-2.0
# Additional 0F maps and VEX instructions. The decoder has already copied
# at most fifteen bytes into a zero-filled window. .Ldx_done checks the
# consumed length even if an incomplete final field happens to read as 0.
.ifdef LEANASM_COFF
.section .rdata,"dr"
.else
.section .rodata
.endif
.macro xa name,code,mode=XA_LOAD,reg=16,rm=16,mem=16,v=0,imm=0,ext=0
    .short \code
    .byte \mode,\reg,\rm,\mem,\v,\imm,\ext,0,0,0
1:  .asciz "\name"
    .if (.-1b)<16
        .zero 16-(.-1b)
    .endif
.endm
.balign 4
.Ldx_extended:
.include "lean4/amd64-extended.inc"
.Ldx_extended_end:
.purgem xa
.Ldx_m_vzeroupper: .asciz "vzeroupper"
dx_table ymm,ymm0,ymm1,ymm2,ymm3,ymm4,ymm5,ymm6,ymm7,ymm8,ymm9,ymm10,ymm11,ymm12,ymm13,ymm14,ymm15
.Ldx_ymmptr: .asciz "ymmword ptr "

.text
.Ldx_vex:
    # No legacy prefix is accepted in front of a VEX prefix.
    lea rax,[rbp+1]
    cmp r12,rax
    jne .Ldx_bad
    movzx eax,byte ptr [r12]
    inc r12
    mov r15d,eax
    not r15d
    shr r15d,5
    mov r10d,XAV+XA0
    cmp r13b,0xc5
    jne 1f
    and r15d,4                      # only ~R in the two-byte form
    jmp 2f
1:  and r15d,7                      # ~R, ~X, ~B
    and eax,31
    dec eax                         # map 1/2/3 -> 0F, 0F38, 0F3A
    cmp eax,2
    ja .Ldx_bad
    shl eax,12
    or r10d,eax
    movzx eax,byte ptr [r12]
    inc r12
    test al,0x80
    jz 2f
    or r10d,XAW
2:  test al,4
    jz 3f
    or r10d,XAL
3:  mov ecx,eax
    not ecx
    shr ecx,3
    and ecx,15
    mov [rbp+DX_V],ecx
    and eax,3
    cmp eax,2
    jb 4f
    xor eax,1                       # VEX pp=2 is F3, pp=3 is F2
4:  shl eax,10
    or r10d,eax
    movzx eax,byte ptr [r12]
    inc r12
    or r10d,eax
    cmp r10d,XAV+XA0+0x77
    jne .Ldx_find_extended
    cmp word ptr [rbp],0xf8c5
    jne .Ldx_bad
    dx_name vzeroupper
    jmp .Ldx_one

.Ldx_extended_legacy:
    mov r10d,[rbp+DX_PFX]
    shl r10d,10
    or r10d,XA0
    test r15b,8
    jz 1f
    or r10d,XAW
1:  cmp r13b,0x38
    je 2f
    cmp r13b,0x3a
    jne 4f
    or r10d,0x2000
    jmp 3f
2:  or r10d,0x1000
3:  movzx r13d,byte ptr [r12]
    inc r12
4:  or r10d,r13d
.Ldx_find_extended:
    lea r11,[rip+.Ldx_extended]
    lea r9,[rip+.Ldx_extended_end]
1:  cmp [r11],r10w
    jne 2f
    cmp byte ptr [r11+2],XA_SHIFT
    jne 3f
    mov al,[r12]
    shr al,3
    and al,7
    cmp al,[r11+8]
    je 3f
2:  add r11,28
    cmp r11,r9
    jb 1b
    jmp .Ldx_bad
3:  movzx eax,byte ptr [r11+3]
    mov [rbp+DX_REGW],eax
    movzx eax,byte ptr [r11+4]
    mov [rbp+DX_RMW],eax
    movzx eax,byte ptr [r11+5]
    mov [rbp+DX_MEMW],eax
    cmp byte ptr [r11+6],0
    jne 4f
    cmp dword ptr [rbp+DX_V],0      # unused vvvv must encode as 1111
    jne .Ldx_bad
4:  cmp byte ptr [r11+7],0
    je 5f
    mov dword ptr [rbp+DX_IMM],-1
5:  call .Ldx_modrm
    cmp dword ptr [rbp+DX_M],3
    jne 6f
    cmp dword ptr [rbp+DX_RMW],0
    je .Ldx_bad
    jmp 7f
6:  cmp dword ptr [rbp+DX_MEMW],0
    je .Ldx_bad
7:  lea rbx,[r11+12]
    movzx r10d,byte ptr [r11+2]
    cmp r10d,XA_STORE
    je .Ldx_pair
    cmp r10d,XA_LOAD
    jne 8f
    mov dword ptr [rbp+DX_DIR],1
    jmp .Ldx_pair
8:  call .Ldx_mnemonic
    cmp r10d,XA_MASK_STORE
    je .Ldx_mask_store
    cmp r10d,XA_SHIFT
    je .Ldx_vshift
    call .Ldx_reg_field
    dx_put comma
    cmp r10d,XA_LAST
    je .Ldx_vlast
    cmp r10d,XA_ZERO
    je .Ldx_xmm_zero
    call .Ldx_v_field
    dx_put comma
    call .Ldx_rm_field
    cmp r10d,XA_BLEND
    jne .Ldx_imm_tail
    dx_put comma
    movzx eax,byte ptr [r12]
    inc r12
    test al,15
    jnz .Ldx_bad
    shr eax,4
    mov ecx,[rbp+DX_REGW]
    call .Ldx_register
    jmp .Ldx_done
.Ldx_mask_store:
    call .Ldx_rm_field
    dx_put comma
    call .Ldx_v_field
    dx_put comma
    call .Ldx_reg_field
    jmp .Ldx_done
.Ldx_vshift:
    call .Ldx_v_field
    dx_put comma
    call .Ldx_rm_field
    jmp .Ldx_imm_tail
.Ldx_vlast:
    call .Ldx_rm_field
    dx_put comma
    call .Ldx_v_field
    jmp .Ldx_done
.Ldx_xmm_zero:
    call .Ldx_rm_field
    dx_put comma
    xor eax,eax
    mov ecx,16
    call .Ldx_register
    jmp .Ldx_done
.Ldx_v_field:
    mov eax,[rbp+DX_V]
    movzx ecx,byte ptr [r11+6]
    jmp .Ldx_register
