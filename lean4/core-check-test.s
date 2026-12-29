# SPDX-License-Identifier: Apache-2.0
# Link absolutely every member. No stub, C harness, startup files or DSO.
.intel_syntax noprefix
.text
.globl _start
_start:
    cmp qword ptr [rsp],1
    jne .Lbad_index
    call .Lnumbered_table
    call .Lclosed_cases
    call .Lprefix_case
    # max u u should be linear on a deeply shared universe DAG.
    mov r12d,1
    mov ebp,128
.Ldag:
    mov rdi,r12
    call lean_inc
    mov rdi,r12
    mov rsi,r12
    call lean_level_mk_max
    mov r12,rax
    dec ebp
    jnz .Ldag
    mov rdi,r12
    call lean_expr_mk_sort
    mov rdi,rax
    call .Lself_check
    # The type of fun (x : Sort 1024) => x is a Pi whose universe
    # is 1025. Validating it need not materialize that extra universe.
    mov edi,1
    mov ebp,1024
.Llevels:
    call lean_level_mk_succ
    mov rdi,rax
    dec ebp
    jnz .Llevels
    call lean_expr_mk_sort
    mov r12,rax
    mov edi,1
    call lean_expr_mk_bvar
    mov rdx,rax
    mov rsi,r12
    mov edi,1
    xor ecx,ecx
    call lean_expr_mk_lambda
    mov rdi,rax
    call .Lself_check
    mov ebp,1024
.Lrun:
    # fun (P : Prop) (h : P) => h
    mov edi,1
    call lean_expr_mk_bvar
    mov r12,rax
    mov edi,1
    call lean_expr_mk_bvar
    mov rdx,rax
    mov rsi,r12
    mov edi,1
    xor ecx,ecx
    call lean_expr_mk_lambda
    mov r12,rax
    mov edi,1
    call lean_expr_mk_sort
    mov rsi,rax
    mov rdx,r12
    mov edi,1
    xor ecx,ecx
    call lean_expr_mk_lambda
    mov r12,rax
    # Independently assemble ∀ (P : Prop), P → P with an implicit P.
    mov edi,3
    call lean_expr_mk_bvar
    mov r13,rax
    mov edi,1
    call lean_expr_mk_bvar
    mov rsi,rax
    mov rdx,r13
    mov edi,1
    xor ecx,ecx
    call lean_expr_mk_forall
    mov r13,rax
    mov edi,1
    call lean_expr_mk_sort
    mov rsi,rax
    mov rdx,r13
    mov edi,1
    mov ecx,1
    call lean_expr_mk_forall
    mov r13,rax
    mov rdi,r12
    mov rsi,r13
    call asm_core_check
    cmp eax,1
    jne .Lfail
    # The proposition is a term of sort Prop. Its proof is not.
    mov edi,1
    call lean_expr_mk_sort
    mov r14,rax
    mov rdi,r13
    mov rsi,r14
    call asm_core_check
    cmp eax,1
    jne .Lfail
    mov rdi,r12
    mov rsi,r14
    call asm_core_check
    test eax,eax
    jne .Lfail
    # (fun (P : Prop) (h : P) => h) (∀ (P : Prop), P → P)
    # followed by beta reduction should give a function on proofs.
    mov rdi,r12
    mov rsi,r13
    call lean_expr_mk_app
    mov rdi,rax
    call l_Lean_Expr_headBeta
    mov r12,rax
    cmp byte ptr [rax+7],6
    jne .Lfail
    mov rdi,r12
    call asm_core_infer
    test rax,rax
    jz .Lfail
    cmp byte ptr [rax+7],7
    jne .Lfail
    mov rdi,rax
    call lean_dec
    mov rdi,r12
    call lean_dec
    mov rdi,r14
    call lean_dec
    # A loose variable cannot serve as a closed proof.
    mov edi,1
    call lean_expr_mk_bvar
    mov r12,rax
    mov rdi,rax
    call asm_core_infer
    test rax,rax
    jnz .Lfail
    mov rdi,r12
    call lean_dec
    call asm_live_objects
    test rax,rax
    jnz .Lfail
    dec ebp
    jnz .Lrun
    xor edi,edi
    jmp .Lexit
.Lself_check:
    sub rsp,24
    mov [rsp],rdi
    call asm_core_infer
    test rax,rax
    jz .Lfail
    mov [rsp+8],rax
    mov rdi,[rsp]
    mov rsi,rax
    call asm_core_check
    cmp eax,1
    jne .Lfail
    mov rdi,[rsp+8]
    call lean_dec
    mov rdi,[rsp]
    call lean_dec
    call asm_live_objects
    test rax,rax
    jnz .Lfail
    add rsp,24
    ret
# The private admission path must check both the ordinal and the identical
# object. The original generic ABI still accepts non-numbered order.
.Lnumbered_table:
    sub rsp,56
    mov edi,1
    call lean_expr_mk_sort
    mov [rsp+8],rax
    mov [rsp+24],rax
    mov edi,1
    call .Lconstant_key
    mov [rsp],rax
    mov edi,2
    call .Lconstant_key
    mov [rsp+16],rax
    mov edi,2
    call .Lconstant_key
    mov [rsp+32],rax
    mov edi,0
    call .Lconstant_key
    mov [rsp+40],rax
.macro check_table slot,expected,count=2,mode=asm_core_check_numbered
    mov rdi,[rsp+\slot]
    mov rsi,[rsp+8]
    mov rdx,rsp
    mov ecx,\count
    xor r8d,r8d
    xor r9d,r9d
    mov qword ptr [rsp+48],0
    lea r10,[rsp+48]
    call \mode
    cmp eax,\expected
    jne .Lfail
.endm
    check_table 0,1
    check_table 16,1
    check_table 32,0                  # same ordinal, distinct object
    check_table 16,0,1                # out of range
    mov rax,[rsp]
    xchg rax,[rsp+16]
    mov [rsp],rax
    check_table 0,0                   # two keys in the wrong slots
    check_table 16,0
    check_table 0,1,2,asm_core_check_env_rules
    check_table 16,1,2,asm_core_check_env_rules
    mov rax,[rsp+40]
    xchg rax,[rsp]
    mov [rsp+40],rax
    check_table 0,0                   # zero must not wrap to an array slot
    .irp slot,0,8,16,32,40
        mov rdi,[rsp+\slot]
        call lean_dec
    .endr
    call asm_live_objects
    test rax,rax
    jnz .Lfail
    add rsp,56
    ret
.Lconstant_key:
    push rdi
    mov edi,2
    mov esi,2
    mov edx,8
    call lean_alloc_ctor
    mov qword ptr [rax+8],1
    mov rsi,[rsp]
    lea rcx,[rsi+rsi+1]
    mov [rax+16],rcx
    mov [rsp],rax
    mov edi,1723
    call lean_uint64_mix_hash
    pop rdi
    mov [rdi+24],rax
    mov esi,1
    jmp lean_expr_mk_const
.include "lean4/core-cache-test.inc"
.include "lean4/core-open-test.inc"
.Lbad_index:
    mov edi,0x1fffff
    call lean_expr_mk_bvar
.Lfail:
    mov edi,2
.Lexit:
    mov eax,60
    syscall
.section .note.GNU-stack,"",@progbits
