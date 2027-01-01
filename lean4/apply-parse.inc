# SPDX-License-Identifier: Apache-2.0
# Actions use slot numbers 0..31 for input parameters and 32..63 for
# computed values in statement order. The C and instruction readers share
# the same liveness checks, including holds on projected fields.
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.Lkw_get: .asciz "lean_ctor_get"
.Lkw_box: .asciz "lean_box"
.Lkw_inc: .asciz "lean_inc"
.Lkw_iref: .asciz "lean_inc_ref"
.Lkw_dec: .asciz "lean_dec"
.Lkw_dref: .asciz "lean_dec_ref"
.Lruntime:
    .asciz "lean_dec_ref_cold"
    .zero 20-(.-.Lruntime)
.macro runtime_name n
991:.asciz "lean_apply_\n"
    .zero 20-(.-991b)
.endm
.altmacro
.set number,1
.rept MAX_ARITY
    runtime_name %number
    .set number,number+1
.endr
.noaltmacro
.text
.Ltype:
    kw obj
    punct 42
    xor eax, eax
    ret
.Ltyped_name:
    jmp .Ldeclare
.Lbegin:
    lea rdi, [rip+refs]
    mov eax, 0x01010101
    mov ecx, 8
    rep stosd
.Lnew_action:
    mov eax, [rip+nactions]
    cmp eax, MAX_OPS
    jae .Linvalid
    shl eax, 5
    lea r14, [rip+actions]
    add r14, rax
    ret

# An unretained field borrows from its parent. Each edge points to an
# earlier slot. A scalar can be reused but cannot serve as a closure.
.Lreadable:
    cmp eax, 32
    jb 1f
    lea ecx, [rax-32]
    cmp ecx, [rip+nvalues]
    jae .Linvalid
1:  lea r8, [rip+refs]
    lea r9, [rip+owner]
    lea r10, [rip+boxed]
    mov ecx, eax
2:  cmp byte ptr [r10+rcx], 0
    jne 3f
    cmp byte ptr [r8+rcx], 0
    jne 3f
    movzx ecx, byte ptr [r9+rcx]
    dec ecx
    cmp ecx, 64
    jae .Linvalid
    jmp 2b
3:  ret
.Lheap:
    call .Lreadable
    cmp byte ptr [r10+rax], 0
    jne .Linvalid
    ret
.Lconsume:
    call .Lreadable
    cmp byte ptr [r10+rax], 0
    jne 1f
    sub byte ptr [r8+rax], 1
    jc .Linvalid
1:  ret
.Laccept:
    inc dword ptr [rip+nactions]
    movzx edx, byte ptr [r14]
    cmp edx, OP_APPLY
    je .Laccept_call
    movzx eax, byte ptr [r14+1]
    cmp edx, OP_BOX
    je .Lnew_value
    cmp edx, OP_GET
    je .Laccept_get
    cmp edx, OP_RET
    je .Laccept_ret
    test dl, 1
    jnz 1f
    call .Lheap
1:  cmp edx, OP_DEC
    jae .Lconsume
    call .Lreadable
    inc byte ptr [r8+rax]
    ret
.Laccept_get:
    call .Lheap
    cmp byte ptr [r14+2], 255
    je .Linvalid
    jmp .Lnew_value
.Laccept_ret:
    cmp dword ptr [rip+napplies], 0
    je .Linvalid
    jmp .Lconsume
.Laccept_call:
    movzx r11d, byte ptr [r14+3]
    cmp r11d, 2
    jb .Linvalid
    cmp r11d, MAX_ARITY+1
    ja .Linvalid
    add [rip+nmoves], r11d
    cmp dword ptr [rip+nmoves], MAX_MOVES
    ja .Linvalid
    movzx eax, byte ptr [r14+4]
    call .Lheap
    xor edx, edx
1:  movzx eax, byte ptr [r14+rdx+4]
    call .Lconsume
    inc edx
    cmp edx, r11d
    jb 1b
    inc dword ptr [rip+napplies]
.Lnew_value:
    mov eax, [rip+nvalues]
    cmp eax, 32
    jae .Linvalid
    add eax, 32
    inc dword ptr [rip+nvalues]
    cmp byte ptr [r14], OP_BOX
    jne 1f
    lea rdx, [rip+boxed]
    mov byte ptr [rdx+rax], 1
    ret
1:  cmp byte ptr [r14], OP_GET
    jne 2f
    lea rdx, [rip+owner]
    mov cl, [r14+1]
    inc cl
    mov [rdx+rax], cl
    ret
