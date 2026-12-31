# SPDX-License-Identifier: Apache-2.0
# One instruction vocabulary for encoding and decoding. Each entry has
# two u16 lengths followed by machine code and the corresponding GAS text.
# Both forms are assembled at build time by GNU as for x86-64.
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.macro regarg reg
    .short 992f-991f,993f-992f
991:mov rax, \reg
992:.ascii "    mov rax, \reg\n"
993:
.endm
.macro stkarg offset
    .short 992f-991f,993f-992f
991:mov rax, [rsp+\offset]
992:.ascii "    mov rax, QWORD PTR [rsp+\offset]\n"
993:
.endm
.macro ctorfield offset
    .short 992f-991f,993f-992f
991:mov rax, [rax+\offset]
992:.ascii "    mov rax, QWORD PTR [rax+\offset]\n"
993:
.endm
.Lwin_args:
    regarg rcx
    regarg rdx
    regarg r8
    regarg r9
.altmacro
.set pos,40
.rept 60
    stkarg %pos
    .set pos,pos+8
.endr
.noaltmacro
    .long 0
.Lunix_args:
    regarg rdi
    regarg rsi
    regarg rdx
    regarg rcx
    regarg r8
    regarg r9
.altmacro
.set pos,8
.rept 58
    stkarg %pos
    .set pos,pos+8
.endr
.noaltmacro
    .long 0
.Lprojection_ops:
.altmacro
.set pos,8
.rept 255
    ctorfield %pos
    .set pos,pos+8
.endr
.noaltmacro
    .long 0

# Lean 4.39 m_rc at offset 0. Positive is single-threaded. Zero and
# the sticky range are fixed. Other negative counts need an atomic
# decrement to retain the object. lean_inc skips low-bit immediates.
.macro finish retain
    .short 992f-991f,993f-992f
991:
.if \retain == 1
    test al, 1
    jnz 2f
.endif
.if \retain
    mov ecx, [rax]
    test ecx, ecx
    jle 1f
    add DWORD PTR [rax], 1
    ret
1:  cmp ecx, 0x90000000
    jbe 2f
    lock sub DWORD PTR [rax], 1
.endif
2:  ret
992:
.if \retain == 1
    .ascii "    test al, 1\n    jnz 2f\n"
.endif
.if \retain
    .ascii "    mov ecx, DWORD PTR [rax]\n    test ecx, ecx\n    jle 1f\n"
    .ascii "    add DWORD PTR [rax], 1\n    ret\n"
    .ascii "1:  cmp ecx, 0x90000000\n    jbe 2f\n    lock sub DWORD PTR [rax], 1\n2:\n"
.endif
    .ascii "    ret\n"
993:
.endm
.Lend_ops:
    finish 0
    finish 1
    finish 2
    .long 0
.Lprefix:   .asciz ".intel_syntax noprefix\n.text\n.p2align 4\n.globl "
.Lcoffdef:  .asciz "\n.def "
.Lcend:     .asciz "; .scl 2; .type 32; .endef\n"
.Lelfdef:   .asciz "\n.type "
.Leend:     .asciz ", @function\n"
.Lcolon:    .asciz ":\n"
.Limm:      .asciz "    mov eax, "
.Lsizefn:   .asciz ".size "
.Ldistance: .asciz ", .-"
.Lstack:    .asciz "\n.section .note.GNU-stack,\"\",@progbits\n"

.text
.Larg_ops:
    lea r8, [rip+.Lwin_args]
    cmp dword ptr [rip+target], 0
    je 1f
    lea r8, [rip+.Lunix_args]
1:  ret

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

.Lprint_number:
    xor ecx, ecx
    mov r8d, 10
1:  xor edx, edx
    div r8d
    add edx, 48
    push rdx
    inc ecx
    test eax, eax
    jnz 1b
2:  pop rax
    stosb
    loop 2b
    ret

# At most five copies of a 2047 byte name, 32 field loads of at most
# 7 code bytes, one argument load and one retain. All buffers are static.
.Lgenerate:
    lea rdi, [rip+assembly]
    lea r12, [rip+code]
    append .Lprefix
    append symbol
    cmp dword ptr [rip+target], 0
    jnz 1f
    append .Lcoffdef
    append symbol
    append .Lcend
    jmp 2f
1:  append .Lelfdef
    append symbol
    append .Leend
2:  append symbol
    append .Lcolon
    cmp dword ptr [rip+immediate], 0
    je .Lload
    mov byte ptr [r12], 0xb8
    mov eax, [rip+immediate]
    mov [r12+1], eax
    add r12, 5
    append .Limm
    mov eax, [rip+immediate]
    call .Lprint_number
    mov al, 10
    stosb
    jmp .Ltail
.Lload:
    call .Larg_ops
    mov eax, [rip+source_arg]
    call .Lemit_op
    xor ebx, ebx
1:  cmp ebx, [rip+chain]
    jae .Ltail
    lea r8, [rip+fields]
    mov eax, [r8+rbx*4]
    lea r8, [rip+.Lprojection_ops]
    call .Lemit_op
    inc ebx
    jmp 1b
.Ltail:
    lea r8, [rip+.Lend_ops]
    mov eax, [rip+incref]
    call .Lemit_op
    cmp dword ptr [rip+target], 0
    je 1f
    append .Lsizefn
    append symbol
    append .Ldistance
    append symbol
    append .Lstack
1:  lea rax, [rip+code]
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
    jmp 2f
1:  mov dword ptr [rip+target], 1
    expect .Lelfdef
    expect symbol
    expect .Leend
2:  expect symbol
    expect .Lcolon
    lea rdi, [rip+.Limm]
    call .Lmatch_text
    jne .Larg_in
    call .Ldecimal
    cmp byte ptr [rsi], 10
    jne .Linvalid
    inc rsi
    jmp .Lbox_in
.Lbinary:
    call .Lread_object
    cmp byte ptr [rsi], 0xb8
    jne .Larg_in
    mov eax, [rsi+1]
    add rsi, 5
.Lbox_in:
    test al, 1
    jz .Linvalid
    mov [rip+immediate], eax
    jmp .Lfinal_in
.Larg_in:
    call .Larg_ops
    call .Lfind_op
    cmp eax, ARG_MAXIMUM
    jae .Linvalid
    mov [rip+source_arg], eax
.Lfield_in:
    lea r8, [rip+.Lprojection_ops]
    call .Lfind_op
    cmp eax, -1
    je .Lfinal_in
    mov ecx, [rip+chain]
    cmp ecx, FIELD_MAXIMUM
    jae .Linvalid
    lea rdx, [rip+fields]
    mov [rdx+rcx*4], eax
    inc dword ptr [rip+chain]
    jmp .Lfield_in
.Lfinal_in:
    lea r8, [rip+.Lend_ops]
    call .Lfind_op
    cmp eax, 2
    ja .Linvalid
    mov [rip+incref], eax
    test eax, eax
    jnz 1f
    cmp dword ptr [rip+chain], 0
    jne .Linvalid
    ret
1:  cmp dword ptr [rip+immediate], 0
    jne .Linvalid
    ret
