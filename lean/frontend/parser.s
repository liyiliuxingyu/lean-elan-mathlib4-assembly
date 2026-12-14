# SPDX-License-Identifier: Apache-2.0
.intel_syntax noprefix
.include "defs.inc"
.section .bss
.align 16
exprs: .skip MAX_AST * 48
expr_next: .quad 0
# The start of the statement enclosing the current RHS, if any. A new
# line at this indentation ends its argument list.
layout_start: .quad 0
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
    mov eax, [rip + token]
    cmp eax, T_FUN
    je parse_lambda
    cmp eax, T_BY
    je parse_by
    cmp eax, T_LET
    je .term_binding
    cmp eax, T_HAVE
    je .term_binding
    parse_infix parse_arrow_domain, T_ARROW, E_ARROW, parse_arrow
.term_binding:
    xor edi, edi
    jmp parse_binding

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
    mov rdi, [rip + layout_start]
    test rdi, rdi
    jz .separated
    call layout_break
    test eax, eax
    jnz .app_done
.separated:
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

# Compare columns only for separate lines. Return 1 for a sibling, -1 for
# a dedent, and 0 for an argument on the same line or a continuation.
layout_break:
    mov rcx, [rip + previous_end]
    mov rdx, [rip + token_start]
.gap:
    cmp rcx, rdx
    jae .continuation
    inc rcx
    cmp byte ptr [rcx-1], 10
    jne .gap
    lea r8, [rip + source]
    call .column
    mov r9, rax
    mov rdi, rdx
    call .column
    cmp rax, r9
    je .sibling
    jb .dedent
.continuation:
    xor eax, eax
    ret
.sibling:
    mov eax, 1
    ret
.dedent:
    mov eax, -1
    ret
.column:
    xor eax, eax
.back:
    cmp rdi, r8
    jbe .column_done
    dec rdi
    cmp byte ptr [rdi], 10
    je .column_done
    sub qword ptr [rip + fuel], 1
    jz fail_limit
    # Count Unicode codepoints, skipping UTF-8 continuation bytes.
    mov cl, [rdi]
    and cl, 0xc0
    cmp cl, 0x80
    je .back
    inc rax
    jmp .back
.column_done:
    ret

statement_separator:
    cmp dword ptr [rip + token], T_SEMI
    je next_token
    call layout_break
    cmp eax, 1
    jne fail_syntax
    ret

# Each local binding stores its name, body, optional annotation and RHS
# in slots 8, 16, 24 and 40. In tactic mode rdi is the first tactic's
# start. The next statement is parsed as a tactic instead of a term.
parse_binding:
    guard
    push rbx
    push r12
    push r13
    mov r12, rdi
    mov edi, E_LET
    cmp dword ptr [rip + token], T_LET
    je .allocate_binding
    mov edi, E_HAVE
.allocate_binding:
    xor esi, esi
    xor edx, edx
    call new_expr
    mov rbx, rax
    call next_token
    mov eax, [rip + token]
    cmp eax, T_ID
    je .named_binding
    cmp eax, T_ANON
    je .named_binding
    cmp qword ptr [rbx], E_HAVE
    jne fail_syntax
    mov rax, [rip + word_this]
    mov [rbx + 8], rax
    jmp .binding_annotation
.named_binding:
    mov rax, [rip + token_name]
    mov [rbx + 8], rax
    call next_token
.binding_annotation:
    cmp dword ptr [rip + token], T_COLON
    jne .binding_value
    call next_token
    call parse_expr
    mov [rbx + 24], rax
.binding_value:
    expect T_ASSIGN
    mov r13, [rip + layout_start]
    mov rax, [rbx + 32]
    test r12, r12
    cmovnz rax, r12
    mov [rip + layout_start], rax
    call parse_expr
    mov [rbx + 40], rax
    mov rdi, [rip + layout_start]
    mov [rip + layout_start], r13
    test r12, r12
    jz .term_body
    add qword ptr [rbx], E_TACTIC_LET - E_LET
    jmp .bound
.term_body:
    call statement_separator
    call parse_expr
    mov [rbx + 16], rax