2:  lea rdx, [rip+refs]
    mov byte ptr [rdx+rax], 1
    ret

.Luse:
    call .Lvariable
    cmp eax, [rip+nargs]
    jb 1f
    cmp eax, [rip+nvars]
    jae .Linvalid
    lea rdx, [rip+bindings]
    movzx eax, byte ptr [rdx+rax]
    test eax, eax
    jz .Linvalid
1:  ret
.Lbox_value:
    punct 40
    call .Lskip
    call .Ldecimal
    cmp eax, 255
    ja .Linvalid
    mov byte ptr [r14], OP_BOX
    mov [r14+1], al
    punct 41
    jmp .Laccept
.Lbody_items:
    call .Lbegin
.Ldecl:
    lea rdi, [rip+.Lkw_obj]
    call .Lkeyword
    jz .Lstmt
    punct 42
    call .Ldeclare
    mov eax, [rip+nvars]
    sub eax, [rip+nargs]
    cmp eax, 32
    ja .Linvalid
    punct 59
    jmp .Ldecl
.macro ref_stmt label, kind
    lea rdi, [rip+.Lkw_\label]
    call .Lkeyword
    jz 1f
    mov byte ptr [r14], \kind
    jmp .Lchange_rc
1:
.endm
.Lstmt:
    call .Lnew_action
    lea rdi, [rip+.Lkw_ret]
    call .Lkeyword
    jnz .Lreturn
    ref_stmt inc, OP_INC
    ref_stmt iref, OP_INCREF
    ref_stmt dec, OP_DEC
    ref_stmt dref, OP_DECREF
    call .Lvariable
    cmp eax, [rip+nargs]
    jb .Linvalid
    cmp eax, [rip+nvars]
    jae .Linvalid
    lea rdx, [rip+bindings]
    cmp byte ptr [rdx+rax], 0
    jne .Linvalid
    mov r12d, eax
    punct 61
    lea rdi, [rip+.Lkw_get]
    call .Lkeyword
    jnz .Lget
    lea rdi, [rip+.Lkw_box]
    call .Lkeyword
    jz .Lclosure
    call .Lbox_value
    jmp .Lsave_value
.Lchange_rc:
    punct 40
    call .Luse
    mov [r14+1], al
    punct 41
    punct 59
    call .Laccept
    jmp .Lstmt
.Lget:
    mov byte ptr [r14], OP_GET
    punct 40
    call .Luse
    mov [r14+1], al
    punct 44
    call .Lskip
    call .Ldecimal
    cmp eax, 254
    ja .Linvalid
    mov [r14+2], al
    punct 41
    jmp .Lassign
.Lclosure:
    mov ebp, 1
1:  imul edx, ebp, 20
    lea rdi, [rip+.Lruntime]
    add rdi, rdx
    call .Lkeyword
    jnz 2f
    inc ebp
    cmp ebp, MAX_ARITY
    jbe 1b
    jmp .Linvalid
2:  inc ebp
    punct 40
    xor ebx, ebx
.Loperand:
    lea rdi, [rip+.Lkw_box]
    call .Lkeyword
    jz 1f
    call .Lbox_value
    push rax
    call .Lnew_action
    pop rax
    jmp 2f
1:  call .Luse
2:  lea rdx, [rip+pending]
    mov [rdx+rbx], al
    inc ebx
    cmp ebx, ebp
    je 3f
    punct 44
    jmp .Loperand
3:  punct 41
    mov byte ptr [r14], OP_APPLY
    mov [r14+3], bl
    push rsi
    lea rsi, [rip+pending]
    lea rdi, [r14+4]
    mov ecx, ebx
    rep movsb
    pop rsi
.Lassign:
    call .Laccept
.Lsave_value:
    lea rdx, [rip+bindings]
    mov [rdx+r12], al
    punct 59
    jmp .Lstmt
.Lreturn:
    call .Luse
    mov byte ptr [r14], OP_RET
    mov [r14+1], al
    call .Laccept
    mov eax, [rip+nargs]
    lea rdx, [rip+bindings]
1:  cmp eax, [rip+nvars]
    je 2f
    cmp byte ptr [rdx+rax], 0
    je .Linvalid
    inc eax
    jmp 1b
2:  punct 59
    punct 125
    punct 125
    call .Lskip
    cmp rsi, r13
    jne .Linvalid
    ret
