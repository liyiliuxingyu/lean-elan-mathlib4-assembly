# SPDX-License-Identifier: Apache-2.0
# A bounded table belonging to one invocation of the numbered checker.
# The eligibility test below uses the loose-bvar range maintained by the
# native Expr constructors, just like the checker's existing closed macro.
# Both the checked input and the inferred type in this table must be
# closed. Open terms have their own smaller table in core-open.inc.
# A low hash prefix selects a slot. Only object identity can produce a hit.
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
.include "lean4/core-open.inc"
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
    bt [rbp+KC_MASK],rcx
    jnc .Lkc_cold
    mov rdx,rcx
    shl rdx,4
    cmp rdi,[rbp+rdx+KC_TABLE]
    jne .Linfer_plain
    mov rdi,[rbp+rdx+KC_TABLE+8]
    jmp .Lretain_expr
.Lkc_cold:
    sub rsp,24
    mov [rsp],rdi
    mov [rsp+8],rcx
    call .Linfer_plain
    test rax,rax
    jz .Lkc_done
    movzx ecx,byte ptr [rax+6]
    mov rdx,[rax+rcx*8+8]
    shr rdx,44
    jnz .Lkc_done
    mov rcx,[rsp+8]
    bts [rbp+KC_MASK],rcx
    jc .Lkc_done                       # a nested call filled this slot
    shl rcx,4
    mov rdi,[rsp]
    mov [rbp+rcx+KC_TABLE],rdi
    mov [rbp+rcx+KC_TABLE+8],rax
    mov [rsp+16],rax
    call lean_inc
    mov rdi,[rsp+16]
    call lean_inc
    mov rax,[rsp+16]
.Lkc_done:
    add rsp,24
    ret
.endif