.bound:
    mov rax, rbx
    mov rdx, rbx
    pop r13
    pop r12
    pop rbx
    ret

# The continuation of every tactic lives at +16. Exact terms and focused
# scripts live at +8. The checker consumes these nodes in goal order, so
# parsing does not need to predict a constructor's arity. Tactic names
# remain ordinary identifiers in term positions.
parse_by:
    push rbx
    mov edi, E_BY
    xor esi, esi
    xor edx, edx
    call new_expr
    mov rbx, rax
    call next_token
    mov rdi, [rip + token_start]
    call parse_tactic
    mov [rbx + 16], rax
    mov rax, rbx
    pop rbx
    ret
# A sequence consists of left-associated chains interspersed with
# separators. Each step returns a head/tail pair, since one "intro" may
# expand to several binders. Keep these together on either side of <;>.
parse_tactic:
    guard
    push rbx
    push r12
    push r13
    mov r12, rdi
    call parse_chain
    mov rbx, rax
    mov r13, rdx
.following:
    cmp dword ptr [rip + token], T_SEMI
    je .explicit_separator
    mov rdi, r12
    call layout_break
    cmp eax, 1
    jne .script_done
    jmp .next_statement
.explicit_separator:
    call next_token
    # Lean permits a final semicolon before a dedent or closing delimiter.
    mov rdi, r12
    call layout_break
    test eax, eax
    js .script_done
.next_statement:
    mov eax, [rip + token]
    # A trailing ';' in a focused script may be followed by the
    # enclosing script's separator. Leave that second ';' untouched.
    cmp eax, T_SEMI
    je .script_done
    cmp eax, T_EOF
    je .script_done
    cmp eax, T_THEOREM
    je .script_done
    cmp eax, T_RP
    je .script_done
    cmp eax, T_RBRACE
    je .script_done
    cmp eax, T_COLON
    je .script_done
    mov rdi, r12
    call parse_chain
    mov [r13 + 16], rax
    mov r13, rdx
    jmp .following
.script_done:
    mov rax, rbx
    pop r13
    pop r12
    pop rbx
    ret

# Init/Tactics.lean defines x <;> y as focus (x; all_goals y).
# Keeping the focus node is essential when siblings were already pending.
parse_chain:
    guard
    push rbx
    push r12
    push r13
    mov r12, rdi
    call parse_step
.chain_next:
    cmp dword ptr [rip + token], T_ANDTHEN
    jne .chain_done
    mov rsi, rax
    mov r13, rdx
    mov edi, E_FOCUS_MAIN
    xor edx, edx
    call new_expr
    mov rbx, rax
    mov edi, E_ALL_GOALS
    xor esi, esi
    xor edx, edx
    call new_expr
    mov [r13 + 16], rax
    mov r13, rax
    call next_token
    mov rdi, r12
    call parse_step
    mov [r13 + 8], rax
    mov rax, rbx
    mov rdx, rbx
    jmp .chain_next
.chain_done:
    pop r13
    pop r12
    pop rbx
    ret

parse_step:
    guard
    mov eax, [rip + token]
    cmp eax, T_LET
    je parse_binding
    cmp eax, T_HAVE
    je parse_binding
    cmp eax, T_BULLET
    je .focus
    cmp eax, T_LBRACE
    je .focus
    cmp eax, T_LP
    je .paren_tactics
    cmp eax, T_ID
    jne fail_syntax
    mov rax, [rip + token_name]
    cmp rax, [rip + word_intro]
    je .intro
    mov ecx, E_EXACT
    cmp rax, [rip + word_exact]
    je .statement
    mov ecx, E_CONSTRUCTOR
    cmp rax, [rip + word_constructor]
    je .statement
    mov ecx, E_LEFT
    cmp rax, [rip + field_left]
    je .statement
    mov ecx, E_RIGHT
    cmp rax, [rip + field_right]
    je .statement
    mov ecx, E_ALL_GOALS
    cmp rax, [rip + word_all_goals]
    je .statement
    mov ecx, E_FOCUS_MAIN
    cmp rax, [rip + word_focus]
    je .statement
    mov ecx, E_SKIP
    cmp rax, [rip + word_skip]
    je .statement
    mov ecx, E_DONE
    cmp rax, [rip + word_done]
    je .statement
    mov ecx, E_ROTATE_LEFT
    cmp rax, [rip + word_rotate_left]
    je .statement
    mov ecx, E_ROTATE_RIGHT
    cmp rax, [rip + word_rotate_right]
    je .statement
    mov ecx, E_APPLY
    cmp rax, [rip + word_apply]
    je .statement
    mov ecx, E_ASSUMPTION
    cmp rax, [rip + word_assumption]
    jne fail_syntax
    jmp .statement
