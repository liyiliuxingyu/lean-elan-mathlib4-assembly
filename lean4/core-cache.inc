# SPDX-License-Identifier: Apache-2.0
# A bounded table belonging to one invocation of the numbered checker.
# The eligibility test below uses the loose-bvar range maintained by the
# native Expr constructors, just like the checker's existing closed macro.
# Both the checked input and the inferred type in this table must be
# closed. Open terms have their own smaller table in core-open.inc.
# Exact object identity or two identical immediate children of Expr.app.
.ifndef KC_SLOTS
.equ KC_SLOTS,128
.endif
.if (KC_SLOTS < 0) || (KC_SLOTS > 128) || (KC_SLOTS & (KC_SLOTS - 1))
    .error "KC_SLOTS must be zero or a power of two up to 128"
.endif
.equ KC_BYTES,KC_SLOTS*16
.if KC_SLOTS
.equ KC_MASK,48
.if KC_SLOTS>64
.equ KC_TABLE,64
.else
.equ KC_TABLE,56
.endif
.endif
.if KC_SLOTS > 64
.equ KC_FRAME,KC_BYTES+16
.else
.equ KC_FRAME,KC_BYTES
.endif
# An occupied set in the first bank must not take the slot of a
# different hash prefix. Probe only its counterparts in later banks.
.ifndef KC_WAYS
.equ KC_WAYS,8
.endif
.if (KC_WAYS < 1) || (KC_WAYS > 8)
    .error "KC_WAYS must be between one and eight"
.endif
.include "lean4/core-open.inc"

# RDI is the validated query and R9 the retained key. Hashes only
# select a set. In numbered mode an immutable Expr.app is determined
# by its two child pointers. No recursive equality or name lookup.
.macro same_cache_key hit,miss
    cmp rdi,r9
    je \hit
    cmp byte ptr [rdi+7],5
    jne \miss
    cmp byte ptr [r9+7],5
    jne \miss
    mov r10,[rdi+8]
    cmp r10,[r9+8]
    jne \miss
    mov r10,[rdi+16]
    cmp r10,[r9+16]
    je \hit
.endm

.if KC_SLOTS

# On entry to the cleanup path, RAX is the result of the enclosing call.
# Each slot owns a reference to both the key and the previously derived type.
# Drop both before exposing the result to the caller.
.Lkc_clear:
    push rax
    sub rsp,16
.Lkc_next:
    bsf rax,[rbp+KC_MASK]
.if KC_SLOTS > 64
    jnz .Lkc_occupied
    bsf rax,[rbp+KC_MASK+8]
    jz .Lkc_empty
    add eax,64
.Lkc_occupied:
.else
    jz .Lkc_empty
.endif
    btr [rbp+KC_MASK],rax
    shl rax,4
    mov rdi,[rbp+rax+KC_TABLE]
    mov rdx,[rbp+rax+KC_TABLE+8]
    mov [rsp],rdx
    call lean_dec
    mov rdi,[rsp]
    call lean_dec
    jmp .Lkc_next
.Lkc_empty:
    add rsp,16
    pop rax
    ret

# One visit has already been charged and check_expr validated RDI.
# Skip variables, constants and sorts. Their ordinary paths are short.
.Lkc_probe:
    cmp byte ptr [rdi+7],5
    jb .Linfer_plain
    mov rcx,[rdi+rax*8+8]
    mov rdx,rcx
    shr rdx,44
.if KO_SLOTS
    jnz .Lko_probe
.else
    jnz .Linfer_plain
.endif
    and ecx,KC_SLOTS-1
    mov r11,rbp
.Lkc_way:
    bt [r11+KC_MASK],rcx
    jnc .Lkc_cold
    mov rdx,rcx
    shl rdx,4
    mov r9,[r11+rdx+KC_TABLE]
    same_cache_key .Lkc_hit,.Lkc_sibling
.Lkc_sibling:
    add r11,KC_STRIDE
    lea rax,[rbp+KC_WAYS*KC_STRIDE]
    cmp r11,rax
    jb .Lkc_way
    jmp .Linfer_plain
.Lkc_hit:
    mov rdi,[r11+rdx+KC_TABLE+8]
    jmp .Lretain_expr
.Lkc_cold:
    sub rsp,24
    mov [rsp],rdi
    mov [rsp+8],rcx
    mov [rsp+16],r11
    call .Linfer_plain
    test rax,rax
    jz .Lkc_done
    movzx ecx,byte ptr [rax+6]
    mov rdx,[rax+rcx*8+8]
    shr rdx,44
    jnz .Lkc_done
    mov rcx,[rsp+8]
    mov r11,[rsp+16]
# While inferring a nested expression may have taken our free slot.
# Never replace it. Only the same slot in a later bank is eligible.
.Lkc_claim:
    bts [r11+KC_MASK],rcx
    jnc .Lkc_store
    add r11,KC_STRIDE
    lea rdx,[rbp+KC_WAYS*KC_STRIDE]
    cmp r11,rdx
    jb .Lkc_claim
    jmp .Lkc_done
.Lkc_store:
    shl rcx,4
    mov rdi,[rsp]
    mov [r11+rcx+KC_TABLE],rdi
    mov [r11+rcx+KC_TABLE+8],rax
    mov [rsp+16],rax
    call lean_inc
    mov rdi,[rsp+16]
    call lean_inc
    mov rax,[rsp+16]
.Lkc_done:
    add rsp,24
    ret
.endif
