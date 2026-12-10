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

.macro parse_infix tighter, operator, tag, rhs
    push rbx
    call \tighter
    mov rbx, rax
    cmp dword ptr [rip + token], \operator
    jne 1f
    mov edi, \tag
    mov rsi, rbx
    xor edx, edx
    call new_expr
    mov rbx, rax
    call next_token
    call \rhs
    mov [rbx + 16], rax
1:
    mov rax, rbx
    pop rbx
    ret
.endm

# Iff at precedence 20 takes expressions of strictly greater precedence
# on both sides. A second unparenthesized Iff remains an unexpected token.
parse_expr:
    guard
    parse_infix parse_arrow, T_IFF, E_IFF, parse_arrow

parse_arrow:
    guard
    cmp dword ptr [rip + token], T_FUN
    je parse_lambda
    parse_infix parse_arrow_domain, T_ARROW, E_ARROW, parse_arrow

parse_arrow_domain:
    call parse_disjunction
    cmp dword ptr [rip + token], T_ARROW
    jne .domain_ready
    cmp qword ptr [rax], E_ASCR
    jne .domain_ready
    cmp qword ptr [rax + 24], 0
    je .domain_ready
    # Lean first recognizes "(p q : T) → R" as a binder telescope.
    # Keep this dependent-arrow syntax outside the fragment. An extra
    # parenthesis, as in "((p : Prop)) → R", forces expression parsing.
    mov rcx, [rax + 8]
.binder_spine:
    cmp qword ptr [rcx], E_NAME
    je fail_syntax
    cmp qword ptr [rcx], E_APP
    jne .domain_ready
    mov rdx, [rcx + 16]
    cmp qword ptr [rdx], E_NAME
    jne .domain_ready
    mov rcx, [rcx + 8]
    jmp .binder_spine
.domain_ready:
    ret

parse_disjunction:
    guard
    parse_infix parse_conjunction, T_OR, E_OR, parse_disjunction

parse_conjunction:
    guard
    parse_infix parse_application, T_AND, E_AND, parse_conjunction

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
    cmp eax, T_NOT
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
    cmp eax, T_NOT
    je .negation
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
.negation:
    # Init declares notation:max "¬" p:40. Its operand includes function
    # application and nested negation, stopping before every supported infix.
    guard
    mov edi, E_NOT
    xor esi, esi
    xor edx, edx
    call new_expr
    mov rbx, rax
    call next_token
    call parse_application
    mov [rbx + 16], rax
    jmp .atom_done
.paren:
    call next_token
    call parse_expr
    mov rbx, rax
    cmp dword ptr [rip + token], T_COLON
    je .ascribe
    cmp qword ptr [rbx], E_ASCR
    jne .close_paren
    mov qword ptr [rbx + 24], 0
    jmp .close_paren
.ascribe:
    mov edi, E_ASCR
    mov rsi, rbx
    xor edx, edx
    call new_expr
    mov rbx, rax
    mov qword ptr [rbx + 24], 1
    call next_token
    call parse_expr
    mov [rbx + 16], rax
.close_paren:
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
