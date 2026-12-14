# SPDX-License-Identifier: Apache-2.0
.intel_syntax noprefix
.include "defs.inc"
.section .bss
.align 16
# Pending goals share immutable prefixes of the local context. A local
# record stores name, type, proposition identity, parent and depth. Each
# goal holds its target, its context pointer and its successor. A complete
# 'by' block restores both arenas at once, including any nested scripts.
local_top: .quad 0
local_used: .quad 0
goal_used: .quad 0
locals: .skip MAX_AST * 40
goals: .skip MAX_AST * 24
.section .text
.globl check_file
push_local:
    mov rcx, [rip + local_top]
    mov r8d, 1
    test rcx, rcx
    jz .allocate_local
    add r8, [rcx + 32]
    cmp r8, MAX_LOCALS
    ja fail_limit
.allocate_local:
    mov rax, [rip + local_used]
    cmp rax, MAX_AST * 40
    jae fail_limit
    add qword ptr [rip + local_used], 40
    lea r9, [rip + locals]
    add rax, r9
    mov [rax], rdi
    mov [rax + 8], rsi
    mov [rax + 16], rdx
    mov [rax + 24], rcx
    mov [rax + 32], r8
    mov [rip + local_top], rax
    ret

# Term and declaration binders are strictly nested and never belong to a
# surviving goal. Tactic binders stay allocated until the enclosing script
# returns. Preserve the body type in rax, return the removed local in rcx.
pop_local:
    mov rcx, [rip + local_top]
    mov rdx, [rcx + 24]
    mov [rip + local_top], rdx
    sub qword ptr [rip + local_used], 40
    ret

# Return the innermost matching local record, or null.
.globl find_local
find_local:
    mov rax, [rip + local_top]
.search:
    test rax, rax
    jz .local_done
    cmp [rax], rdi
    je .local_done
    mov rax, [rax + 24]
    sub qword ptr [rip + fuel], 1
    jnz .search
    jmp fail_limit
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
    cmp eax, E_LET
    je .prop_binding
    cmp eax, E_HAVE
    je .prop_binding
    cmp eax, E_BY
    je .prop_tactic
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
.prop_binding:
    call bind_value
    mov rdi, [rbx + 16]
    call as_prop
    call close_binding
    jmp .prop_done
.prop_tactic:
    mov rdi, [rbx + 16]
    cmp qword ptr [rdi], E_EXACT
    jne fail_prop
    cmp qword ptr [rdi + 16], 0
    jne fail_extra_tactic
    mov rdi, [rdi + 8]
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

# Check the value in the old scope. A let-bound proposition is an alias
# for its actual formula, never a new proposition variable. An opaque
# have-bound proposition would need a fresh identity and scope checks.
bind_value:
    guard
    push rbx
    push r12
    mov rbx, rdi
    mov rdi, [rbx + 24]
    test rdi, rdi
    jz .infer_value
    cmp qword ptr [rdi], E_SORT
    je .prop_alias
    call as_prop
    mov r12, rax
    mov rdi, [rbx + 40]
    mov rsi, r12
    call check_proof
    mov rsi, r12
    jmp .proof_value
.infer_value:
    mov rdi, [rbx + 40]
    cmp qword ptr [rdi], E_BY
    jne .infer_rhs
    # A term-level binding can learn the expected type of a 'by' block
    # from its body. A tactic declaration must finish before the next step.
    call fresh_meta
    mov rsi, rax
    cmp qword ptr [rbx], E_TACTIC_LET
    jb .proof_value
    mov r12, rax
    mov rdi, [rbx + 40]
    mov rsi, rax
    call check_proof
    mov rsi, r12
    jmp .proof_value
.infer_rhs:
    call infer
    mov rsi, rax
    lea rcx, [rip + sort_prop]
    cmp rax, rcx
    je .prop_alias
.proof_value:
    xor edx, edx
    jmp .publish_local
.prop_alias:
    cmp qword ptr [rbx], E_LET
    je .alias_value
    cmp qword ptr [rbx], E_TACTIC_LET
    jne fail_type
.alias_value:
    mov rdi, [rbx + 40]
    call as_prop
    mov rdx, rax
    lea rsi, [rip + sort_prop]
.publish_local:
    mov rdi, [rbx + 8]
    call push_local
    pop r12
    pop rbx
    ret

