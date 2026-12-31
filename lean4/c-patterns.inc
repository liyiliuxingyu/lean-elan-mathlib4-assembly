# SPDX-License-Identifier: Apache-2.0
# Matched x86 instructions and canonical GNU text. The frame reserves
# 64 outgoing slots, six register spill slots and one saved result.
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.macro incoming dest, displacement
    .short 992f-991f,993f-992f
991:mov \dest, [rsp+\displacement]
992:.ascii "    mov \dest, QWORD PTR [rsp+\displacement]\n"
993:
.endm
.macro incoming_table dest, nregs, base
.altmacro
.set inoff,512
.rept \nregs
    incoming \dest,%inoff
    .set inoff,inoff+8
.endr
.set inoff,\base
.rept 64-\nregs
    incoming \dest,%inoff
    .set inoff,inoff+8
.endr
.noaltmacro
    .long 0
.endm
.macro prologue unix
    .short 992f-991f,993f-992f
991:sub rsp, FRAME
.if \unix
    mov [rsp+512], rdi
    mov [rsp+520], rsi
    mov [rsp+528], rdx
    mov [rsp+536], rcx
    mov [rsp+544], r8
    mov [rsp+552], r9
.else
    mov [rsp+512], rcx
    mov [rsp+520], rdx
    mov [rsp+528], r8
    mov [rsp+536], r9
.endif
992:.ascii "    sub rsp, 568\n"
.if \unix
    .ascii "    mov QWORD PTR [rsp+512], rdi\n    mov QWORD PTR [rsp+520], rsi\n"
    .ascii "    mov QWORD PTR [rsp+528], rdx\n    mov QWORD PTR [rsp+536], rcx\n"
    .ascii "    mov QWORD PTR [rsp+544], r8\n    mov QWORD PTR [rsp+552], r9\n"
.else
    .ascii "    .seh_stackalloc 568\n    .seh_endprologue\n"
    .ascii "    mov QWORD PTR [rsp+512], rcx\n    mov QWORD PTR [rsp+520], rdx\n"
    .ascii "    mov QWORD PTR [rsp+528], r8\n    mov QWORD PTR [rsp+536], r9\n"
.endif
993:
.endm
.Lhead_ops:
    prologue 0
    prologue 1
    .long 0
.Ldone_ops:
    .short 992f-991f,993f-992f
991:add rsp, FRAME
    ret
992:.ascii "    add rsp, 568\n    ret\n"
993:.long 0

.Lprefix:   .asciz ".intel_syntax noprefix\n.text\n.p2align 4\n.globl "
.Lcoffdef:  .asciz "\n.def "
.Lcend:     .asciz "; .scl 2; .type 32; .endef\n.seh_proc "
.Lelfdef:   .asciz "\n.type "
.Leend:     .asciz ", @function\n"
.Lsehend:   .asciz ".seh_endproc\n"
.Lcolon:    .asciz ":\n"
.Linvoke:   .asciz "    call "
.Lsizefn:   .asciz ".size "
.Ldistance: .asciz ", .-"
.Lstack:    .asciz "\n.section .note.GNU-stack,\"\",@progbits\n"

.text
# Find entry number EAX, append machine bytes at R12, text at RDI.
.Lemit_op:
    movzx ecx, word ptr [r8]
    test ecx, ecx
    jz .Linvalid
    movzx edx, word ptr [r8+2]
    add r8, 4
    test eax, eax
    jz 1f
    add r8, rcx
    add r8, rdx
    dec eax
    jmp .Lemit_op
1:  mov rsi, r8
    xchg r12, rdi
    rep movsb
    xchg r12, rdi
    mov ecx, edx
    rep movsb
    ret

.macro append what
    lea rsi, [rip+\what]
    call .Lappend
.endm
.Lappend:
    lodsb
    test al, al
    jz 1f
    stosb
    jmp .Lappend
1:  ret

.Lgenerate:
    lea rdi, [rip+assembly]
    lea r12, [rip+code]
    append .Lprefix
    append symbol
    cmp dword ptr [rip+target], 0
    jne 1f
    append .Lcoffdef
    append symbol
    append .Lcend
    append symbol
    mov al, 10
    stosb
    jmp 2f
1:  append .Lelfdef
    append symbol
    append .Leend