.paren_tactics:
    mov ecx, E_PAREN
    jmp .statement
.focus:
    mov ecx, E_FOCUS
.statement:
    push rbx
    push r12
    push r13
    mov r12, rdi
    mov r13d, [rip + token]
    mov edi, ecx
    xor esi, esi
    xor edx, edx
    call new_expr
    mov rbx, rax
    call next_token
    cmp qword ptr [rbx], E_EXACT
    je .exact
    cmp qword ptr [rbx], E_APPLY
    je .exact
    cmp qword ptr [rbx], E_ROTATE_LEFT
    jae .rotation
    cmp qword ptr [rbx], E_FOCUS
    jb .step_done
    cmp qword ptr [rbx], E_PAREN
    ja .step_done
    cmp r13d, T_LP
    je .child
    cmp r13d, T_LBRACE
    je .child
    # A bullet after ';' may be far to the right of this script's
    # column. A child on the next line must indent past the script.
    mov rdi, r12
    call layout_break
    test eax, eax
    js fail_syntax
    jz .check_brace
    cmp r13d, T_BULLET
    je fail_syntax
.check_brace:
    # A bracketed tacticSeq ends at its own closing brace. The following
    # semicolon belongs to the outer sequence, notably in focus { ... }; t.
    cmp dword ptr [rip + token], T_LBRACE
    jne .child
    mov rdi, [rip + token_start]
    call parse_step
    mov [rbx + 8], rax
    jmp .step_done
.child:
    mov rdi, [rip + token_start]
    call parse_tactic
    mov [rbx + 8], rax
    cmp r13d, T_LP
    jne .not_paren
    expect T_RP
    jmp .step_done
.not_paren:
    cmp r13d, T_LBRACE
    jne .step_done
    expect T_RBRACE
    jmp .step_done
.rotation:
    cmp dword ptr [rip + token], T_NUM
    jne .step_done
    # Preserve the decimal spelling rather than truncating to 64 bits.
    mov rax, [rip + token_start]
    mov [rbx + 8], rax
    mov rax, [rip + cursor]
    mov [rbx + 24], rax
    call next_token
    jmp .step_done
.exact:
    mov r13, [rip + layout_start]
    mov [rip + layout_start], r12
    call parse_expr
    mov [rip + layout_start], r13
    mov [rbx + 8], rax
.step_done:
    mov rax, rbx
    mov rdx, rbx
    pop r13
    pop r12
    pop rbx
    ret
.intro:
    push rbx
    push r12
    push r13
    mov r12, rdi
    xor ebx, ebx
    call next_token
.intro_next:
    mov rdi, r12
    call layout_break
    test eax, eax
    jnz .intro_end
    mov eax, [rip + token]
    cmp eax, T_ID
    je .intro_binder
    cmp eax, T_ANON
    jne .intro_end
.intro_binder:
    call bare_binder
    test rbx, rbx
    jz .intro_first
    mov [r13 + 16], rax
    jmp .intro_link
.intro_first:
    mov rbx, rax
.intro_link:
    mov r13, rax
    jmp .intro_next
.intro_end:
    test rbx, rbx
    jnz .intro_body
    # A bare intro still introduces one hypothesis, inaccessible by name.
    mov edi, E_LAM
    xor esi, esi
    xor edx, edx
    call new_expr
    mov [rax + 40], rax
    mov rbx, rax
    mov r13, rax
.intro_body:
    mov rax, rbx
    mov rdx, r13
    pop r13
    pop r12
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
