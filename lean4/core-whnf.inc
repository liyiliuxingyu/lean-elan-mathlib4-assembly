# SPDX-License-Identifier: Apache-2.0
# A separate memo of successful weak-head reductions. Only for closed
# applications in the numbered checker. Slots retain both key and result.
# The WHNF masks follow the inference banks. RBP is 24 bytes above
# the stack pointer at the start of a check. All references are local.
.ifndef KW_SLOTS
    .if KC_SLOTS
        .equ KW_SLOTS,128
    .else
        .equ KW_SLOTS,0
    .endif
.endif
.if (KW_SLOTS < 0) || (KW_SLOTS > 128) || (KW_SLOTS & (KW_SLOTS - 1))
    .error "KW_SLOTS must be zero or a power of two up to 128"
.endif
.ifndef KW_WAYS
.equ KW_WAYS,8
.endif
.if (KW_WAYS < 1) || (KW_WAYS > 8)
    .error "KW_WAYS must be between one and eight"
.endif
.if KW_SLOTS
.equ KW_MASK,KC_STRIDE*KC_WAYS-24
.equ KW_TABLE,KW_MASK+16
.equ KW_STRIDE,16+16*KW_SLOTS
.equ KW_FRAME,KW_STRIDE*KW_WAYS
# check_expr has validated the header. RAX is the pointer field count.
.Lkw_probe:
    cmp byte ptr [rdi+7],5
    jne .Lwhnf_plain
    mov rcx,[rdi+rax*8+8]
    mov rdx,rcx
    shr rdx,44
    jnz .Lwhnf_plain
    and ecx,KW_SLOTS-1
    mov r11,rbp
    mov r8,rcx
    shl r8,4
.Lkw_way:
    bt [r11+KW_MASK],rcx
    jnc .Lkw_miss
    mov r9,[r11+r8+KW_TABLE]
    same_cache_key .Lkw_hit,.Lkw_sibling
.Lkw_sibling:
    add r11,KW_STRIDE
    lea rdx,[rbp+KW_FRAME]
    cmp r11,rdx
    jb .Lkw_way
    jmp .Lwhnf_plain
.Lkw_hit:
    mov rdi,[r11+r8+KW_TABLE+8]
    jmp .Lretain_expr

.Lkw_miss:
    sub rsp,24
    mov [rsp],rdi
    mov [rsp+8],rcx
    mov [rsp+16],r11
    call .Lwhnf_plain
    test rax,rax
    jz .Lkw_done
    movzx ecx,byte ptr [rax+6]
    mov rdx,[rax+rcx*8+8]
    shr rdx,44
    jnz .Lkw_done
    mov rcx,[rsp+8]
    # A nested reduction can claim the slot before the outer one.
    mov r11,[rsp+16]
.Lkw_claim:
    bts [r11+KW_MASK],rcx
    jnc .Lkw_save
    add r11,KW_STRIDE
    lea rdx,[rbp+KW_FRAME]
    cmp r11,rdx
    jb .Lkw_claim
    jmp .Lkw_done
.Lkw_save:
    mov rdi,[rsp]
    shl rcx,4
    mov [r11+rcx+KW_TABLE],rdi
    mov [r11+rcx+KW_TABLE+8],rax
    mov [rsp+16],rax
    call lean_inc
    mov rdi,[rsp+16]
    call lean_inc
    mov rax,[rsp+16]
.Lkw_done:
    add rsp,24
    ret

.Lkw_clear:
    push rax
    push rbx
    push rbp
    lea rbx,[rbp+KW_FRAME]
    sub rsp,16
.Lkw_loop:
    bsf rcx,[rbp+KW_MASK]
    jnz .Lkw_drop
    bsf rcx,[rbp+KW_MASK+8]
    jz .Lkw_empty
    add ecx,64
.Lkw_drop:
    btr [rbp+KW_MASK],rcx
    shl rcx,4
    mov rdi,[rbp+rcx+KW_TABLE]
    mov rax,[rbp+rcx+KW_TABLE+8]
    mov [rsp],rax
    call lean_dec
    mov rdi,[rsp]
    call lean_dec
    jmp .Lkw_loop
.Lkw_empty:
    add rbp,KW_STRIDE
    cmp rbp,rbx
    jb .Lkw_loop
    add rsp,16
    pop rbp
    pop rbx
    pop rax
    ret
.else
.equ KW_FRAME,0
.endif