2:  append symbol
    append .Lcolon
    lea r8, [rip+.Lhead_ops]
    mov eax, [rip+target]
    call .Lemit_op
    call .Lemit_body
.Lepilogue:
    lea r8, [rip+.Ldone_ops]
    xor eax, eax
    call .Lemit_op
    cmp dword ptr [rip+target], 0
    jne 1f
    append .Lsehend
    jmp 2f
1:  append .Lsizefn
    append symbol
    append .Ldistance
    append symbol
    append .Lstack
2:  lea rax, [rip+code]
    sub r12, rax
    mov [rip+code_size], r12d
    lea rax, [rip+assembly]
    sub rdi, rax
    mov [rip+text_size], edi
    ret

# Match actual bytes or actual mnemonics. No plan or C source is hidden
# in a comment or a special section of the object.
.Lfind_op:
    xor eax, eax
    mov r10, r13
    sub r10, rsi
    jbe .Linvalid
1:  movzx ecx, word ptr [r8]
    test ecx, ecx
    jz 4f
    movzx edx, word ptr [r8+2]
    lea rdi, [r8+4]
    lea r8, [rdi+rcx]
    add r8, rdx
    cmp dword ptr [rip+is_text], 0
    je 2f
    add rdi, rcx
    mov ecx, edx
2:  cmp rcx, r10
    ja 3f
    mov r9, rsi
    repe cmpsb
    je 5f
    mov rsi, r9
3:  inc eax
    jmp 1b
4:  mov eax, -1
5:  ret

# Match a zero-terminated template without consuming input on mismatch.
.Lmatch_text:
    xor ecx, ecx
1:  mov al, [rdi+rcx]
    test al, al
    jz 2f
    cmp al, [rsi+rcx]
    jne 3f
    inc ecx
    jmp 1b
2:  add rsi, rcx
    cmp eax, eax
3:  ret
.macro expect label
    lea rdi, [rip+\label]
    call .Lmatch_text
    jne .Linvalid
.endm
.Ldecode_input:
    cmp eax, 5
    jne .Lbinary
    mov dword ptr [rip+is_text], 1
    expect .Lprefix
    call .Lsymbol
    lea rdi, [rip+.Lcoffdef]
    call .Lmatch_text
    jne 1f
    expect symbol
    expect .Lcend
    expect symbol
    cmp byte ptr [rsi], 10
    jne .Linvalid
    inc rsi
    jmp 2f
1:  mov dword ptr [rip+target], 1
    expect .Lelfdef
    expect symbol
    expect .Leend
2:  expect symbol
    expect .Lcolon
    jmp .Lhead_in
.Lbinary:
    call .Lread_object
.Lhead_in:
    lea r8, [rip+.Lhead_ops]
    call .Lfind_op
    cmp eax, [rip+target]
    jne .Linvalid
    call .Lread_body
.Lend_in:
    lea r8, [rip+.Ldone_ops]
    call .Lfind_op
    test eax, eax
    jne .Linvalid
    ret

# Render EAX as an unsigned decimal number.
.Lprint_number:
    mov ecx, 10
    xor r8d, r8d
1:  xor edx, edx
    div ecx
    add dl, '0'
    push rdx
    inc r8d
    test eax, eax
    jnz 1b
2:  pop rax
    stosb
    dec r8d
    jnz 2b
    ret

# R8 points to a length-prefixed list of encoding and text pairs.
.Lput_first:
    xor eax, eax
    jmp .Lemit_op
.Ltake_first:
    call .Lfind_op
    test eax, eax
    jne .Linvalid
    ret

# Immediates in this family always occupy four bytes.
.Limm32:
    mov [r12], eax
    add r12, 4
    call .Lprint_number
    mov al, 10
    stosb
    ret
.Lget_imm32:
    cmp dword ptr [rip+is_text], 0
    je 1f
    call .Ldecimal
    cmp byte ptr [rsi], 10
    jne .Linvalid
    inc rsi
    ret
1:  lea rax, [rsi+4]
    cmp rax, r13
    ja .Linvalid
    lodsd
    ret

# Caller has just emitted a four-byte PC-relative placeholder.
.Lfix_first:
    lea rax, [rip+code+4]
    mov rdx, r12
    sub rdx, rax
    mov [rip+fixups], edx
    ret
