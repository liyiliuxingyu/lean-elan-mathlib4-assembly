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
4:  cmp eax,XA_BLEND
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
1:  test edx,XAL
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
    mov al,0xc4
    stosb
    mov eax,edx
    shr eax,12
    and eax,3
    inc eax
    mov r8d,ecx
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