# Pop first, so a postponed proof cannot use its own name or any locals
# from its continuation. Preserve the type inferred for the body in rax.
close_binding:
    call pop_local
    cmp qword ptr [rbx], E_LET
    je .check_deferred
    cmp qword ptr [rbx], E_HAVE
    jne .closed
.check_deferred:
    cmp qword ptr [rbx + 24], 0
    jne .closed
    mov rdi, [rbx + 40]
    cmp qword ptr [rdi], E_BY
    jne .closed
    push rax
    mov rsi, [rcx + 8]
    call check_proof
    pop rax
.closed:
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
    cmp qword ptr [rbx], E_LET
    je .check_binding
    cmp qword ptr [rbx], E_HAVE
    je .check_binding
    cmp qword ptr [rbx], E_BY
    je .check_tactic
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
.check_scoped_body:
    call check_proof
    call close_binding
    jmp .checked
.check_binding:
    call bind_value
    mov rdi, [rbx + 16]
    mov rsi, r12
    jmp .check_scoped_body
.check_tactic:
    mov rdi, [rbx + 16]
    mov rsi, r12
    call run_script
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

# Allocate (target = rsi, context = current, next = rdx).
new_goal:
    mov rax, [rip + goal_used]
    cmp rax, MAX_AST * 24
    jae fail_limit
    add qword ptr [rip + goal_used], 24
    lea rcx, [rip + goals]
    add rax, rcx
    mov [rax], rsi
    mov rcx, [rip + local_top]
    mov [rax + 8], rcx
    mov [rax + 16], rdx
    ret

# A complete 'by' starts with one goal and must leave none. On return a
# nested proof cannot change the surrounding branch's local environment.
run_script:
    guard
    push qword ptr [rip + local_top]
    push qword ptr [rip + local_used]
    push qword ptr [rip + goal_used]
    xor edx, edx
    call new_goal
    mov rsi, rax
    call run_steps
    test rax, rax
    jnz fail_unsolved_goal
    pop qword ptr [rip + goal_used]
    pop qword ptr [rip + local_used]
    pop qword ptr [rip + local_top]
    ret

# (script, goals) -> remaining goals. Parenthesized tactics see all
# siblings. Focus and all_goals receive isolated singleton lists.
run_steps:
    guard
    push rbx
    mov rbx, rdi
.next_step:
    mov rax, [rbx + 32]
    mov [rip + error_pos], rax
    mov rdi, rbx
    call apply_step
    mov rsi, rax
    mov rbx, [rbx + 16]
    test rbx, rbx
    jnz .next_step
    pop rbx
    ret

# Map over the original list only, splicing each resulting list onto the
# output in order. focus processes just its first element. Bullets and
# braces additionally require their isolated result to be empty.
map_goals:
    guard
    push rbx
    push r12
    push r13
    push 0
    mov rbx, rdi
    mov r12, rsp                       # destination link, initially head
.map_one:
    test rsi, rsi
    jz .map_done
    mov r13, [rsi + 16]
    mov qword ptr [rsi + 16], 0
    mov rdi, [rbx + 8]
    call run_steps
    mov [r12], rax
    test rax, rax
    jz .mapped
    cmp qword ptr [rbx], E_FOCUS
    je fail_unsolved_goal
.map_tail:
    sub qword ptr [rip + fuel], 1
    jz fail_limit
    lea r12, [rax + 16]
    mov rax, [r12]
    test rax, rax
    jnz .map_tail
.mapped:
    mov rsi, r13
    cmp qword ptr [rbx], E_ALL_GOALS
    je .map_one
    mov [r12], rsi
.map_done:
    pop rax
    pop r13
    pop r12
    pop rbx
    ret

# Reorder the actual pending goals, keeping each target with its own
# context. Reduce a decimal Nat modulo the number of goals as we scan it.
rotate_goals:
    test rsi, rsi
    jz .unchanged
    mov r8, rsi
    mov ecx, 1
.rotate_count:
    mov r9, [r8 + 16]
    test r9, r9
    jz .rotate_distance
    sub qword ptr [rip + fuel], 1
    jz fail_limit
    mov r8, r9
    inc rcx
    jmp .rotate_count
