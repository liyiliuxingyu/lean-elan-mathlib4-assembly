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
# Return the innermost matching local record, or null.
.globl find_local
find_local:
    mov rax, [rip + local_count]
    imul rax, rax, 24
    lea rcx, [rip + locals]
.search:
    test rax, rax
    jz .local_done
    sub rax, 24
    cmp [rcx + rax], rdi
    je .local_found
    sub qword ptr [rip + fuel], 1
    jnz .search
    jmp fail_limit
.local_found:
    add rax, rcx
.local_done:
    ret
lookup:
    call find_local
    test rax, rax
    jz .global
    mov rdx, [rax + 16]
    mov rax, [rax + 8]
    ret
.global:
    mov rax, [rdi + 24]
    cmp rax, 1
    jbe prelude_type
    xor edx, edx
    ret

# Prefix connectives resolve by name. Infixes denote the global connective.
as_prop:
    guard
    push rbx
    push r12
    push r13
    mov rbx, rdi
    mov rax, [rbx + 32]
    mov [rip + error_pos], rax
    mov eax, [rbx]
    cmp eax, E_NAME
    je .prop_name
    cmp eax, E_NOT
    je .prop_negation
    cmp eax, E_ASCR
    je .prop_ascription
    mov r13d, Y_ARROW
    cmp eax, E_ARROW
    je .infix
    mov r13d, Y_AND
    cmp eax, E_AND
    je .infix
    mov r13d, Y_OR
    cmp eax, E_OR
    je .infix
    mov r13d, Y_IFF
    cmp eax, E_IFF
    je .infix
    cmp eax, E_APP
    jne fail_prop
    mov r12, [rbx + 8]
    cmp qword ptr [r12], E_NAME
    je .unary_application
    cmp qword ptr [r12], E_APP
    jne fail_prop
    mov rdi, [r12 + 8]
    cmp qword ptr [rdi], E_NAME
    jne fail_prop
    mov rdi, [rdi + 8]
    call lookup
    cmp qword ptr [rax], Y_BINARY_CTOR
    jne fail_prop
    mov r13d, [rax + 8]
    mov rdi, [r12 + 16]
    jmp .formula
.infix:
    mov rdi, [rbx + 8]
.formula:
    call as_prop
    mov r12, rax
    mov rdi, [rbx + 16]
    call as_prop
    mov edi, r13d
    mov rsi, r12
    mov rdx, rax
    call type_node
    jmp .prop_done
.unary_application:
    mov rdi, [r12 + 8]
    call lookup
    cmp qword ptr [rax], Y_NOT_CTOR
    jne fail_prop
.prop_negation:
    mov rdi, [rbx + 16]
    call as_prop
    mov rsi, rax
    call negate_type
    jmp .prop_done
.prop_ascription:
    # An ascription in proposition position must itself have type Prop.
    mov rdi, [rbx + 16]
    cmp qword ptr [rdi], E_SORT
    jne fail_prop
    mov rdi, [rbx + 8]
    call as_prop
    jmp .prop_done
.prop_name:
    mov rdi, [rbx + 8]
    call lookup
    lea rcx, [rip + sort_prop]
    cmp rax, rcx
    jne fail_prop
    mov rax, rdx
.prop_done:
    pop r13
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
    mov rax, rsi
    call resolve_type
    mov r12, rax
    mov rax, [rbx + 32]
    mov [rip + error_pos], rax
    cmp qword ptr [rbx], E_APP
    je .check_app
    cmp qword ptr [rbx], E_LAM
    jne .synthesize
    cmp qword ptr [r12], Y_META
    je .synthesize
    cmp qword ptr [r12], Y_ARROW
    jne fail_type
    call binder_type
    test rax, rax
    jz .check_body
    mov rdi, rax
    mov rsi, [r12 + 8]
    call unify_types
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
.check_app:
    mov rdi, rbx
    mov rsi, r12
    call elaborate_app
    jmp .checked
