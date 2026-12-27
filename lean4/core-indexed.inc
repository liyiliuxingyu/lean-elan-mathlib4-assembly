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
# K is allowed only for identical endpoints (and identical indices for
# the heterogeneous type). Otherwise require a genuine constructor.
.macro j_same_or_ctor x,y
    cmp \x,\y
    je 1f
    cmp byte ptr [\x+7],0
    jne .Lj_constructor
    cmp byte ptr [\y+7],0
    jne .Lj_constructor
    mov rax,[\x+8]
    cmp rax,[\y+8]
    jne .Lj_constructor
1:
.endm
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
    je .Lw_reduce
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
    j_same_or_ctor r10,r11
    cmp qword ptr [rcx+J_ARITY],7
    jne .Lj_same
    mov rdi,[rdi+8]                   # J A
    mov r11,[rdi+16]
    j_same_or_ctor r9,r11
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

# A nullary data constructor can compute the minor premise only on the
# matching constructor. A neutral variable must not take the K shortcut.
.Lz_reduce:
    sub rsp,24
    mov rax,[rcx+J_FAMILY]
    mov rax,[rax+IX_CTOR]
    mov [rsp+8],rax
    mov rax,[rdx+16]
    mov [rsp],rax
    mov rdi,rsi
    call .Lwhnf
    test rax,rax
    jz .Lj_done
    mov [rsp+16],rax
    cmp rax,[rsp+8]
    jne .Lj_stuck
    mov rdi,[rsp]
    call lean_inc
    jmp .Lj_release

.include "lean4/core-branch.inc"
.include "lean4/core-peano.inc"
.include "lean4/core-variant.inc"
.include "lean4/core-witness.inc"
