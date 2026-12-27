# SPDX-License-Identifier: Apache-2.0
# Structure eta with no fields: every term of the same checked unit type
# has the unique constructor's projections (the empty tuple). The cache
# reader has already checked the complete type and constructor, and, for
# v5, the eta flag. Do not generalize this to empty or two-point types.
# Called on non-proof terms after inferring the left type. Inputs are
# borrowed: RDI = left type, RSI = right term, RDX = local context.
.Lunit_eta:
    cmp qword ptr [rbp+32],0
    je .Lno
    sub rsp,40
    mov [rsp],rsi
    mov [rsp+8],rdx
    mov rsi,rdx
    call .Lwhnf_in
    test rax,rax
    jz .Lunit_done
    mov [rsp+16],rax
    cmp byte ptr [rax+7],4
    jne .Lunit_false
    mov rcx,[rbp+32]
    mov r8,[rcx]
    add rcx,8
.Lunit_find:
    test r8,r8
    jz .Lunit_false
    guard .Lunit_false
    cmp [rcx+IX_TYPE],rax
    je .Lunit_found
    add rcx,IX_BYTES
    dec r8
    jmp .Lunit_find
.Lunit_found:
    cmp qword ptr [rcx+IX_PARAMS],1
    jne .Lunit_false
    cmp qword ptr [rcx+IX_INDICES],1
    jne .Lunit_false
    cmp qword ptr [rcx+IX_CTOR],0
    je .Lunit_false
    mov rdi,[rsp]
    mov rsi,[rsp+8]
    call .Ltype_head
    test rax,rax
    jz .Lunit_false
    cmp rax,[rsp+16]                   # canonical per module, declaration and levels
    sete cl
    movzx ecx,cl
    mov [rsp+24],ecx
    mov rdi,rax
    call lean_dec
    jmp .Lunit_release
.Lunit_false:
    mov dword ptr [rsp+24],0
.Lunit_release:
    mov rdi,[rsp+16]
    call lean_dec
    mov eax,[rsp+24]
.Lunit_done:
    add rsp,40
    ret
