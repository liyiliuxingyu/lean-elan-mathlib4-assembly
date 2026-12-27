# SPDX-License-Identifier: Apache-2.0
# The UInt64 writer resolves all calls and branches within the text section.
# The final image retains that section byte for byte. Its tiny startup
# routine reads the exact argument count, calls the last function and prints
# the unsigned result. The compiler/linker never executes the user's code.

# R10 = first argument vector, R11D = supplied arity. Numbers must be
# nonempty decimal UInt64 values. Test both multiply and add for overflow.
.macro ux_arguments unit
    cmp r11d,6
.set .Lux_count,.-1
    jne .Lux_bad
    xor r8d,r8d
    pxor xmm0,xmm0
    movdqu [rsp+48],xmm0
    movdqu [rsp+64],xmm0
    movdqu [rsp+80],xmm0
    test r11d,r11d
    jz .Lux_call
.Lux_next:
    mov r9,[r10+r8*8]
    xor eax,eax
.Lux_digit:
.if \unit == 2
    movzx ecx,word ptr [r9]
.else
    movzx ecx,byte ptr [r9]
.endif
    sub ecx,48
    cmp ecx,9
    ja .Lux_bad
    mov edx,10
    mul rdx
    test rdx,rdx
    jnz .Lux_bad
    add rax,rcx
    jc .Lux_bad
    add r9,\unit
.if \unit == 2
    cmp word ptr [r9],0
.else
    cmp byte ptr [r9],0
.endif
    jne .Lux_digit
    mov [rsp+48+r8*8],rax
    inc r8d
    cmp r8d,r11d
    jb .Lux_next
.Lux_call:
.endm

# RAX = result. Return the complete decimal line in R9, length in R10D.
.macro ux_decimal
    lea r9,[rsp+167]
    mov byte ptr [r9],10
    mov r8d,10
.Lux_convert:
    xor edx,edx
    div r8
    add edx,48
    dec r9
    mov [r9],dl
    test rax,rax
    jnz .Lux_convert
    lea r10,[rsp+168]
    sub r10,r9
.endm

.macro ux_diagnostic
.Lux_error:
    .ascii "expected "
.Lux_arity:
    .ascii "0 decimal UInt64 arguments\n"
.equ UX_ERROR_SIZE,.-.Lux_error
.endm

.include "uint64-image.inc"

.text
.Lprogram_format:
    cld
    cmp qword ptr [rip+parameter_count],6
    ja .Lprogram_error
    mov edx,[rip+.Lobj_size]
    cmp edx,OUTPUT_LIMIT
    ja .Lprogram_error
    mov eax,[rip+.Lobj_wrapper]
    cmp eax,edx
    jae .Lprogram_error
    lea rdi,[rip+.Lprogram]
    lea rsi,[rip+.Lprogram_template]
    mov ecx,PROGRAM_PREFIX
    rep movsb
    lea rsi,[rip+.Lprogram]
    mov cl,[rip+parameter_count]
    mov [rsi+(.Lux_count-.Lprogram_template)],cl
    add cl,48
    mov [rsi+(.Lux_arity-.Lprogram_template)],cl
    # RAX = function offset, RDX = text size, RSI = start of image.
    jmp .Lprogram_finish
