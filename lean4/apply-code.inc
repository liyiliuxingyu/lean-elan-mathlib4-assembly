# SPDX-License-Identifier: Apache-2.0
# Each entry pairs real instructions with their canonical Intel spelling.
# The result of each producing action has its own stack slot across calls.
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.macro constant value
    .short 992f-991f,993f-992f
991:mov eax, \value
992:.ascii "    mov eax, \value\n"
993:
.endm
.macro field offset
    .short 992f-991f,993f-992f
991:mov rax, [rax+\offset]
992:.ascii "    mov rax, QWORD PTR [rax+\offset]\n"
993:
.endm
.altmacro
.Lboxes:
.set bn,1
.rept 256
    constant %bn
    .set bn,bn+2
.endr
    .long 0
.Lfields:
.set fd,8
.rept 255
    field %fd
    .set fd,fd+8
.endr
    .long 0
.noaltmacro
.macro bump heap
    .short 992f-991f,993f-992f
991:
.if !\heap
    test al, 1
    jnz 2f
.endif
    mov ecx, [rax]
    test ecx, ecx
    jle 1f
    add DWORD PTR [rax], 1
    jmp 2f
1:  cmp ecx, 0x90000000
    jbe 2f
    lock sub DWORD PTR [rax], 1
2:
992:
.if !\heap
    .ascii "    test al, 1\n    jnz 2f\n"
.endif
    .ascii "    mov ecx, DWORD PTR [rax]\n    test ecx, ecx\n    jle 1f\n"
    .ascii "    add DWORD PTR [rax], 1\n    jmp 2f\n1:  cmp ecx, 0x90000000\n"
    .ascii "    jbe 2f\n    lock sub DWORD PTR [rax], 1\n2:\n"
993:
.endm
.Lbumps:
    bump 0
    bump 1
    .long 0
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
.text
.Lraw_arg:
    lea r8, [rip+.Lwin4]
    cmp dword ptr [rip+target], 0
    je 1f
    lea r8, [rip+.Lsys6]
1:  ret
# EAX=0 for a cold drop or the actual arity for an application.
# The first occurrence sets the symbol index in both output formats.
.Lrecord:
    lea r8, [rip+link_ids]
    movzx edx, byte ptr [r8+rax]
    test edx, edx
    jnz 1f
    mov edx, [rip+nextern]
    lea r9, [rip+link_names]
    mov [r9+rdx], al
    inc dword ptr [rip+nextern]
    add edx, 2
    mov [r8+rax], dl
1:  mov ecx, [rip+nfix]
    lea rax, [rip+link_refs]
    mov [rax+rcx], dl
    lea rax, [rip+code+4]
    mov rdx, r12
    sub rdx, rax
    lea rax, [rip+fixups]
    mov [rax+rcx*4], edx
    inc dword ptr [rip+nfix]
    ret
.Lname_at:
    imul eax, eax, 20
    lea rsi, [rip+.Lruntime]
    add rsi, rax
    ret

# At most 80 moves (16 bytes each) and 48 action bodies (48 bytes
# each), with less than 100 bytes of prologue and epilogue combined.
.Lemit_actions:
    lea r14, [rip+actions]
    xor r11d, r11d
.Lemit_stmt:
    movzx ebp, byte ptr [r14]
    cmp ebp, OP_APPLY
    je .Lemit_call
    cmp ebp, OP_BOX
    jne 1f
    lea r8, [rip+.Lboxes]
    movzx eax, byte ptr [r14+1]
    call .Lemit_op
    jmp .Lsave
1:  call .Lraw_arg
    movzx eax, byte ptr [r14+1]
    call .Lemit_op
    cmp ebp, OP_RET
    je .Laction_done
    cmp ebp, OP_GET
    jne 2f
    lea r8, [rip+.Lfields]
    movzx eax, byte ptr [r14+2]
    call .Lemit_op
    jmp .Lsave
2:  cmp ebp, OP_DEC
    jae 3f
    lea r8, [rip+.Lbumps]
    lea eax, [rbp-OP_INC]
    call .Lemit_op
    jmp .Lemit_next
