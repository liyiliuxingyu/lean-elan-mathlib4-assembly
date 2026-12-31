# SPDX-License-Identifier: Apache-2.0
# Additional operand placements in VEX encodings. Return to the common
# ModR/M path with R8D selecting r/m and ECX holding reg or the group digit.
.Lenc_extended:
    cmp eax,XA_ZERO
    jne 1f
    cmp byte ptr [rbp+E_REG+2],0    # SHA256RNDS2 and BLENDVPS require XMM0
    jne .Lenc_bad
    jmp .Lenc_load
1:  cmp eax,XA_SHIFT
    jne 2f
    mov al,[rbp+E_REG]
    mov [rbp+E_V],al
    mov r8d,1
    jmp .Lenc_digit
2:  cmp eax,XA_LAST
    jne 3f
    mov al,[rbp+E_REG+2]
    mov [rbp+E_V],al
    jmp .Lenc_load
3:  mov dl,[rbp+E_REG+1]
    mov [rbp+E_V],dl
    cmp eax,XA_MASK_STORE
    jne 4f
    movzx ecx,byte ptr [rbp+E_REG+2]
    jmp .Lenc_reg_bits
4:
    .ifdef ELAN_TEXT
    cmp eax,XA_FMA4
    jne 6f
    mov dl,[rbp+E_REG+2]
    shl dl,4
    mov [rbp+E_IMM],dl
    mov dword ptr [rbp+E_IMMN],1
    mov r8d,3
    movzx ecx,byte ptr [rbp+E_REG]
    jmp .Lenc_reg_bits
6:
    .endif
    cmp eax,XA_BLEND
    jne 5f
    mov dl,[rbp+E_REG+3]
    shl dl,4
    mov [rbp+E_IMM],dl
    mov dword ptr [rbp+E_IMMN],1
5:  mov r8d,2
    movzx ecx,byte ptr [rbp+E_REG]
    jmp .Lenc_reg_bits

# EDX holds the packed opcode. Form the VEX payload from complemented
# extension bits and the complemented register number. Preserve the short
# prefix when X, B, W and the opcode map allow it.
.Lenc_vex:
    mov r9d,edx
    shr r9d,10
    and r9d,3
    cmp r9d,2
    jb 1f
    xor r9d,1
1:  cmp byte ptr [rbp+E_EV],0
    jne .Lenc_evex
    test edx,XAL
    jz 2f
    or r9d,4
2:  movzx ecx,byte ptr [rbp+E_V]
    xor ecx,15
    shl ecx,3
    or r9d,ecx
    movzx ecx,byte ptr [rbp+E_REX]
    test edx,0x3000
    jnz .Lenc_vex3
    test ecx,11
    jnz .Lenc_vex3
    mov al,0xc5
    stosb
    shl ecx,5
    xor ecx,0x80
    or ecx,r9d
    mov al,cl
    stosb
    jmp .Lenc_op_byte
.Lenc_vex3:
    mov eax,edx
    and eax,0x3000
    cmp eax,0x3000
    mov al,0xc4
    jne 1f
    mov al,0x8f
1:  stosb
    mov eax,edx
    shr eax,12
    and eax,3
    inc eax
    cmp eax,4
    jne 1f
    mov eax,8
1:  mov r8d,ecx
    not r8d
    shl r8d,5
    or al,r8b
    stosb
    and ecx,8
    shl ecx,4
    or ecx,r9d
    mov al,cl
    stosb
    jmp .Lenc_op_byte

# EVEX mask decorations are part of the first operand. A zeroing
# decorator requires an explicit nonzero mask and an eligible form.
.Lenc_ev_mask:
    cmp byte ptr [rbp+E_EV],0
    je .Lenc_bad
    cmp dword ptr [rbp+E_N],1
    jne .Lenc_bad
    lea rax,[r12+4]
    cmp rax,r13
    jae .Lenc_bad
    cmp word ptr [r12],0x6b7b
    jne .Lenc_bad
    cmp byte ptr [r12+3],125
    jne .Lenc_bad
    movzx eax,byte ptr [r12+2]
    sub eax,49
    cmp eax,6
    ja .Lenc_bad
    inc eax
    mov [rbp+E_MASK],al
    add r12,4
    call .Lenc_space
    cmp r12,r13
    jae .Lenc_bad
    cmp byte ptr [r12],123
    jne .Lenc_ret
    lea rax,[r12+3]
    cmp rax,r13
    jae .Lenc_bad
    cmp word ptr [r12+1],0x7d7a
    jne .Lenc_bad
    or byte ptr [rbp+E_MASK],0x80
    add r12,3
    call .Lenc_space
    cmp r12,r13
    jae .Lenc_bad
    ret

# R9D contains pp. EVEX.R' and V' are complemented high register bits.
.Lenc_evex:
    mov al,0x62
    stosb
    movzx ecx,byte ptr [rbp+E_REX]
    not ecx
    mov eax,ecx
    shl eax,5
    and ecx,16
    or eax,ecx
    mov ecx,edx
    shr ecx,12
    and ecx,3
    inc ecx
    or eax,ecx
    stosb
    movzx ecx,byte ptr [rbp+E_V]
    not ecx
    mov eax,ecx
    and eax,15
    shl eax,3
    or eax,r9d
    or al,4
    test edx,XAW
    jz 1f
    or al,0x80
1:  stosb
    movzx eax,byte ptr [rbp+E_LL]
    dec eax
    shl eax,5
    and ecx,16
    shr ecx,1
    or eax,ecx
    or al,[rbp+E_MASK]
    stosb
    jmp .Lenc_op_byte
