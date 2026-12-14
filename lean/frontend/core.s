# SPDX-License-Identifier: Apache-2.0
# Parse the constant-free fragment straight into owned Lean 4.19 Exprs.
# A binding stack maps interned source names to de Bruijn indices. The
# constructor stack owns every partial tree, including on a lexical error.
.intel_syntax noprefix
.include "defs.inc"
.include "core.inc"
.bss
.align 16
scope_size: .quad 0
scope: .skip MAX_LOCALS * 8
node_count: .quad 0
nodes: .skip MAX_LOCALS * 8
# Measure occurrences in the expanded tree, even for shared subtrees.
# Popping constructor operands accumulates their sizes into child_cost.
node_costs: .skip MAX_LOCALS * 8
child_cost: .quad 0
file_cost: .quad 0
# A published slot owns the closed value and stores its expansion size.
# The intern table bounds the number of distinct declarations.
definition_count: .quad 0
definitions: .skip (MAX_NAMES / 2) * 16
.section .rodata
internal: .ascii "lean-core-check: internal ownership error\n"
.equ internal_size, . - internal
.text
.globl check_file, core_cleanup

# One entry owns one reference. All consuming constructor calls pop their
# operands immediately before the call and immediately publish its result.
put_node:
    mov r10, [rip + node_count]
    cmp r10, MAX_LOCALS
    jae .overflow
    lea r11, [rip + nodes]
    mov [r11 + r10*8], rax
    mov r9, [rip + child_cost]
    mov qword ptr [rip + child_cost], 0
    inc r9
    lea r11, [rip + node_costs]
    mov [r11 + r10*8], r9
    inc qword ptr [rip + node_count]
    ret
.overflow:
    push rax
    mov rdi, rax
    call lean_dec
    jmp fail_limit
take_node:
    mov r10, [rip + node_count]
    test r10, r10
    jz .internal
    dec r10
    mov [rip + node_count], r10
    lea r11, [rip + nodes]
    mov rax, [r11 + r10*8]
    lea r11, [rip + node_costs]
    mov r9, [r11 + r10*8]
    add [rip + child_cost], r9
    ret

release_nodes:
    push rbx
.release:
    cmp qword ptr [rip + node_count], 0
    je .released
    call take_node
    mov rdi, rax
    call lean_dec
    jmp .release
.released:
    mov qword ptr [rip + child_cost], 0
    pop rbx
    ret

# Both EOF and the common error path release all earlier definitions.
# Dropping newer owners first keeps all referenced older entries live.
core_cleanup:
    push rbx
    call release_nodes
    lea rbx, [rip + definitions]
.drop_def:
    mov rax, [rip + definition_count]
    test rax, rax
    jz .check_live
    dec rax
    mov [rip + definition_count], rax
    shl rax, 4
    mov rdi, [rbx + rax]
    call lean_dec
    jmp .drop_def
.check_live:
    call asm_live_objects
    test rax, rax
    jnz .internal
    pop rbx
    ret
.internal:
    mov eax, 1
    mov edi, 2
    lea rsi, [rip + internal]
    mov edx, internal_size
    syscall
    mov eax, 60
    mov edi, 3
    syscall

# Name 0 is inaccessible. Even an ordinary arrow adds a de Bruijn binder.
push_scope:
    mov rax, [rip + scope_size]
    cmp rax, MAX_LOCALS
    jae fail_limit
    lea rcx, [rip + scope]
    mov [rcx + rax*8], rdi
    inc qword ptr [rip + scope_size]
    ret

binder_name:
    mov eax, [rip + token]
    cmp eax, T_ID
    je .named
    cmp eax, T_ANON
    jne fail_syntax
    xor eax, eax
    ret
.named:
    mov rax, [rip + token_name]
    ret

# Parse '(x : A)' or a single unparenthesized 'x : A'. The domain
# is checked in the outer scope. Keep its Expr for the enclosing binder.
parse_binder:
    guard
    push rbx
    push r12
    push r13
    mov r12d, [rip + token]
    cmp r12d, T_LP
    jne .name
    call next_token
.name:
    call binder_name
    mov rbx, rax
    call next_token
    expect T_COLON
    call parse_expr
    cmp r12d, T_LP
    jne .extend
    expect T_RP
.extend:
    mov rdi, rbx
    call push_scope
    pop r13
    pop r12
    pop rbx
    ret

# Both quantification and abstraction permit a sequence of typed binders.
# EDI is T_FORALL or T_FUN. All native binder names are anonymous because
# every reference in the body is already an index.
parse_telescope:
    guard
    push rbx
    push r12
    push r13
    mov ebx, edi
    mov r12, [rip + scope_size]
.more:
    mov r13d, [rip + token]
    call parse_binder
    cmp r13d, T_LP
    jne .separator
    cmp dword ptr [rip + token], T_LP
    je .more
.separator:
    cmp ebx, T_FUN
    je .lambda_sep
    expect T_COMMA
    jmp .body
