# SPDX-License-Identifier: Apache-2.0
# Borrow two validated levels. Preserve the cheap structural path even
# when the exact fallback would exceed its variable or traversal limits.
.Llevel_equiv:
    sub rsp,24
    mov [rsp],rdi
    mov [rsp+8],rsi
    call .Llevel_structural
    mov rdi,[rsp]
    mov rsi,[rsp+8]
    add rsp,24
    test eax,eax
    jnz .Lyes
    push rbx
    sub rsp,96
    mov rbx,rsp
    # 7 borrowed Names, number of names, positive mask, left, right, vector.
    mov qword ptr [rbx+56],0
    mov [rbx+64],rdi
    mov [rbx+72],rsi
.Lue_mask:
    mov rdi,[rbx+64]
    call .Lue_eval
    test eax,eax
    jz .Lue_done
    movdqu [rbx+80],xmm0
    mov rdi,[rbx+72]
    call .Lue_eval
    test eax,eax
    jz .Lue_done
    movdqu xmm1,[rbx+80]
    pcmpeqw xmm0,xmm1
    pmovmskb eax,xmm0
    cmp eax,65535
    jne .Lue_different
    mov ecx,[rbx+56]
    mov eax,1
    shl eax,cl
    inc dword ptr [rbx+60]
    cmp [rbx+60],eax
    jb .Lue_mask
    mov eax,1
    jmp .Lue_done
.Lue_different:
    xor eax,eax
.Lue_done:
    add rsp,96
    pop rbx
    ret

# Fix the zero/positive status of every parameter. Write a positive x as
# 1 + y. Every expression is now max(m, y1+c1, ..., y7+c7). Word 0 stores
# m, the exact minimum (all y=0). Word i is ci >= 1 or 0 for absence.
# Observe every child, even when imax returns zero, to collect all names
# on mask 0. An error returns EAX=0, never a guessed vector.
.Lue_eval:
    guard .Lno
    cmp rdi,1
    je .Lue_zero
    movzx eax,byte ptr [rdi+7]
    cmp eax,4
    je .Lue_parameter
    cmp eax,1
    je .Lue_succ
    sub eax,2
    cmp eax,1
    ja .Lno
    sub rsp,40
    mov [rsp],rdi
    mov rdi,[rdi+8]
    call .Lue_eval
    test eax,eax
    jz .Lue_pair_done
    movdqu [rsp+16],xmm0
    mov rdi,[rsp]
    mov rdi,[rdi+16]
    call .Lue_eval
    test eax,eax
    jz .Lue_pair_done
    mov rdi,[rsp]
    cmp byte ptr [rdi+7],2
    je .Lue_max
    pextrw ecx,xmm0,0
    test ecx,ecx                       # imax _ 0 = 0 on this entire mask
    jz .Lue_pair_done
.Lue_max:
    movdqu xmm1,[rsp+16]
    pmaxsw xmm0,xmm1
.Lue_pair_done:
    add rsp,40
    ret

.Lue_succ:
    sub rsp,8
    mov rdi,[rdi+8]
    call .Lue_eval
    add rsp,8
    test eax,eax
    jz .Lno
    # The 256 KiB stack guard allows at most 16384 nested successors
    # (16 bytes each), so signed words suffice for all offsets.
    pxor xmm2,xmm2
    movdqa xmm1,xmm0
    pcmpgtw xmm1,xmm2
    mov ecx,-1
    pinsrw xmm1,ecx,0                  # increment m even when m=0
    psubw xmm0,xmm1
    ret

.Lue_parameter:
    sub rsp,24
    mov rdi,[rdi+8]
    mov [rsp],rdi
    xor ecx,ecx
.Lue_find:
    cmp ecx,[rbx+56]
    je .Lue_add
    mov [rsp+8],ecx
    mov rdi,[rsp]
    mov rsi,[rbx+rcx*8]
    call lean_asm_name_eq_structural
    mov ecx,[rsp+8]
    test eax,eax
    jnz .Lue_found
    inc ecx
    jmp .Lue_find
.Lue_add:
    cmp ecx,7
    je .Lue_limit
    mov rdi,[rsp]
    mov [rbx+rcx*8],rdi
    inc dword ptr [rbx+56]
.Lue_found:
    bt dword ptr [rbx+60],ecx
    jnc .Lue_inactive
    pxor xmm0,xmm0
    movdqu [rsp],xmm0
    mov word ptr [rsp],1
    mov word ptr [rsp+rcx*2+2],1
    movdqu xmm0,[rsp]
    mov eax,1
    add rsp,24
    ret
.Lue_limit:
    add rsp,24
    jmp .Lno
.Lue_inactive:
    add rsp,24
.Lue_zero:
    pxor xmm0,xmm0
    mov eax,1
    ret
