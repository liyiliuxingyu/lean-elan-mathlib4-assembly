# SPDX-License-Identifier: Apache-2.0
# Link absolutely every member. No stub, C harness, startup files or DSO.
.intel_syntax noprefix
.text
.globl _start
_start:
    cmp qword ptr [rsp],1
    jne .Lbad_index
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
.Lbad_index:
    mov edi,0x1fffff
    call lean_expr_mk_bvar
.Lfail:
    mov edi,2
.Lexit:
    mov eax,60
    syscall
.section .note.GNU-stack,"",@progbits
