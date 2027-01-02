# SPDX-License-Identifier: Apache-2.0
# Sole optional argument: one decimal row. -1 requests the complete run,
# -2 represents invalid input. Parse only the actual platform arguments.
box_enter asm_parse_row
    first r10
.ifdef WIN64
    xor r11d,r11d
.Lprogram:
    movzx eax,word ptr [r10]
    test eax,eax
    jz .Lall
    add r10,2
    cmp eax,'"'
    jne 1f
    xor r11d,1
    jmp .Lprogram
1:  test r11d,r11d
    jnz .Lprogram
    cmp eax,' '
    je .Lspaces
    cmp eax,9
    jne .Lprogram
.Lspaces:
    movzx eax,word ptr [r10]
    test eax,eax
    jz .Lall
    cmp eax,' '
    je 1f
    cmp eax,9
    jne .Litem
1:  add r10,2
    jmp .Lspaces
.Litem:
    cmp eax,'"'
    jne .Ldecimal
    inc r11d
    add r10,2
.else
    cmp qword ptr [r10],1
    je .Lall
    cmp qword ptr [r10],2
    jne .Lsyntax
    mov r10,[r10+16]
.endif
.Ldecimal:
    xor eax,eax
    xor ecx,ecx
.Ldigit:
.ifdef WIN64
    movzx edx,word ptr [r10]
.else
    movzx edx,byte ptr [r10]
.endif
    sub edx,'0'
    cmp edx,9
    ja .Ltail
    imul eax,eax,10
    add eax,edx
    cmp eax,ROW_COUNT
    jae .Lsyntax
    inc ecx
    add r10,1
.ifdef WIN64
    inc r10
.endif
    jmp .Ldigit
.Ltail:
    test ecx,ecx
    jz .Lsyntax
.ifdef WIN64
    test r11d,r11d
    jz 2f
    cmp word ptr [r10],'"'
    jne .Lsyntax
    add r10,2
2:  movzx edx,word ptr [r10]
    cmp edx,' '
    je 3f
    cmp edx,9
    jne 4f
3:  add r10,2
    jmp 2b
4:  test edx,edx
.else
    cmp byte ptr [r10],0
.endif
    je .Lparsed
.Lsyntax:
    mov eax,-2
    jmp .Lparsed
.Lall:
    mov eax,-1
.Lparsed:
box_leave asm_parse_row
