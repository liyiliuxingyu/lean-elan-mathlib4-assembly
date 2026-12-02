# SPDX-License-Identifier: Apache-2.0
.intel_syntax noprefix
.include "defs.inc"
.section .bss
.align 16
exprs: .skip MAX_AST * 48
expr_next: .quad 0
.section .text
.globl parse_expr, parse_group
# Source node: tag, name/left, body/right, annotation, source position,
# binder group head (which holds the common annotation expression).
new_expr:
    mov rax, [rip + expr_next]
    cmp rax, MAX_AST
    jae fail_limit
    inc qword ptr [rip + expr_next]
    imul rax, rax, 48
    lea rcx, [rip + exprs]
    add rax, rcx
    mov [rax], rdi
    mov [rax + 8], rsi
    mov [rax + 16], rdx
    mov rcx, [rip + token_start]
    mov [rax + 32], rcx
    ret

# From weakest to strongest: lambda, arrow, conjunction, application.
# Both infixes associate to the right. Parentheses allow terms in either position.
parse_expr:
    guard
    cmp dword ptr [rip + token], T_FUN
    je parse_lambda
    push rbx
    call parse_conjunction
    mov rbx, rax
    cmp dword ptr [rip + token], T_ARROW
    jne .expr_done
    mov edi, E_ARROW
    mov rsi, rbx
    xor edx, edx
    call new_expr
    mov rbx, rax
    call next_token
    call parse_expr
    mov [rbx + 16], rax
.expr_done:
    mov rax, rbx
    pop rbx
    ret

parse_conjunction:
    guard
    push rbx
    call parse_application
    mov rbx, rax
    cmp dword ptr [rip + token], T_AND
    jne .conjunction_done
    mov edi, E_AND
    mov rsi, rbx
    xor edx, edx
    call new_expr
    mov rbx, rax
    call next_token
    call parse_conjunction
    mov [rbx + 16], rax
.conjunction_done:
    mov rax, rbx
    pop rbx
    ret

parse_application:
    push rbx
    call parse_atom
    mov rbx, rax
.app_loop:
    mov eax, [rip + token]
    cmp eax, T_ID
    je .app
    cmp eax, T_QUAL
    je .app
    cmp eax, T_PROP
    je .app
    cmp eax, T_LP
    jne .app_done
.app:
    mov rax, [rip + token_start]
    cmp rax, [rip + previous_end]
    je fail_syntax
    mov edi, E_APP
    mov rsi, rbx
    xor edx, edx
    call new_expr
    mov rbx, rax
    call parse_atom
    mov [rbx + 16], rax
    jmp .app_loop
.app_done:
    mov rax, rbx
    pop rbx
    ret

parse_atom:
    push rbx
    mov eax, [rip + token]
    cmp eax, T_LP
    je .paren
    mov edi, E_NAME
    mov rsi, [rip + token_name]
    cmp eax, T_ID
    je .leaf
    cmp eax, T_QUAL
    je .leaf
    cmp eax, T_PROP
    jne fail_syntax
    mov edi, E_SORT
.leaf:
    xor edx, edx
    call new_expr
    mov rbx, rax
    call next_token
    jmp .atom_done
.paren:
    call next_token
    call parse_expr
    mov rbx, rax
    expect T_RP
.atom_done:
    mov rax, rbx
    pop rbx
    ret

parse_lambda:
    push rbx
    push r12
    xor ebx, ebx
    xor r12d, r12d
    call next_token
.lambda_binder:
    mov eax, [rip + token]
    cmp eax, T_LP
    je .group
    cmp eax, T_ID
    je .bare
    cmp eax, T_ANON
    jne .lambda_body
.bare:
    call bare_binder
    mov rdx, rax
    jmp .link
.group:
    call parse_group
.link:
    test r12, r12
    jz .first
    mov [r12 + 16], rax
    jmp .linked
.first:
    mov rbx, rax
.linked:
    mov r12, rdx
    jmp .lambda_binder
.lambda_body:
    test r12, r12
    jz fail_syntax
    expect T_FAT
    call parse_expr
    mov [r12 + 16], rax
    mov rax, rbx
    pop r12
    pop rbx
    ret

bare_binder:
    push rbx
    mov edi, E_LAM
    mov rsi, [rip + token_name]
    xor edx, edx
    call new_expr
    mov rbx, rax
    mov [rax + 40], rax
    call next_token
    mov rax, rbx
    pop rbx
    ret

# (n1 ... nk : T) -> linked binder nodes returned in rax (head), rdx (tail).
parse_group:
    push rbx
    push r12
    xor ebx, ebx
    xor r12d, r12d
    expect T_LP
.group_names:
    mov eax, [rip + token]
    cmp eax, T_ID
    je .group_name
    cmp eax, T_ANON
    jne .group_type
.group_name:
    call bare_binder
    test rbx, rbx
    jnz .group_append
    mov rbx, rax
    jmp .group_next
.group_append:
    mov [r12 + 16], rax
.group_next:
    mov r12, rax
    mov [rax + 40], rbx
    jmp .group_names
.group_type:
    test rbx, rbx
    jz fail_syntax
    expect T_COLON
    call parse_expr
    mov [rbx + 24], rax
    expect T_RP
    mov rax, rbx
    mov rdx, r12
    pop r12
    pop rbx
    ret
.section .note.GNU-stack,"",@progbits