3:  lea r8, [rip+.Lhandoff]
    mov eax, [rip+target]
    call .Lemit_op
    call .Ldrop_set
    lea eax, [rbp-OP_DEC]
    call .Lemit_op
    xor eax, eax
    call .Lrecord
    jmp .Lemit_next
.Lemit_call:
    xor ebx, ebx
1:  call .Lload_set
    movzx eax, byte ptr [r14+rbx+4]
    call .Lemit_op
    test ebp, ebp
    js 2f
    call .Lstore_set
    mov eax, ebp
    call .Lemit_op
2:  inc ebx
    cmp bl, [r14+3]
    jb 1b
    append .Linvoke
    lea eax, [rbx-1]
    call .Lname_at
    call .Lappend
    mov al, 10
    stosb
    mov byte ptr [r12], 0xe8
    mov dword ptr [r12+1], 0
    add r12, 5
    lea eax, [rbx-1]
    call .Lrecord
.Lsave:
    lea r8, [rip+.Lscratch]
    mov eax, r11d
    call .Lemit_op
    inc r11d
.Lemit_next:
    add r14, 32
    jmp .Lemit_stmt
.Laction_done:
    ret

# Recover from the actual operands. Outgoing slot count determines
# the exact lean_apply_N symbol, checked when the object is rebuilt.
.Lread_actions:
    call .Lbegin
.Lread_stmt:
    call .Lnew_action
    lea r8, [rip+.Lboxes]
    call .Lfind_op
    cmp eax, -1
    je 1f
    mov byte ptr [r14], OP_BOX
    mov [r14+1], al
    jmp .Lread_store
1:  call .Lraw_arg
    call .Lfind_op
    cmp eax, -1
    je .Lread_call
    mov [r14+1], al
    lea r8, [rip+.Lfields]
    call .Lfind_op
    cmp eax, -1
    je 2f
    mov byte ptr [r14], OP_GET
    mov [r14+2], al
    jmp .Lread_store
2:  lea r8, [rip+.Lbumps]
    call .Lfind_op
    cmp eax, -1
    je 3f
    add eax, OP_INC
    mov [r14], al
    jmp .Lread_accept
3:  lea r8, [rip+.Lhandoff]
    call .Lfind_op
    cmp eax, -1
    je .Lread_done
    cmp eax, [rip+target]
    jne .Linvalid
    call .Ldrop_set
    call .Lfind_op
    cmp eax, 1
    ja .Linvalid
    add eax, OP_DEC
    mov [r14], al
    jmp .Lread_accept
.Lread_call:
    xor ebx, ebx
1:  call .Lload_set
    call .Lfind_op
    cmp eax, -1
    je 3f
    cmp ebx, MAX_ARITY+1
    jae .Linvalid
    mov [r14+rbx+4], al
    test ebp, ebp
    js 2f
    call .Lstore_set
    call .Lfind_op
    cmp eax, ebp
    jne .Linvalid
2:  inc ebx
    jmp 1b
3:  cmp ebx, 2
    jb .Linvalid
    mov byte ptr [r14], OP_APPLY
    mov [r14+3], bl
    cmp dword ptr [rip+is_text], 0
    je 4f
    expect .Linvoke
    lea eax, [rbx-1]
    imul eax, eax, 20
    lea rdi, [rip+.Lruntime]
    add rdi, rax
    call .Lmatch_text
    jne .Linvalid
    cmp byte ptr [rsi], 10
    jne .Linvalid
    inc rsi
    jmp .Lread_store
4:  cmp byte ptr [rsi], 0xe8
    jne .Linvalid
    cmp dword ptr [rsi+1], 0
    jne .Linvalid
    add rsi, 5
.Lread_store:
    lea r8, [rip+.Lscratch]
    call .Lfind_op
    cmp eax, [rip+nvalues]
    jne .Linvalid
.Lread_accept:
    call .Laccept
    jmp .Lread_stmt
.Lread_done:
    mov byte ptr [r14], OP_RET
    call .Laccept
    lea r8, [rip+.Ldone_ops]
    call .Lfind_op
    test eax, eax
    jne .Linvalid
    ret
