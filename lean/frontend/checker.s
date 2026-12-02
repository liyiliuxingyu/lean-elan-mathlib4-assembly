# SPDX-License-Identifier: Apache-2.0
.intel_syntax noprefix
.include "defs.inc"
.section .bss
.align 16
# Locals carry the interned name, its type, and (only for a Prop binder)
# a fresh proposition identity. Lookup from the end implements shadowing.
local_count: .quad 0
locals: .skip MAX_LOCALS * 24
.section .text
.globl check_file
push_local:
    mov rax, [rip + local_count]
    cmp rax, MAX_LOCALS
    jae fail_limit
    inc qword ptr [rip + local_count]
    imul rax, rax, 24
    lea rcx, [rip + locals]
    add rax, rcx
    mov [rax], rdi
    mov [rax + 8], rsi
    mov [rax + 16], rdx
    ret
lookup:
    mov rax, [rip + local_count]
    imul rax, rax, 24
    lea rcx, [rip + locals]
.search:
    test rax, rax
    jz .global
    sub rax, 24
    cmp [rcx + rax], rdi
    je .local
    sub qword ptr [rip + fuel], 1
    jnz .search
    jmp fail_limit
.local:
    mov rdx, [rcx + rax + 16]
    mov rax, [rcx + rax + 8]
    ret
.global:
    mov rax, [rdi + 24]
    cmp rax, 1
    jbe fail_scope
    xor edx, edx
    ret

# Evaluate a formula as a variable identity or an interned arrow tree.
as_prop:
    guard
    push rbx
    push r12
    mov rbx, rdi
    mov rax, [rbx + 32]
    mov [rip + error_pos], rax
    cmp qword ptr [rbx], E_NAME
    je .prop_name
    cmp qword ptr [rbx], E_ARROW
    jne fail_prop
    mov rdi, [rbx + 8]
    call as_prop
    mov r12, rax
    mov rdi, [rbx + 16]
    call as_prop
    mov edi, Y_ARROW
    mov rsi, r12
    mov rdx, rax
    call type_node
    jmp .prop_done
.prop_name:
    mov rdi, [rbx + 8]
    call lookup
    lea rcx, [rip + sort_prop]
    cmp rax, rcx
    jne fail_prop
    mov rax, rdx
.prop_done:
    pop r12
    pop rbx
    ret

# Return zero for an untyped lambda binder. Lean elaborates a grouped
# annotation in the updated context separately for each member.
binder_type:
    push rbx
    mov rbx, [rdi + 40]
    mov rdi, [rbx + 24]
    xor eax, eax
    test rdi, rdi
    jz .binder_done
    lea rax, [rip + sort_prop]
    cmp qword ptr [rdi], E_SORT
    je .binder_done
    call as_prop
.binder_done:
    pop rbx
    ret

# Check a proof against its expected type. Lambda parameter types come from
# the expected arrow, including lambdas passed as higher-order arguments.
check_proof:
    guard
    push rbx
    push r12
    mov rbx, rdi
    mov r12, rsi
    mov rax, [rbx + 32]
    mov [rip + error_pos], rax
    cmp qword ptr [rbx], E_LAM
    jne .synthesize
    cmp qword ptr [r12], Y_ARROW
    jne fail_type
    call binder_type
    test rax, rax
    jz .check_body
    cmp rax, [r12 + 8]
    jne fail_type
.check_body:
    mov rdi, [rbx + 8]
    mov rsi, [r12 + 8]
    xor edx, edx
    call push_local
    mov rdi, [rbx + 16]
    mov rsi, [r12 + 16]
    call check_proof
    dec qword ptr [rip + local_count]
    jmp .checked
.synthesize:
    call infer
    cmp rax, r12
    je .checked
    mov rax, [rbx + 32]
    mov [rip + error_pos], rax
    jmp fail_type
.checked:
    pop r12
    pop rbx
    ret

