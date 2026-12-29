# SPDX-License-Identifier: Apache-2.0
# An invocation-local cache for open terms of the numbered checker.
# Entry = prefix length, expression, inferred type, up to four domains.
# Never use a stack frame address as a key. A later binder could reuse it.
.ifndef KO_SLOTS
    .if KC_SLOTS
        .equ KO_SLOTS,32
    .else
        .equ KO_SLOTS,0
    .endif
.endif
.if (KO_SLOTS < 0) || (KO_SLOTS > 32) || (KO_SLOTS & (KO_SLOTS - 1))
    .error "KO_SLOTS must be zero or a power of two up to 32"
.endif
.if KO_SLOTS && !KC_SLOTS
    .error "KO_SLOTS requires KC_SLOTS"
.endif
.if KO_SLOTS
.equ KO_MAX,4
.equ KO_MASK,KC_TABLE+KC_BYTES
.equ KO_TABLE,KO_MASK+8
.equ KO_BYTES,16+KO_SLOTS*56
.else
.equ KO_BYTES,0
.endif
.equ KC_STRIDE,80+KC_FRAME+KO_BYTES
.if KC_STRIDE >= 4096
    .error "checker bank larger than stack probe"
.endif
.if KO_SLOTS

# RDI is the borrowed expression, RSI the local context. RDX is the
# nonzero loose variable range. ECX is the low part of the Expr hash.
.Lko_probe:
    cmp rdx,KO_MAX
    ja .Linfer_plain
    and ecx,KO_SLOTS-1
    mov r11,rbp
# Keep RDI, RSI and the original loose range intact across probes.
# A different binder chain can occupy another way for the same Expr.
.Lko_way:
    bt [r11+KO_MASK],rcx
    jnc .Lko_miss
    imul r8,rcx,56
    lea r8,[r11+r8+KO_TABLE]
    cmp [r8+8],rdi
    je .Lko_domain
.Lko_other:
    add r11,KC_STRIDE
    lea rax,[rbp+KC_WAYS*KC_STRIDE]
    cmp r11,rax
    jb .Lko_way
    jmp .Linfer_plain
.Lko_domain:
    mov r9,rsi
    xor eax,eax
.Lko_match:
    test r9,r9
    jz .Lko_other
    mov r10,[r9+8]
    cmp r10,[r8+rax*8+24]
    jne .Lko_other
    mov r9,[r9]
    inc eax
    cmp eax,[r8]
    jb .Lko_match
    mov rdi,[r8+16]
    jmp .Lretain_expr

# Follow every referenced variable back to a closed telescope. The domain
# at index i lives outside the first i+1 binders. If it needs m variables,
# the key must cover at least i+1+m entries in the original context.
.Lko_miss:
    mov r8,rsi
    xor r9d,r9d
.Lko_prefix:
    test r8,r8
    jz .Linfer_plain
    mov r10,[r8+8]
    movzx eax,byte ptr [r10+6]
    mov rax,[r10+rax*8+8]
    shr rax,44
    inc r9d
    add eax,r9d
    cmp eax,KO_MAX
    ja .Linfer_plain
    cmp edx,eax
    cmovb edx,eax
    mov r8,[r8]
    cmp r9d,edx
    jb .Lko_prefix
    sub rsp,40
    mov [rsp],rdi
    mov [rsp+8],rsi
    mov [rsp+16],rdx
    mov [rsp+24],rcx
    mov [rsp+32],r11
    call .Linfer_plain
    test rax,rax
    jz .Lko_done
    movzx ecx,byte ptr [rax+6]
    mov rdx,[rax+rcx*8+8]
    shr rdx,44
    cmp rdx,[rsp+16]
    ja .Lko_done
    mov rcx,[rsp+24]
    mov r11,[rsp+32]
# An inner inference can have completed first. Retain only in a
# free way. An occupied way and all of its owned domains stay intact.
.Lko_claim:
    bts [r11+KO_MASK],rcx
    jnc .Lko_store
    add r11,KC_STRIDE
    lea rdx,[rbp+KC_WAYS*KC_STRIDE]
    cmp r11,rdx
    jb .Lko_claim
    jmp .Lko_done
.Lko_store:
    imul rcx,rcx,56
    lea rcx,[r11+rcx+KO_TABLE]
    mov rdi,[rsp]
    mov rsi,[rsp+8]
    mov rdx,[rsp+16]
    mov [rcx],rdx
    mov [rcx+8],rdi
    mov [rcx+16],rax
    xor r8d,r8d
.Lko_copy:
    mov r9,[rsi+8]
    mov [rcx+r8*8+24],r9
    mov rsi,[rsi]
    inc r8d
    cmp r8d,edx
    jb .Lko_copy
    mov [rsp],rcx
    mov [rsp+8],rax
    add edx,2
.Lko_keep:
    mov [rsp+16],rdx
    mov rdi,[rcx+rdx*8]
    call lean_inc
    mov rcx,[rsp]
    mov rdx,[rsp+16]
    dec edx
    jnz .Lko_keep
    mov rax,[rsp+8]
.Lko_done:
    add rsp,40
    ret

# Drop one owned reference for each expression, type and saved domain.
.Lko_clear:
    push rax
    sub rsp,16
.Lko_next:
    bsf rcx,[rbp+KO_MASK]
    jz .Lko_empty
    btr [rbp+KO_MASK],rcx
    imul rcx,rcx,56
    lea rcx,[rbp+rcx+KO_TABLE]
    mov [rsp],rcx
    mov rdx,[rcx]
    add edx,2
.Lko_dec:
    mov [rsp+8],rdx
    mov rdi,[rcx+rdx*8]
    call lean_dec
    mov rcx,[rsp]
    mov rdx,[rsp+8]
    dec edx
    jnz .Lko_dec
    jmp .Lko_next
.Lko_empty:
    add rsp,16
    pop rax
    ret
.endif
