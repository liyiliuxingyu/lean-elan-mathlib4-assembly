# SPDX-License-Identifier: Apache-2.0
# Paired byte/instruction patterns for the two target ABIs. The single
# 568-byte frame has space for 64 output slots, including Windows shadow
# space, six saved input registers and the result across cold calls.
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
.ifdef MIXED_CALL
.set input_max,32
.else
.set input_max,64
.endif
.rept input_max-\nregs
    incoming \dest,%inoff
    .set inoff,inoff+8
.endr
.ifdef MIXED_CALL
.set inoff,256
.rept 32
    incoming \dest,%inoff
    .set inoff,inoff+8
.endr
.endif
.noaltmacro
    .long 0
.endm
.macro outgoing displacement
    .short 992f-991f,993f-992f
991:mov [rsp+\displacement], rax
992:.ascii "    mov QWORD PTR [rsp+\displacement], rax\n"
993:
.endm
.macro outgoing_table start, count
.altmacro
.set outoff,\start
.rept \count
    outgoing %outoff
    .set outoff,outoff+8
.endr
.noaltmacro
    .long 0
.endm
.Lwin0: incoming_table rcx,4,608
.Lwin1: incoming_table rdx,4,608
.Lwin2: incoming_table r8,4,608
.Lwin3: incoming_table r9,4,608
.Lwin4: incoming_table rax,4,608
.Lsys0: incoming_table rdi,6,576
.Lsys1: incoming_table rsi,6,576
.Lsys2: incoming_table rdx,6,576
.Lsys3: incoming_table rcx,6,576
.Lsys4: incoming_table r8,6,576
.Lsys5: incoming_table r9,6,576
.Lsys6: incoming_table rax,6,576
.Lwinsp:outgoing_table 32,60
.Lsyssp:outgoing_table 0,58
.ifdef MIXED_CALL
.Lscratch:outgoing_table 256,32
.endif
.Ltables:
    .long .Lwin0-.Ltables,.Lwin1-.Ltables,.Lwin2-.Ltables,.Lwin3-.Ltables
    .long .Lwin4-.Ltables,0,0,0
    .long .Lsys0-.Ltables,.Lsys1-.Ltables,.Lsys2-.Ltables,.Lsys3-.Ltables
    .long .Lsys4-.Ltables,.Lsys5-.Ltables,.Lsys6-.Ltables,0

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
.Lspill:
    .short 992f-991f,993f-992f
991:mov [rsp+560], rax
992:.ascii "    mov QWORD PTR [rsp+560], rax\n"
993:.long 0
.Lreload:
    .short 992f-991f,993f-992f
991:mov rax, [rsp+560]
992:.ascii "    mov rax, QWORD PTR [rsp+560]\n"
993:.long 0
.Ldone_ops:
    .short 992f-991f,993f-992f
991:add rsp, FRAME
    ret
992:.ascii "    add rsp, 568\n    ret\n"
993:.long 0

# When the single-threaded fast path cannot drop the input and m_rc
# is nonzero, retain the external call to the actual Lean runtime.
.macro release arg, low, heap
    .short 992f-991f,993f-992f
991:
.if !\heap
    test \low, 1
    jnz 2f
.endif
    mov eax, [\arg]
    cmp eax, 1
    jle 1f
    sub DWORD PTR [\arg], 1
    jmp 2f
1:  test eax, eax
    jz 2f
    .byte 0xe8
    .long 0
2:
992:
.if !\heap
    .ascii "    test \low, 1\n    jnz 2f\n"
.endif
    .ascii "    mov eax, DWORD PTR [\arg]\n    cmp eax, 1\n    jle 1f\n"
    .ascii "    sub DWORD PTR [\arg], 1\n    jmp 2f\n"
    .ascii "1:  test eax, eax\n    jz 2f\n    call lean_dec_ref_cold\n2:\n"
993:
.endm
.Lwindrop:
    release rcx,cl,0
    release rcx,cl,1
    .long 0
.Lsysdrop:
    release rdi,dil,0
    release rdi,dil,1
    .long 0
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
# EBX is an outgoing parameter number. EBP is its stack index or
# negative for a register. Each table entry selects one incoming slot.
.Lload_set:
    mov eax, ebx
    mov ebp, ebx
    mov ecx, 4
    cmp dword ptr [rip+target], 0
    je 1f
    mov ecx, 6
1:  sub ebp, ecx
    cmovns eax, ecx
    mov edx, [rip+target]
    lea eax, [rax+rdx*8]
    lea r8, [rip+.Ltables]
    movsxd rax, dword ptr [r8+rax*4]
    add r8, rax
    ret
.Lstore_set:
    lea r8, [rip+.Lwinsp]
    cmp dword ptr [rip+target], 0
    je 1f
    lea r8, [rip+.Lsyssp]
1:  ret
.Ldrop_arg:
    lea r8, [rip+.Lwin0]
    cmp dword ptr [rip+target], 0
    je 1f
    lea r8, [rip+.Lsys0]