infer:
    guard
    push rbx
    push r12
    mov rbx, rdi
    mov rax, [rbx + 32]
    mov [rip + error_pos], rax
    mov eax, [rbx]
    cmp eax, E_NAME
    je .infer_name
    cmp eax, E_APP
    je .infer_app
    cmp eax, E_LAM
    je .infer_lambda
    cmp eax, E_ARROW
    jne fail_type
    call as_prop
    lea rax, [rip + sort_prop]
    jmp .inferred
.infer_name:
    mov rdi, [rbx + 8]
    call lookup
    jmp .inferred
.infer_app:
    mov rdi, [rbx + 8]
    call infer
    mov r12, rax
    mov rdi, [rbx + 16]
    cmp qword ptr [r12], Y_FORALL
    je .prop_arg
    cmp qword ptr [r12], Y_ARROW
    jne .bad_app
    mov rsi, [r12 + 8]
    call check_proof
    mov rax, [r12 + 16]
    jmp .inferred
.prop_arg:
    call as_prop
    mov rdi, [r12 + 16]
    mov rsi, [r12 + 8]
    mov rdx, rax
    call instantiate
    jmp .inferred
.bad_app:
    mov rax, [rbx + 32]
    mov [rip + error_pos], rax
    jmp fail_app
.infer_lambda:
    call binder_type
    test rax, rax
    jz fail_infer
    lea rcx, [rip + sort_prop]
    cmp rax, rcx
    je fail_infer
    mov r12, rax
    mov rdi, [rbx + 8]
    mov rsi, rax
    xor edx, edx
    call push_local
    mov rdi, [rbx + 16]
    call infer
    dec qword ptr [rip + local_count]
    mov edi, Y_ARROW
    mov rsi, r12
    mov rdx, rax
    call type_node
.inferred:
    pop r12
    pop rbx
    ret

check_file:
    push rbx
    push r12
    push r13
.declaration:
    cmp dword ptr [rip + token], T_EOF
    je .file_done
    expect T_THEOREM
    cmp dword ptr [rip + token], T_ID
    jne fail_syntax
    mov r12, [rip + token_name]
    cmp qword ptr [r12 + 24], 0
    jne fail_duplicate
    call next_token
.groups:
    cmp dword ptr [rip + token], T_LP
    jne .result
    call parse_group
    mov rbx, rax
.bind:
    mov rdi, rbx
    call binder_type
    mov r13, rax
    xor edx, edx
    lea rcx, [rip + sort_prop]
    cmp r13, rcx
    jne .bind_local
    call fresh_prop
    mov rdx, rax
.bind_local:
    mov rdi, [rbx + 8]
    mov rsi, r13
    call push_local
    mov rbx, [rbx + 16]
    test rbx, rbx
    jnz .bind
    jmp .groups
.result:
    expect T_COLON
    call parse_expr
    mov rdi, rax
    call as_prop
    mov r13, rax
    expect T_ASSIGN
    call parse_expr
    mov rdi, rax
    mov rsi, r13
    call check_proof
    # Only publish a theorem after checking its proof. Fold the original
    # declaration telescope inside-out, preserving mixed binder order.
    lea rbx, [rip + locals]
.close:
    mov rax, [rip + local_count]
    test rax, rax
    jz .publish
    dec rax
    mov [rip + local_count], rax
    imul rax, rax, 24
    mov rsi, [rbx + rax + 8]
    mov edi, Y_ARROW
    lea rcx, [rip + sort_prop]
    cmp rsi, rcx
    jne .wrap
    mov rsi, [rbx + rax + 16]
    mov edi, Y_FORALL
.wrap:
    mov rdx, r13
    call type_node
    mov r13, rax
    jmp .close
.publish:
    mov [r12 + 24], r13
    jmp .declaration
.file_done:
    pop r13
    pop r12
    pop rbx
    ret
.section .note.GNU-stack,"",@progbits
