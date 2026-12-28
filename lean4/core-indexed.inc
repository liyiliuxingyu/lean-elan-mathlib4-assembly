# SPDX-License-Identifier: Apache-2.0
# Compare two reified levels for the private family/rule interner. Use
# the same equivalence test as Sort conversion, including numeric names.
.globl asm_core_same_level
.hidden asm_core_same_level
.type asm_core_same_level,@function
asm_core_same_level:
    push r14
    push r15
    sub rsp,8
    lea r14,[rsp-262144]
    mov r15d,100000
    call .Llevel_equiv
    add rsp,8
    pop r15
    pop r14
    ret
.size asm_core_same_level,.-asm_core_same_level

# RDI is the function in WHNF, RSI the final argument, RCX the rule table.
# Count all applications before dispatch: a partial heterogeneous
# eliminator has the arity of a full homogeneous one and must stay stuck.
# K requires definitionally equal endpoints. For the heterogeneous
# family compare the two types first. Keep the original constructor
# fallback when conversion cannot show reflexivity.
.Lreduce_indexed:
    mov rdx,rdi
    mov r8d,1
.Lj_spine:
    guard .Lno
    cmp byte ptr [rdi+7],5
    jne .Lj_head
    cmp r8d,7
    jae .Lno
    inc r8d
    mov rdi,[rdi+8]
    jmp .Lj_spine
.Lj_head:
    cmp byte ptr [rdi+7],4
    jne .Lno
    cmp r8d,3
    jb .Lno
.Lj_lookup:
    mov r9,[rcx]
    add rcx,8
.Lj_search:
    test r9,r9
    jz .Lno
    guard .Lno
    cmp [rcx+J_FN],rdi
    je .Lj_found
    add rcx,J_BYTES
    dec r9
    jmp .Lj_search
.Lj_found:
    cmp [rcx+J_ARITY],r8
    jne .Lno
    cmp qword ptr [rcx+J_KIND],J_NULLARY
    je .Lz_reduce
    cmp qword ptr [rcx+J_KIND],J_VARIANT
    je .Lbranch_reduce
    cmp qword ptr [rcx+J_KIND],J_SUM
    je .Lbranch_reduce
    cmp qword ptr [rcx+J_KIND],J_PRODUCT
    je .Lproduct_reduce
    cmp qword ptr [rcx+J_KIND],J_CLASS
    je .Lw_reduce
    cmp qword ptr [rcx+J_KIND],J_WITNESS
    je .Lw_reduce
    cmp qword ptr [rcx+J_KIND],J_REFLECT
    jne .Lj_other
    mov rax,[rcx+J_FAMILY]
    cmp qword ptr [rax+BR_SHAPE],BR_BOUND
    je .Lbound_reduce
    jmp .Lw_reduce
.Lj_other:
    cmp r8d,3
    jne .Lj_relation
    mov r8,[rdx+16]                   # singleton: J M r h
    jmp .Lj_same
.Lj_relation:
    mov r10,[rdx+16]                  # right endpoint
    mov rdx,[rdx+8]
    cmp r8d,7
    jne .Lj_minor
    mov r9,[rdx+16]                   # right type B
    mov rdx,[rdx+8]
.Lj_minor:
    mov r8,[rdx+16]                   # minor premise r
    mov rdi,[rdx+8]
    mov rdi,[rdi+8]                   # J A a
    mov r11,[rdi+16]
    sub rsp,40
    mov [rsp],r8                      # minor
    mov [rsp+8],rsi                   # major
    mov [rsp+16],rcx                  # rule
    mov [rsp+24],r11                  # left endpoint
    mov [rsp+32],r10                  # right endpoint
    cmp qword ptr [rcx+J_ARITY],7
    jne .Lj_endpoints
    mov rdi,[rdi+8]                   # J A
    mov rdi,[rdi+16]
    mov rsi,r9
    mov rdx,[rbp+40]
    call .Lequal
    test eax,eax
    jz .Lj_fallback
.Lj_endpoints:
    mov rdi,[rsp+24]
    mov rsi,[rsp+32]
    mov rdx,[rbp+40]
    call .Lequal
    test eax,eax
    jz .Lj_fallback
    mov r8,[rsp]
    add rsp,40
    jmp .Lj_same
.Lj_fallback:
    mov r8,[rsp]
    mov rsi,[rsp+8]
    mov rcx,[rsp+16]
    add rsp,40
    jmp .Lj_constructor
.Lj_same:
    mov rdi,r8
    jmp .Lretain_expr
.Lj_constructor:
    sub rsp,24
    mov [rsp],r8
    mov rax,[rcx+J_FAMILY]
    mov rax,[rax+IX_CTOR]
    mov [rsp+8],rax
    mov rdi,rsi
    call .Lwhnf
    test rax,rax
    jz .Lj_done
    mov [rsp+16],rax
    mov rdi,rax
    mov rsi,[rsp+8]
    mov ecx,2
    xor edx,edx
    call .Lrecord_arg
    test rax,rax
    jz .Lj_stuck
    mov rdi,[rsp]
    call lean_inc
    jmp .Lj_release
.Lj_stuck:
    mov qword ptr [rsp],0
.Lj_release:
    mov rdi,[rsp+16]
    call lean_dec
    mov rax,[rsp]
.Lj_done:
    add rsp,24
    ret

# A checked zero-field structure has eta. A neutral major can compute
# only if its inferred type is that exact unit at the recursor's levels.
# Empty families have arity zero and cannot reach this branch.
.Lz_reduce:
    sub rsp,24
    mov rax,[rcx+J_FAMILY]
    mov [rsp+8],rax
    mov rax,[rdx+16]
    mov [rsp],rax
    mov rdi,rsi
    call .Lwhnf
    test rax,rax
    jz .Lj_done
    mov [rsp+16],rax
    mov rcx,[rsp+8]
    cmp rax,[rcx+IX_CTOR]
    je .Lz_compute
    cmp qword ptr [rcx+IX_PARAMS],1
    jne .Lj_stuck
    cmp qword ptr [rcx+IX_INDICES],1
    jne .Lj_stuck
    cmp qword ptr [rcx+IX_CTOR],0
    je .Lj_stuck
    mov rdi,rax
    mov rsi,[rbp+40]
    call .Ltype_head
    test rax,rax
    jz .Lj_stuck
    mov rcx,[rsp+8]
    mov rdi,rax
    cmp rax,[rcx+IX_TYPE]
    jne .Lz_mismatch
    call lean_dec
    jmp .Lz_compute
.Lz_mismatch:
    call lean_dec
    jmp .Lj_stuck
.Lz_compute:
    mov rdi,[rsp]
    call lean_inc
    jmp .Lj_release

.include "lean4/core-branch.inc"
.include "lean4/core-peano.inc"
.include "lean4/core-variant.inc"
.include "lean4/core-witness.inc"