1:  ret
.Ldrop_set:
    lea r8, [rip+.Lwindrop]
    cmp dword ptr [rip+target], 0
    je 1f
    lea r8, [rip+.Lsysdrop]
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

# Code length is bounded by 64 argument moves/pairs and 64 release
# blocks. RCX, RDX, RSI and R8 are scratch throughout the encoders.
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
.ifdef APPLY_CALL
    call .Lemit_actions
.else
.ifdef MIXED_CALL
    call .Lemit_early
.endif
    xor ebx, ebx
.Larguments:
    cmp ebx, [rip+nout]
    jae .Ldispatch
    call .Lload_set
    lea rdx, [rip+slots]
    movzx eax, byte ptr [rdx+rbx]
    call .Lemit_op
    test ebp, ebp
    js 1f
    call .Lstore_set
    mov eax, ebp
    call .Lemit_op
1:  inc ebx
    jmp .Larguments
.Ldispatch:
    append .Linvoke
    append callee
    mov al, 10
    stosb
    mov byte ptr [r12], 0xe8
    mov dword ptr [r12+1], 0
    add r12, 5
    lea rax, [rip+code+4]
    mov rdx, r12
    sub rdx, rax
.ifdef MIXED_CALL
    lea rax, [rip+fixups]
    mov ecx, [rip+ncold]
    mov [rax+rcx*4], edx
    cmp dword ptr [rip+npost], 0
.else
    mov [rip+fixups], edx
    cmp dword ptr [rip+ndrops], 0
.endif
    je .Lepilogue
    lea r8, [rip+.Lspill]
    xor eax, eax
    call .Lemit_op
    xor ebx, ebx
.Lrelease:
    call .Ldrop_arg
    lea rdx, [rip+drops]
    movzx ebp, byte ptr [rdx+rbx]
    mov eax, ebp
.ifdef MIXED_CALL
    and eax, 31
    call .Lemit_op
    call .Ldrop_set
    mov eax, ebp
    shr eax, 5
.else
    and eax, 63
    call .Lemit_op
    call .Ldrop_set
    mov eax, ebp
    shr eax, 6
.endif
    call .Lemit_op
    lea rax, [rip+code+4]
    mov rdx, r12
    sub rdx, rax
    lea rax, [rip+fixups+4]
.ifdef MIXED_CALL
    mov ecx, [rip+ncold]
    add ecx, ebx
    mov [rax+rcx*4], edx
    inc ebx
    cmp ebx, [rip+npost]
.else
    mov [rax+rbx*4], edx
    inc ebx
    cmp ebx, [rip+ndrops]
.endif
    jb .Lrelease
    lea r8, [rip+.Lreload]
    xor eax, eax
    call .Lemit_op
.Lepilogue:
.ifdef MIXED_CALL
    mov eax, [rip+value_box]
    test eax, eax
    jz 3f
    dec eax
    lea r8, [rip+.Lto_object]
    call .Lemit_op
3:
.endif
.endif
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
.ifdef APPLY_CALL
    jmp .Lread_actions
.else
.ifdef MIXED_CALL
    call .Lread_pre
.endif
    xor ebx, ebx
.Larg_in:
    call .Lload_set
    call .Lfind_op
    cmp eax, -1
    je .Lcall_in
    call .Ladd_arg
    test ebp, ebp
    js 1f
    call .Lstore_set
    call .Lfind_op
    cmp eax, ebp
    jne .Linvalid
1:  inc ebx
    jmp .Larg_in
.Lcall_in:
    cmp dword ptr [rip+is_text], 0
    je 1f
    expect .Linvoke
    call .Lcallee
    cmp byte ptr [rsi], 10
    jne .Linvalid
    inc rsi
    jmp 2f
1:  cmp byte ptr [rsi], 0xe8
    jne .Linvalid
    add rsi, 5
2:  lea r8, [rip+.Lspill]
    call .Lfind_op
    cmp eax, -1
    je .Lend_in
.Ldrop_in:
    call .Ldrop_arg
    call .Lfind_op
    cmp eax, -1
    je .Lreload_in
    mov ebx, eax
    call .Ldrop_set
    call .Lfind_op
    cmp eax, 1
    ja .Linvalid
.ifdef MIXED_CALL
    cmp ebx, 32
    jae .Linvalid
    shl eax, 5
    or eax, ebx
.else
    shl eax, 6
    or eax, ebx
.endif
    call .Ladd_drop
    jmp .Ldrop_in
.Lreload_in:
.ifdef MIXED_CALL
    cmp dword ptr [rip+npost], 0
    je .Linvalid
.else
    cmp dword ptr [rip+ndrops], 0
    je .Linvalid
.endif
    lea r8, [rip+.Lreload]
    call .Lfind_op
    test eax, eax
    jne .Linvalid
.Lend_in:
.ifdef MIXED_CALL
    lea r8, [rip+.Lto_object]
    call .Lfind_op
    inc eax
    mov [rip+value_box], eax
.endif
    lea r8, [rip+.Ldone_ops]
    call .Lfind_op
    test eax, eax
    jne .Linvalid
    ret
.endif
