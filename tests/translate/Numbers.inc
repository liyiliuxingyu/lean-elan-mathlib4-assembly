# SPDX-License-Identifier: Apache-2.0
# Decimal signed operands, one optional leading minus. Windows scans
# UTF-16 code units; Linux reads the byte arguments supplied at _start.
.bss
.balign 8
.Linput: .zero 8
.Lleft: .zero 8
.text
box_enter asm_numbers_init
    first r10
.ifdef WIN64
    xor r11d,r11d
.Lexe:
    movzx eax,word ptr [r10]
    test eax,eax
    jz .Linit_done
    add r10,2
    cmp eax,'"'
    jne 1f
    xor r11d,1
    jmp .Lexe
1:  test r11d,r11d
    jnz .Lexe
    cmp eax,' '
    je .Linit_done
    cmp eax,9
    jne .Lexe
.Linit_done:
.else
    mov rax,[r10]
    test rax,rax
    jz 1f
    dec rax
1:  mov [rip+.Lleft],rax
    add r10,16
.endif
    mov [rip+.Linput],r10
box_leave asm_numbers_init

.macro read_digit
.ifdef WIN64
    movzx edx,word ptr [r10]
.else
    movzx edx,byte ptr [r10]
.endif
.endm
.macro consume_digit
.ifdef WIN64
    add r10,2
.else
    inc r10
.endif
.endm

# Return status in edx: 0 end, 1 valid, 2 invalid. Value in eax.
box_enter asm_read_int
    mov r10,[rip+.Linput]
    xor r11d,r11d
.ifdef WIN64
.Lwhitespace:
    read_digit
    test edx,edx
    jz .Lend_numbers
    cmp edx,' '
    je 1f
    cmp edx,9
    jne .Lstart_number
1:  add r10,2
    jmp .Lwhitespace
.Lstart_number:
    cmp edx,'"'
    jne .Lsign
    or r11d,1
    add r10,2
.else
    cmp qword ptr [rip+.Lleft],0
    je .Lend_numbers
    dec qword ptr [rip+.Lleft]
    add qword ptr [rip+.Linput],8
    mov r10,[r10]
.endif
.Lsign:
    read_digit
    cmp edx,'-'
    jne .Lunsigned
    or r11d,2
    consume_digit
.Lunsigned:
    xor eax,eax
    xor ecx,ecx
.Ldigits:
    read_digit
    sub edx,'0'
    cmp edx,9
    ja .Lseparator
    imul eax,eax,10
    add eax,edx
    cmp eax,23170
    ja .Lparse_error
    inc ecx
    consume_digit
    jmp .Ldigits
.Lseparator:
    test ecx,ecx
    jz .Lparse_error
.ifdef WIN64
    test r11d,1
    jz 2f
    cmp word ptr [r10],'"'
    jne .Lparse_error
    add r10,2
2:  read_digit
    cmp edx,' '
    je 3f
    cmp edx,9
    je 3f
    test edx,edx
    jnz .Lparse_error
3:  mov [rip+.Linput],r10
.else
    cmp byte ptr [r10],0
    jne .Lparse_error
.endif
    test r11d,2
    jz 4f
    neg eax
4:  mov edx,1
    jmp .Lparsed
.Lparse_error:
    mov edx,2
    jmp .Lparsed
.Lend_numbers:
    xor edx,edx
.Lparsed:
box_leave asm_read_int