.lambda_sep:
    expect T_FAT
.body:
    call parse_expr
.wrap:
    call make_binder
    cmp [rip + scope_size], r12
    jne .wrap
    pop r13
    pop r12
    pop rbx
    ret

# EBX selects forall or lambda. These steps never look up source names.
make_binder:
    push rbx
    dec qword ptr [rip + scope_size]
    call take_node
    mov rdx, rax
    call take_node
    mov rsi, rax
    mov edi, 1
    xor ecx, ecx
    cmp ebx, T_FUN
    je .lambda
    call lean_expr_mk_forall
    jmp .bound
.lambda:
    call lean_expr_mk_lambda
.bound:
    call put_node
    pop rbx
    ret

parse_let:
    guard
    push rbx
    call next_token
    call binder_name
    mov rbx, rax
    call next_token
    expect T_COLON
    call parse_expr
    expect T_ASSIGN
    call parse_expr
    expect T_SEMI
    mov rdi, rbx
    call push_scope
    call parse_expr
    dec qword ptr [rip + scope_size]
    call take_node
    mov rcx, rax
    call take_node
    mov rdx, rax
    call take_node
    mov rsi, rax
    mov edi, 1
    call lean_expr_mk_let
    call put_node
    pop rbx
    ret

# Decide whether an initial '(' opens an explicitly bound arrow domain.
# A typed ascription is outside the fragment. Restore the complete LP
# lookahead so ordinary parenthesized applications can use the same lexer.
is_bound_arrow:
    push rbx
    push r12
    push r13
    mov rbx, [rip + token_start]
    mov r12, [rip + previous_end]
    xor r13d, r13d
    call next_token
    cmp dword ptr [rip + token], T_ID
    je .maybe_binder
    cmp dword ptr [rip + token], T_ANON
    jne .restore
.maybe_binder:
    call next_token
    cmp dword ptr [rip + token], T_COLON
    sete r13b
.restore:
    mov [rip + cursor], rbx
    call next_token
    mov [rip + previous_end], r12
    mov eax, r13d
    pop r13
    pop r12
    pop rbx
    ret

parse_expr:
    guard
    mov eax, [rip + token]
    cmp eax, T_LET
    je parse_let
    push rbx
    mov ebx, eax
    cmp eax, T_FUN
    je .telescope
    cmp eax, T_FORALL
    je .telescope
    cmp eax, T_LP
    jne .ordinary
    call is_bound_arrow
    test eax, eax
    jz .ordinary
    call parse_binder
    jmp .arrow
.telescope:
    call next_token
    mov edi, ebx
    pop rbx
    jmp parse_telescope
.ordinary:
    call parse_atom
.arguments:
    mov eax, [rip + token]
    cmp eax, T_ID
    je .apply
    cmp eax, T_LP
    je .apply
    cmp eax, T_TYPE
    je .apply
    cmp eax, T_SORT
    je .apply
    cmp eax, T_PROP
    jne .after_app
.apply:
    mov rax, [rip + token_start]
    cmp rax, [rip + previous_end]
    je fail_syntax
    call parse_atom
    call take_node
    mov rsi, rax
    call take_node
    mov rdi, rax
    call lean_expr_mk_app
    call put_node
    # The parser loops over the application spine. Bound its depth before
    # it can outgrow the native checker and object-release recursion.
    cmp byte ptr [rax + 28], 255
    je fail_limit
    jmp .arguments
.after_app:
    cmp eax, T_ARROW
    jne .expr_done
    xor edi, edi
    call push_scope
.arrow:
    expect T_ARROW
    call parse_expr
    mov ebx, T_FORALL
    call make_binder
.expr_done:
    pop rbx
    ret

parse_atom:
    guard
    push rbx
    mov eax, [rip + token]
    cmp eax, T_LP
    je .paren
    cmp eax, T_ID
    je .var
    xor ebx, ebx
    cmp eax, T_PROP
    je .prop
    cmp eax, T_TYPE
    je .type
    cmp eax, T_SORT
    jne fail_syntax
    call next_token
    cmp dword ptr [rip + token], T_NUM
    jne fail_syntax
    jmp .number
.type:
    call next_token
    mov ebx, 1
    cmp dword ptr [rip + token], T_NUM
    jne .universe
.number:
    # Re-read the digits with a bound: token_number can wrap at 2^64.
    mov rcx, [rip + token_start]
    xor eax, eax
.digit:
    imul eax, eax, 10
    movzx edx, byte ptr [rcx]
    lea eax, [rax + rdx - '0']
    cmp eax, 1024
    ja fail_limit
    inc rcx
    cmp rcx, [rip + cursor]
    jb .digit
    add ebx, eax
    cmp ebx, 1024
    ja fail_limit
.prop:
    call next_token
.universe:
    mov [rip + child_cost], rbx        # one Level.succ for each step
    sub [rip + fuel], rbx
    jbe fail_limit
    mov edi, 1
    test ebx, ebx
    jz .sort