.rotate_distance:
    cmp ecx, 1
    je .unchanged
    mov r9, [rdi + 8]
    mov edx, 1                        # default one place
    test r9, r9
    jz .rotate_direction
    xor edx, edx
.rotate_digit:
    sub qword ptr [rip + fuel], 1
    jz fail_limit
    imul eax, edx, 10
    movzx edx, byte ptr [r9]
    lea eax, [rax + rdx - '0']
    xor edx, edx
    div ecx
    inc r9
    cmp r9, [rdi + 24]
    jb .rotate_digit
    test edx, edx
    jz .unchanged
.rotate_direction:
    cmp qword ptr [rdi], E_ROTATE_LEFT
    je .rotate_split
    sub ecx, edx
    mov edx, ecx
.rotate_split:
    mov r9, rsi
.rotate_advance:
    dec edx
    jz .rotate_link
    mov r9, [r9 + 16]
    jmp .rotate_advance
.rotate_link:
    mov rax, [r9 + 16]
    mov [r8 + 16], rsi
    mov qword ptr [r9 + 16], 0
    ret

apply_step:
    guard
    mov eax, [rdi]
    cmp eax, E_ROTATE_LEFT
    je rotate_goals
    cmp eax, E_ROTATE_RIGHT
    je rotate_goals
    cmp eax, E_ALL_GOALS
    je map_goals
    cmp eax, E_PAREN
    je .group_steps
    cmp eax, E_SKIP
    je .unchanged
    cmp eax, E_DONE
    jne .need_goal
    test rsi, rsi
    jnz fail_unsolved_goal
.unchanged:
    mov rax, rsi
    ret
.group_steps:
    mov rdi, [rdi + 8]
    jmp run_steps
.need_goal:
    test rsi, rsi
    jz fail_extra_tactic
    cmp eax, E_FOCUS_MAIN
    je map_goals
    cmp eax, E_FOCUS
    je map_goals
    push rbx
    push r12
    push r13
    push r14
    mov rbx, rdi
    mov r14, rsi
    mov rcx, [r14 + 8]
    mov [rip + local_top], rcx
    mov rax, [r14]
    call resolve_type
    mov r12, rax
    mov eax, [rbx]
    cmp eax, E_EXACT
    je .goal_exact
    cmp eax, E_APPLY
    je .goal_apply
    cmp eax, E_ASSUMPTION
    je .goal_assumption
    cmp eax, E_LAM
    je .goal_intro
    cmp eax, E_TACTIC_LET
    je .goal_binding
    cmp eax, E_TACTIC_HAVE
    je .goal_binding
    cmp eax, E_CONSTRUCTOR
    je .goal_constructor
    cmp qword ptr [r12], Y_OR
    jne fail_type
    cmp eax, E_LEFT
    je .goal_left
    cmp eax, E_RIGHT
    jne fail_type
    mov rsi, [r12 + 16]
    jmp .single_branch
.goal_constructor:
    lea rax, [rip + prop_true]
    cmp r12, rax
    je .consume
    cmp qword ptr [r12], Y_OR
    je .goal_left                     # first constructor is Or.inl
    cmp qword ptr [r12], Y_AND
    je .goal_pair
    cmp qword ptr [r12], Y_IFF
    jne fail_type
    # Iff.intro expects one implication in each direction.
    mov edi, Y_ARROW
    mov rsi, [r12 + 16]
    mov rdx, [r12 + 8]
    call type_node
    mov r13, rax
    mov edi, Y_ARROW
    mov rsi, [r12 + 8]
    mov rdx, [r12 + 16]
    call type_node
    mov rsi, rax
    jmp .two_branches
.goal_pair:
    mov rsi, [r12 + 8]
    mov r13, [r12 + 16]
.two_branches:
    mov [r14], rsi
    mov rsi, r13
    mov rdx, [r14 + 16]
    call new_goal
    mov [r14 + 16], rax
    jmp .keep
.goal_left:
    mov rsi, [r12 + 8]
.single_branch:
    mov [r14], rsi
    jmp .keep
.goal_apply:
    mov rdi, [rbx + 8]
    mov rsi, r12
    mov rdx, [r14 + 16]
    call apply_rule
    jmp .goal_done
.goal_exact:
    mov rdi, [rbx + 8]
    mov rsi, r12
    call check_proof
    jmp .consume
