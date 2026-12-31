# SPDX-License-Identifier: Apache-2.0
# Outgoing slots occupy [0,256), converted operands [256,512).
# Keep all conversions and early releases in C statement order. In
# particular, read a heap scalar before releasing its original object.
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.macro unbox_small width
    .short 992f-991f,993f-992f
991:shr rax, 1
.if \width == 8
    movzx eax, al
.elseif \width == 16
    movzx eax, ax
.else
    mov eax, eax
.endif
992:.ascii "    shr rax, 1\n"
.if \width == 8
    .ascii "    movzx eax, al\n"
.elseif \width == 16
    .ascii "    movzx eax, ax\n"
.else
    .ascii "    mov eax, eax\n"
.endif
993:
.endm
.Lconvert:
    unbox_small 8
    unbox_small 16
    unbox_small 32
    .short 992f-991f,993f-992f
991:mov rax, [rax+8]
992:.ascii "    mov rax, QWORD PTR [rax+8]\n"
993:.long 0
.macro handoff arg
    .short 992f-991f,993f-992f
991:mov \arg, rax
992:.ascii "    mov \arg, rax\n"
993:
.endm
.Lhandoff:
    handoff rcx
    handoff rdi
    .long 0
.macro to_object width
    .short 992f-991f,993f-992f
991:
.if \width == 8
    movzx eax, al
.elseif \width == 16
    movzx eax, ax
.else
    mov eax, eax
.endif
    lea rax, [rax+rax+1]
992:
.if \width == 8
    .ascii "    movzx eax, al\n"
.elseif \width == 16
    .ascii "    movzx eax, ax\n"
.else
    .ascii "    mov eax, eax\n"
.endif
    .ascii "    lea rax, [rax+rax+1]\n"
993:
.endm
.Lto_object:
    to_object 8
    to_object 16
    to_object 32
    .long 0
.text
.Lraw_arg:
    lea r8, [rip+.Lwin4]
    cmp dword ptr [rip+target], 0
    je 1f
    lea r8, [rip+.Lsys6]
1:  ret
.Lemit_early:
    xor ebx, ebx
    xor r10d, r10d
    xor r11d, r11d
.Lemit_pre:
    cmp ebx, [rip+npre]
    jae .Lpre_done
    lea rdx, [rip+previous]
    movzx ebp, byte ptr [rdx+rbx]
    call .Lraw_arg
    mov eax, ebp
    and eax, 31
    call .Lemit_op
    shr ebp, 5
    cmp ebp, 5
    jae .Lemit_pre_drop
    lea r8, [rip+.Lconvert]
    lea eax, [rbp-1]
    call .Lemit_op
    lea r8, [rip+.Lscratch]
    mov eax, r11d
    call .Lemit_op
    inc r11d
    inc ebx
    jmp .Lemit_pre
.Lemit_pre_drop:
    lea r8, [rip+.Lhandoff]
    mov eax, [rip+target]
    call .Lemit_op
    call .Ldrop_set
    lea eax, [rbp-5]
    call .Lemit_op
    lea rax, [rip+code+4]
    mov rdx, r12
    sub rdx, rax
    lea rax, [rip+fixups]
    mov [rax+r10*4], edx
    inc r10d
    inc ebx
    jmp .Lemit_pre
.Lpre_done:
    ret
.Lread_pre:
    call .Lraw_arg
    call .Lfind_op
    cmp eax, -1
    je .Lpre_done
    cmp eax, 32
    jae .Linvalid
    mov ebp, eax
    lea r8, [rip+.Lconvert]
    call .Lfind_op
    cmp eax, -1
    je .Lread_pre_drop
    inc eax
    shl eax, 5
    or ebp, eax
    lea r8, [rip+.Lscratch]
    call .Lfind_op
    cmp eax, [rip+nconverted]
    jne .Linvalid
    mov eax, ebp
    call .Lpush_pre
    jmp .Lread_pre
.Lread_pre_drop:
    lea r8, [rip+.Lhandoff]
    call .Lfind_op
    cmp eax, [rip+target]
    jne .Linvalid
    call .Ldrop_set
    call .Lfind_op
    cmp eax, 1
    ja .Linvalid
    add eax, 5
    shl eax, 5
    or eax, ebp
    call .Lpush_pre
    jmp .Lread_pre