.succ:
    call lean_level_mk_succ
    mov rdi, rax
    dec ebx
    jnz .succ
.sort:
    call lean_expr_mk_sort
    jmp .node
.var:
    mov rcx, [rip + scope_size]
    lea rsi, [rip + scope]
    mov rdx, [rip + token_name]
    xor edi, edi
.lookup:
    test rcx, rcx
    jz .global
    dec rcx
    cmp [rsi + rcx*8], rdx
    je .found
    inc edi
    sub qword ptr [rip + fuel], 1
    jz fail_limit
    jmp .lookup
.global:
    # Local binders shadow global names. Interned 0 means undefined, 1
    # denotes a pre-existing Init name, and a pointer is an already checked
    # entry. Its value is closed, so no index lifting or copying is needed.
    mov rbx, [rdx + 24]
    cmp rbx, 1
    jbe .unknown
    mov rax, [rbx + 8]
    dec rax                            # put_node charges the root once
    mov [rip + child_cost], rax
    mov rdi, [rbx]
    call lean_inc
    mov rax, [rbx]
    jmp .publish_atom
.unknown:
    mov rax, [rip + token_start]
    mov [rip + error_pos], rax
    jmp fail_scope
.found:
    lea edi, [rdi*2 + 1]
    call lean_expr_mk_bvar
.publish_atom:
    call put_node
    call next_token
    jmp .atom_done
.paren:
    call next_token
    call parse_expr
    expect T_RP
    jmp .atom_done
.node:
    call put_node
.atom_done:
    pop rbx
    ret

# A declaration telescope (A : Type) (x : A) binds names on both sides
# of ':='. Share each domain between the resulting forall and lambda.
parse_decl:
    guard
    push rbx
    push r12
    push r13
    push r14
    push r15
    cmp dword ptr [rip + token], T_LP
    jne .judgment
    call parse_binder
    call parse_decl
    dec qword ptr [rip + scope_size]
    call take_node
    mov rbx, rax                      # body
    mov r14, r9                       # save body size for the lambda
    mov qword ptr [rip + child_cost], 0
    call take_node
    mov r12, rax                      # result type
    call take_node
    mov r13, rax                      # domain
    mov r15, r9                       # count the domain in both trees
    mov rdi, rax
    call lean_inc
    mov edi, 1
    mov rsi, r13
    mov rdx, r12
    xor ecx, ecx
    call lean_expr_mk_forall
    call put_node
    add r14, r15
    mov [rip + child_cost], r14
    mov edi, 1
    mov rsi, r13
    mov rdx, rbx
    xor ecx, ecx
    call lean_expr_mk_lambda
    call put_node
    jmp .decl_done
.judgment:
    expect T_COLON
    call parse_expr
    expect T_ASSIGN
    mov rax, [rip + token_start]
    mov [rip + error_pos], rax
    call parse_expr
.decl_done:
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    ret

check_file:
    push rbx
.next:
    xor ebx, ebx
    mov eax, [rip + token]
    cmp eax, T_EOF
    je .done
    cmp eax, T_EXAMPLE
    je .example
    expect T_DEF
    cmp dword ptr [rip + token], T_ID
    jne fail_syntax
    mov rbx, [rip + token_name]
    cmp qword ptr [rbx + 24], 0
    jne fail_duplicate
    # The current name remains unresolved until the kernel accepts it.
.example:
    call next_token
    call parse_decl
    cmp qword ptr [rip + scope_size], 0
    jne .internal
    cmp qword ptr [rip + node_count], 2
    jne .internal
    # Count full tree occurrences in O(source size) before kernel entry.
    # Every earlier value costs at most CORE_DECL_LIMIT, and a 1 MiB
    # source can therefore never overflow the 64-bit counters.
    mov rax, [rip + node_costs]
    add rax, [rip + node_costs + 8]
    cmp rax, CORE_DECL_LIMIT
    ja fail_limit
    add [rip + file_cost], rax
    cmp qword ptr [rip + file_cost], CORE_FILE_LIMIT
    ja fail_limit
    mov rdi, [rip + nodes + 8]
    mov rsi, [rip + nodes]
    call asm_core_check
    test eax, eax
    jz fail_type
    test rbx, rbx
    jz .discard
    # Transfer the checked value's reference to the definition table. The
    # name becomes visible only now, while its type can be discarded.
    mov rax, [rip + definition_count]
    cmp rax, MAX_NAMES / 2
    jae fail_limit
    shl rax, 4
    lea rcx, [rip + definitions]
    add rcx, rax
    mov rax, [rip + nodes + 8]
    mov [rcx], rax
    mov rax, [rip + node_costs + 8]
    mov [rcx + 8], rax
    mov [rbx + 24], rcx
    inc qword ptr [rip + definition_count]
    dec qword ptr [rip + node_count]
.discard:
    call release_nodes
    jmp .next
.done:
    call core_cleanup
    pop rbx
    ret
.section .note.GNU-stack,"",@progbits