.goal_intro:
    cmp qword ptr [r12], Y_ARROW
    jne fail_type
    mov rdi, [rbx + 8]
    mov rsi, [r12 + 8]
    xor edx, edx
    call push_local
    mov rsi, [r12 + 16]
    jmp .scoped_goal
.goal_binding:
    mov r13, [rip + metas]
    mov rdi, rbx
    call bind_value
    mov rdi, r13
    call check_implicits_until
    mov rsi, r12
.scoped_goal:
    mov rax, [rip + local_top]
    mov [r14 + 8], rax
    mov [r14], rsi
.keep:
    mov rax, r14
    jmp .goal_done
.goal_assumption:
    mov r13, [rip + local_top]
.candidate:
    test r13, r13
    jz fail_type
    mov rdi, [r13 + 8]
    mov r13, [r13 + 24]
    mov rsi, r12
    cmp qword ptr [r12], Y_META
    jne .known_goal
    # For a wholly undetermined proposition, the first proof suffices.
    cmp qword ptr [rdi], Y_SORT
    je .candidate
    call unify_types
    jmp .consume
.known_goal:
    call same_proposition
    test eax, eax
    jz .candidate
.consume:
    mov rax, [r14 + 16]
.goal_done:
    pop r14
    pop r13
    pop r12
    pop rbx
    ret

# Count exposed binders, returning the resolved codomain in rax. Only
# non-dependent arrows and explicit quantification over Prop are present.
binder_count:
    xor r10d, r10d
.count_next:
    guard
    call resolve_type
    cmp qword ptr [rax], Y_ARROW
    je .count_binder
    cmp qword ptr [rax], Y_FORALL
    jne .count_done
.count_binder:
    inc r10d
    mov rax, [rax + 16]
    jmp .count_next
.count_done:
    ret

# apply (term, target, pending siblings): use the initial arity selected
# by Lean.Meta.Apply. Instantiation of a quantified proposition introduces
# a metavariable. An arrow introduces a proof obligation in argument order.
# Only publish the list if the result unifies with the requested target
# and all new proposition parameters have been determined. We do not try
# alternate arities or expose unassigned proposition parameters as goals.
apply_rule:
    guard
    push rbx
    push r12
    push r13
    push r14
    push r15
    push qword ptr [rip + metas]
    push 0
    mov r15, rsp                       # link for the next proof obligation
    mov r12, rsi
    mov r13, rdx
    call infer
    mov rbx, rax
    call binder_count
    mov r14d, r10d
    cmp qword ptr [rax], Y_META
    je .open_binders
    mov rax, r12
    call binder_count
    sub r14d, r10d
    jbe .check_result
.open_binders:
    test r14d, r14d
    jz .check_result
    dec r14d
    mov rax, rbx
    call resolve_type
    mov rbx, rax
    cmp qword ptr [rbx], Y_FORALL
    je .new_parameter
    cmp qword ptr [rbx], Y_ARROW
    jne fail_app
    mov rsi, [rbx + 8]
    xor edx, edx
    call new_goal
    mov [r15], rax
    lea r15, [rax + 16]
    mov rbx, [rbx + 16]
    jmp .open_binders
.new_parameter:
    call fresh_meta
    mov rdi, [rbx + 16]
    mov rsi, [rbx + 8]
    mov rdx, rax
    call instantiate
    mov rbx, rax
    jmp .open_binders
.check_result:
    mov rdi, rbx
    mov rsi, r12
    call unify_types
    mov rdi, [rsp + 8]
    call check_implicits_until
    mov [r15], r13
    pop rax
    add rsp, 8
    pop r15
    pop r14
    pop r13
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
    cmp eax, E_LET
    je .infer_binding
    cmp eax, E_HAVE
    je .infer_binding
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
.infer_binding:
    call bind_value
    mov rdi, [rbx + 16]
    call infer
    call close_binding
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
    jnz .typed_lambda
    # A later application may constrain an unannotated binder. At the
    # declaration boundary every such metavariable must be solved.
    call fresh_meta
.typed_lambda:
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
    call pop_local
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
.close:
    cmp qword ptr [rip + local_top], 0
    je .publish
    call pop_local
    mov rsi, [rcx + 8]
    mov edi, Y_ARROW
    lea rax, [rip + sort_prop]
    cmp rsi, rax
    jne .wrap
    mov rsi, [rcx + 16]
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