.synthesize:
    mov rdi, rbx
    call infer
    mov rcx, [rbx + 32]
    mov [rip + error_pos], rcx
    mov rdi, rax
    mov rsi, r12
    call unify_types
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
    cmp eax, E_ASCR
    je .infer_ascription
    cmp eax, E_APP
    je .infer_app
    cmp eax, E_LAM
    je .infer_lambda
    cmp eax, E_ARROW
    je .infer_formula
    cmp eax, E_AND
    je .infer_formula
    cmp eax, E_OR
    je .infer_formula
    cmp eax, E_NOT
    je .infer_formula
    cmp eax, E_IFF
    jne fail_type
.infer_formula:
    call as_prop
    lea rax, [rip + sort_prop]
    jmp .inferred
.infer_name:
    mov rdi, [rbx + 8]
    call lookup
    jmp .inferred
.infer_ascription:
    mov rdi, [rbx + 16]
    cmp qword ptr [rdi], E_SORT
    jne .proof_ascription
    mov rdi, [rbx + 8]
    call as_prop
    lea rax, [rip + sort_prop]
    jmp .inferred
.proof_ascription:
    call as_prop
    mov r12, rax
    mov rdi, [rbx + 8]
    mov rsi, r12
    call check_proof
    mov rax, r12
    jmp .inferred
.infer_app:
    xor esi, esi
    call elaborate_app
    jmp .inferred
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

# Elaborate a whole application so the known result can constrain implicit
# parameters before checking its proof arguments (including untyped lambdas).
# The temporary pairs contain argument expressions and their expected types.
# Explicit proposition arguments specialize a previous theorem immediately.
elaborate_app:
    guard
    push rbx
    push r12
    push r13
    push r14
    push r15
    mov r15, rsp
    mov rbx, rsi                      # expected result, or zero for inference
.collect:
    cmp qword ptr [rdi], E_APP
    jne .head
    sub rsp, 16
    guard
    mov rax, [rdi + 16]
    mov [rsp], rax
    mov qword ptr [rsp + 8], 0
    mov rdi, [rdi + 8]
    jmp .collect
.head:
    mov r14, rsp
    call infer
    mov r12, rax
    mov r13, r14
.domains:
    cmp r13, r15
    je .result_type
    mov rax, r12
    call resolve_type
    mov r12, rax
    mov rdi, [r13]
    mov rax, [rdi + 32]
    mov [rip + error_pos], rax
    cmp qword ptr [r12], Y_META
    je .refine_function
    cmp qword ptr [r12], Y_FORALL
    je .prop_argument
    cmp qword ptr [r12], Y_ARROW
    jne fail_app
    mov rax, [r12 + 8]
    mov [r13 + 8], rax
    mov r12, [r12 + 16]
    jmp .next_domain
.refine_function:
    # Earlier arguments may establish that a projection returns a function,
    # for example (And.left (And.intro f h)) x.
    cmp r14, r13
    jae fail_app
    mov rdi, [r14]
    mov rsi, [r14 + 8]
    test rsi, rsi
    jz .refined_argument
    call check_proof
.refined_argument:
    add r14, 16
    jmp .domains
.prop_argument:
    call as_prop
    mov rdi, [r12 + 16]
    mov rsi, [r12 + 8]
    mov rdx, rax
    call instantiate
    mov r12, rax
.next_domain:
    add r13, 16
    jmp .domains
.result_type:
    test rbx, rbx
    jz .proof_arguments
    mov rdi, r12
    mov rsi, rbx
    call unify_types
.proof_arguments:
    cmp r14, r15
    je .elaborated
    mov rdi, [r14]
    mov rsi, [r14 + 8]
    test rsi, rsi
    jz .next_proof
    call check_proof
.next_proof:
    add r14, 16
    jmp .proof_arguments
.elaborated:
    mov rax, r12
    call resolve_type
    mov rsp, r15
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    ret

check_file:
    push rbx
    push r12
    push r13
    call init_prelude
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
    call finish_implicits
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
