# SPDX-License-Identifier: Apache-2.0
# Compare a constructor field domain with a serialized copy under one
# (minor premise) or two (rule lambda) fresh binders. Do not trust cached
# loose-variable ranges, hash words, or identical pointers to open terms.
# RDI and RSI are source addresses in one module. EDX is the cutoff, ECX
# the extra binders, R8D the remaining depth. The ordinary reifier still
# verifies the constructor domains before an eliminator can be used.
.macro er_pair size,tag
    cmp word ptr [r12+4],\size
    jne .Lesh_bad
    cmp word ptr [r12+6],\tag
    jne .Lesh_bad
    mov rdi,r14
    mov rsi,[rsp]
    mov edx,\size
    call mathlib_olean_object
    test rax,rax
    jz .Lesh_bad
    mov r12,rax
    mov rdi,r14
    mov rsi,[rsp+8]
    mov edx,\size
    call mathlib_olean_object
    test rax,rax
    jz .Lesh_bad
    mov r13,rax
.endm
.macro er_child off,extra=0
    mov rdi,[r12+\off]
    mov rsi,[r13+\off]
    mov edx,[rsp+16]
.if \extra
    inc edx
.endif
    mov ecx,[rsp+20]
    mov r8d,[rsp+24]
    call .Ler_shift
    test eax,eax
    jz .Lesh_bad
.endm
.Ler_shift:
    test r8d,r8d
    jz .Lesh_limit
    test r15d,r15d
    jz .Lesh_limit
    dec r15d
    dec r8d
    push r12
    push r13
    sub rsp,40
    mov [rsp],rdi
    mov [rsp+8],rsi
    mov [rsp+16],edx
    mov [rsp+20],ecx
    mov [rsp+24],r8d
    mov rsi,rdi
    mov rdi,r14
    mov edx,8
    call mathlib_olean_object
    test rax,rax
    jz .Lesh_bad
    mov r12,rax
    mov rdi,r14
    mov rsi,[rsp+8]
    mov edx,8
    call mathlib_olean_object
    test rax,rax
    jz .Lesh_bad
    mov edx,[r12+4]
    cmp [rax+4],edx
    jne .Lesh_bad
    shr edx,24
    test edx,edx
    je .Lesh_var
    cmp edx,5
    je .Lesh_app
    cmp edx,6
    je .Lesh_lambda
    cmp edx,7
    je .Lesh_pi
    cmp edx,8
    je .Lesh_let
    cmp edx,10
    je .Lesh_meta
    cmp edx,11
    je .Lesh_proj
    cmp edx,3
    je .Lesh_closed
    cmp edx,4
    je .Lesh_closed
    cmp edx,9
    jne .Lesh_bad
.Lesh_closed:
    # A sort, constant or literal has no expression binders. Insist on
    # the identical interned object, including its universe arguments.
    mov rcx,[rsp]
    cmp rcx,[rsp+8]
    jne .Lesh_bad
    jmp .Lesh_ok
.Lesh_var:
    er_pair 24,0x0001
    mov rax,[r12+8]
    test al,1
    jz .Lesh_bad
    cmp rax,0x1fffff
    jae .Lesh_bad
    shr rax,1
    cmp eax,[rsp+16]
    jb 1f
    add eax,[rsp+20]
1:
    lea rax,[rax*2+1]
    cmp [r13+8],rax
    jne .Lesh_bad
    jmp .Lesh_ok
.Lesh_app:
    er_pair 32,0x0502
    er_child 8
    er_child 16
    jmp .Lesh_ok
.Lesh_meta:
    er_pair 32,0x0a02
    mov rax,[r12+8]
    cmp [r13+8],rax
    jne .Lesh_bad
    er_child 16
    jmp .Lesh_ok
.Lesh_proj:
    er_pair 40,0x0b03
    mov rax,[r12+8]
    cmp [r13+8],rax
    jne .Lesh_bad
    mov rax,[r12+16]
    cmp [r13+16],rax
    jne .Lesh_bad
    er_child 24
    jmp .Lesh_ok
.Lesh_lambda:
    er_pair 41,0x0603
    jmp .Lesh_binder
.Lesh_pi:
    er_pair 41,0x0703
.Lesh_binder:
    mov al,[r12+40]
    cmp [r13+40],al
    jne .Lesh_bad
    er_child 16
    er_child 24,1
    jmp .Lesh_ok
.Lesh_let:
    er_pair 49,0x0804
    mov al,[r12+48]
    cmp [r13+48],al
    jne .Lesh_bad
    er_child 16
    er_child 24
    er_child 32,1
.Lesh_ok:
    mov eax,1
    jmp .Lesh_done
.Lesh_bad:
    xor eax,eax
.Lesh_done:
    add rsp,40
    pop r13
    pop r12
    ret
.Lesh_limit:
    xor eax,eax
    ret
