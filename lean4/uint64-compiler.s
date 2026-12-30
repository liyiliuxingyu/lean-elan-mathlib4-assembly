# SPDX-License-Identifier: Apache-2.0
.intel_syntax noprefix
.include "defs.inc"

# Compile Lean UInt64 definitions to SysV functions; export the final entry.
# Each operand emits one stack word. A binary operator replaces the top
# two words by their result. Each generated frame saves its incoming arguments.
.section .bss
.align 8
parameters: .skip 6 * 8
parameter_count: .quad 0
definition_count: .quad 0
active_name: .quad 0
branch_count: .quad 0
# Each declared name points to its (function index, arity) record after its
# body has been checked. The current and later functions remain out of scope.
.equ MAX_U64_DEFINITIONS, 8192
definitions: .skip MAX_U64_DEFINITIONS * 16
output_used: .quad 0
.equ OUTPUT_LIMIT, 4 * 1024 * 1024
generated: .skip OUTPUT_LIMIT + 1     # one extra byte detects oversize assembly input
.section .rodata
preamble: .asciz ".intel_syntax noprefix\n.text\n"
symbol_prefix: .asciz ".Llean_u64_"
entry: .asciz ":\n    push rbp\n    mov rbp, rsp\n"
save0: .asciz "    push rdi\n"
save1: .asciz "    push rsi\n"
save2: .asciz "    push rdx\n"
save3: .asciz "    push rcx\n"
save4: .asciz "    push r8\n"
save5: .asciz "    push r9\n"
epilogue: .asciz "    pop rax\n    leave\n    ret\n"
.ifdef WIN64
# Expose a real Win64 function. Calls between private labels still use the
# compiler's register convention. Save both extra nonvolatile registers and
# reserve 32 bytes of home space plus 8 bytes for call alignment. Never read
# past the caller's argument list for definitions with fewer than six inputs.
export_last:
    .ascii ".globl lean_u64_eval\n.seh_proc lean_u64_eval\nlean_u64_eval:\n"
    .ascii "    push rdi\n    .seh_pushreg rdi\n    push rsi\n    .seh_pushreg rsi\n"
    .ascii "    sub rsp, 40\n    .seh_stackalloc 40\n    .seh_endprologue\n"
    .ascii "    mov rdi, rcx\n    mov rsi, rdx\n"
    .asciz "    mov rdx, r8\n    mov rcx, r9\n"
win_fifth:  .asciz "    mov r8, [rsp+96]\n"
win_sixth:  .asciz "    mov r9, [rsp+104]\n"
win_call:   .asciz "    call "
finish: .asciz "\n    add rsp, 40\n    pop rsi\n    pop rdi\n    ret\n.seh_endproc\n"
.else
export_last: .asciz ".globl lean_u64_eval\n.type lean_u64_eval,@function\n.set lean_u64_eval, "
finish: .asciz "\n.size lean_u64_eval, .-lean_u64_eval\n.section .note.GNU-stack,\"\",@progbits\n"
.endif
arg0: .asciz "    push qword ptr [rbp-8]\n"
arg1: .asciz "    push qword ptr [rbp-16]\n"
arg2: .asciz "    push qword ptr [rbp-24]\n"
arg3: .asciz "    push qword ptr [rbp-32]\n"
arg4: .asciz "    push qword ptr [rbp-40]\n"
arg5: .asciz "    push qword ptr [rbp-48]\n"
pop0: .asciz "    pop rdi\n"
pop1: .asciz "    pop rsi\n"
pop2: .asciz "    pop rdx\n"
pop3: .asciz "    pop rcx\n"
pop4: .asciz "    pop r8\n"
pop5: .asciz "    pop r9\n"
.align 4
save_ops: .long save0-save_ops,save1-save_ops,save2-save_ops,save3-save_ops,save4-save_ops,save5-save_ops
arg_ops: .long arg0-arg_ops,arg1-arg_ops,arg2-arg_ops,arg3-arg_ops,arg4-arg_ops,arg5-arg_ops
pop_ops: .long pop0-pop_ops,pop1-pop_ops,pop2-pop_ops,pop3-pop_ops,pop4-pop_ops,pop5-pop_ops
# The caller may hold an odd or even number of intermediate values. Align
# each actual call and save its old stack pointer above the callee's frame.
call_prep:
    .asciz "    mov r11, rsp\n    and rsp, -16\n    sub rsp, 16\n    mov [rsp], r11\n    call "
call_end: .asciz "\n    mov rsp, [rsp]\n    push rax\n"
local_prefix: .asciz "    push qword ptr [rbp-0x"
local_suffix: .asciz "]\n"
close_let: .asciz "    pop rax\n    mov [rsp], rax\n"
compare_op: .asciz "    pop r10\n    pop rax\n    cmp rax, r10\n"
# Jump over the true branch on the inverse *unsigned* comparison.
false_eq: .asciz "    jne "
false_ne: .asciz "    je "
false_lt: .asciz "    jae "
false_le: .asciz "    ja "
false_gt: .asciz "    jbe "
false_ge: .asciz "    jb "
.align 4
false_jumps:
    .long false_eq-false_jumps, false_ne-false_jumps, false_lt-false_jumps
    .long false_le-false_jumps, false_gt-false_jumps, false_ge-false_jumps
else_prefix: .asciz ".Llean_u64_else_"
join_prefix: .asciz ".Llean_u64_join_"
jump: .asciz "    jmp "
end_label: .asciz ":\n"
end_jump: .asciz "\n"
immediate: .asciz "    movabs rax, 0x"
push_rax: .asciz "\n    push rax\n"
add_op: .asciz "    pop r10\n    pop rax\n    add rax, r10\n    push rax\n"
sub_op: .asciz "    pop r10\n    pop rax\n    sub rax, r10\n    push rax\n"
mul_op: .asciz "    pop r10\n    pop rax\n    imul rax, r10\n    push rax\n"
neg_op: .asciz "    pop rax\n    neg rax\n    push rax\n"
bit_or_op: .asciz "    pop rax\n    or [rsp], rax\n"
bit_xor_op: .asciz "    pop rax\n    xor [rsp], rax\n"
bit_and_op: .asciz "    pop rax\n    and [rsp], rax\n"
complement_op: .asciz "    not qword ptr [rsp]\n"
# UInt64 reduces shift counts modulo 64, as does the 64-bit x86 shift by CL.
shl_op: .asciz "    pop rcx\n    shl qword ptr [rsp], cl\n"
shr_op: .asciz "    pop rcx\n    shr qword ptr [rsp], cl\n"
# Use the hardware unsigned dividend in RDX:RAX after guarding division by zero.
div_op:
    .ascii "    pop r10\n    pop rax\n    test r10, r10\n    jz 1f\n"
    .ascii "    xor edx, edx\n    div r10\n    jmp 2f\n"
    .asciz "1:  xor eax, eax\n2:  push rax\n"
mod_op:
    .ascii "    pop r10\n    pop rax\n    test r10, r10\n    jz 1f\n"
    .ascii "    xor edx, edx\n    div r10\n    mov rax, rdx\n"
    .asciz "1:  push rax\n"
.align 4
# Indexed by token - T_ADD. Priorities are from Lean v4.19.0 Init/Notation.
.macro binary_op priority, emitter, check_size=0
    .short \priority, \check_size
    .long \emitter-binary_ops
.endm
binary_ops:
    binary_op 65, add_op
    binary_op 65, sub_op, 1
    binary_op 70, mul_op
    binary_op 70, div_op, 1
    binary_op 70, mod_op, 1
    binary_op 55, bit_or_op
    binary_op 58, bit_xor_op
    binary_op 60, bit_and_op
    binary_op 75, shl_op
    binary_op 75, shr_op
hex: .ascii "0123456789abcdef"
.ifdef U64_FROM_C
.ifdef C_SCALAR
write_failure: .ascii "lean-c-scalar: output error\n"
.else
write_failure: .ascii "lean-c-u64: output error\n"
.endif
.else
write_failure: .ascii "lean-u64-compile: output error\n"
.endif
.equ WRITE_FAILURE_LEN, .-write_failure

.text
.globl check_file
.type check_file,@function
check_file:
    push rbx
    push r14
    push r15
    lea rsi, [rip+preamble]
    call emit_text
.ifdef U64_FROM_C
    call .Lcu_function
.else
.definition:
    expect T_DEF
    cmp dword ptr [rip+token], T_ID
    jne fail_syntax
    mov rax, [rip+token_name]
    cmp qword ptr [rax+24], 0           # default Init already declares this name
    jne fail_duplicate
    mov [rip+active_name], rax
    mov qword ptr [rip+parameter_count], 0
    cmp qword ptr [rip+definition_count], MAX_U64_DEFINITIONS
    jae fail_limit
    call next_token
.parameter_group:
    cmp dword ptr [rip+token], T_LP
    jne .result
    call next_token
.parameter:
    cmp dword ptr [rip+token], T_ID
    jne fail_syntax
    mov rcx, [rip+parameter_count]
    cmp ecx, 6
    jae fail_limit
    lea rdi, [rip+parameters]
    mov rax, [rip+token_name]
    mov [rdi+rcx*8], rax
    inc qword ptr [rip+parameter_count]
    call next_token
    cmp dword ptr [rip+token], T_ID
    je .parameter
    expect T_COLON
    expect T_UINT64
    expect T_RP
    jmp .parameter_group
.result:
    expect T_COLON
    expect T_UINT64
    expect T_ASSIGN
    mov rdx, [rip+definition_count]
    call emit_symbol
    lea rsi, [rip+entry]
    call emit_text
    xor ebx, ebx
.save_parameters:
    cmp rbx, [rip+parameter_count]
    je .body
    lea rsi, [rip+save_ops]
    movsxd rax, dword ptr [rsi+rbx*4]
    add rsi, rax
    call emit_text
    inc ebx
    jmp .save_parameters
.body:
    # R14 counts generated stack words below RBP *before* the expression.
    # R15 links in-scope (name, word index, predecessor) records on the
    # compiler stack. Neither is a register used by the generated code.
    mov r14, [rip+parameter_count]
    xor r15d, r15d
    call expression
    lea rsi, [rip+epilogue]
    call emit_text
    mov rdx, [rip+definition_count]
    mov rcx, rdx
    shl rcx, 4
    lea rdi, [rip+definitions]
    add rdi, rcx
    mov [rdi], rdx
    mov rcx, [rip+parameter_count]
    mov [rdi+8], rcx
    mov rax, [rip+active_name]
    mov [rax+24], rdi
    inc qword ptr [rip+definition_count]
    cmp dword ptr [rip+token], T_DEF
    je .definition
    cmp dword ptr [rip+token], T_EOF
    jne fail_syntax
.endif
    lea rsi, [rip+export_last]
    call emit_text
.ifdef WIN64
    cmp qword ptr [rip+parameter_count], 5
    jb .win_call
    lea rsi, [rip+win_fifth]
    call emit_text
    cmp qword ptr [rip+parameter_count], 6
    jb .win_call
    lea rsi, [rip+win_sixth]
    call emit_text
.win_call:
    lea rsi, [rip+win_call]
    call emit_text
.endif
    mov rdx, [rip+definition_count]
    dec rdx
    call emit_symbol
    lea rsi, [rip+finish]
    call emit_text

    # Emit only after the entire input is well-typed in the supported grammar.
    cmp qword ptr [rip+native_object_path], 0
    je .Lwrite_asm
    call .Lobj_publish
    jmp .Lwrite_done
.Lwrite_asm:
    lea rsi, [rip+generated]
    mov rdx, [rip+output_used]
.write:
    mov edi, 1
    mov eax, 1
    syscall
    cmp rax, -4
    je .write
    test rax, rax
    jle .write_error
    add rsi, rax
    sub rdx, rax
    jnz .write
.Lwrite_done:
    pop r15
    pop r14
    pop rbx
    ret
.write_error:
    mov edi, 2
    mov eax, 1
    lea rsi, [rip+write_failure]
    mov edx, WRITE_FAILURE_LEN
    syscall
    mov edi, 2
    mov eax, 60
    syscall
.size check_file, .-check_file

.ifdef U64_FROM_C
.include "uint64-c.inc"
.else
# Parse left-associative binary operators at or above the precedence in EDI.
# Return how the result obtains its type, for checking shift operands. Calls,
# ascriptions and variables have type UInt64 independently of their context.
.equ SELF_TYPED, 0
.equ BARE_LITERAL, 1
.equ NEEDS_CONTEXT, 2
.equ TYPE_MASK, 3
.equ IMPLICIT_SHIFT, 4
.equ LARGE_LITERAL, 8
.equ HAS_WORD, 16                   # mixed arithmetic with a UInt64 operand
expression:
    cmp dword ptr [rip+token], T_LET
    je parse_let
    cmp dword ptr [rip+token], T_IF
    je parse_if
    xor edi, edi
parse_expression:
    guard
    push rbx
    push r12
    push r13
    mov ebx, edi
    mov eax, [rip+token]
    cmp eax, T_SUB
    je .negative
    cmp eax, T_COMPLEMENT
    je .complement
    mov edi, 1                      # function application is allowed here
    call parse_atom
    jmp .left_operand
.negative:
    mov r13d, 75                    # -x >>> n means -(x >>> n)
    lea r12, [rip+neg_op]
    jmp .prefix
.complement:
    mov r13d, 100
    lea r12, [rip+complement_op]
.prefix:
    cmp r13d, ebx
    jb fail_syntax
    call next_token
    mov edi, r13d
    call parse_expression
    mov r13d, eax
    test eax, TYPE_MASK
    jz .emit_operator
    and r13d, ~TYPE_MASK
    or r13d, NEEDS_CONTEXT
    jmp .emit_operator
.left_operand:
    mov r13d, eax
.operator_loop:
    mov eax, [rip+token]
    sub eax, T_ADD
    cmp eax, T_SHR - T_ADD
    ja .expression_done
    lea r12, [rip+binary_ops]
    lea r12, [r12+rax*8]
    cmp [r12], bx
    jb .expression_done
    call next_token
    movzx edi, word ptr [r12]
    inc edi                         # a peer operator belongs to the caller
    inc r14                         # left operand remains live across the RHS
    call parse_expression
    dec r14
    mov edx, r13d
    or edx, eax
    # v4.19.0 can fold a source numeral above UINT64_MAX differently from
    # its reduced word in subtraction, division or modulus, even ascribed.
    test edx, LARGE_LITERAL
    jz .operand_types
    cmp word ptr [r12+2], 0
    jne fail_syntax
.operand_types:
    mov esi, r13d
    and esi, TYPE_MASK              # shape of the left operand
    and eax, TYPE_MASK              # shape of the right operand
    mov r13d, edx
    and r13d, ~TYPE_MASK            # propagate flags independently of shape
    test edx, IMPLICIT_SHIFT
    jz .binary_kind
    # An unspecialized shift literal can leave a result metavariable pending.
    # Requiring typed neighbors prevents a surrounding numeral defaulting to Nat.
    test edx, TYPE_MASK
    jnz fail_syntax
.binary_kind:
    cmp word ptr [r12], 75          # both shift operators
    je .shift_types
    test edx, TYPE_MASK
    jz .binary_emitter
    or r13d, NEEDS_CONTEXT
    test esi, esi
    jz .anchored
    test eax, eax
    jnz .binary_emitter
.anchored:
    or r13d, HAS_WORD
    jmp .binary_emitter
.shift_types:
    # Lean's heterogeneous shifts can fix an untyped subexpression to Nat.
    # Admit two self-typed UInt64s, or one paired with a numeral.
    # An explicit (e : UInt64) also supplies a self-typed operand.
    test edx, NEEDS_CONTEXT
    jnz fail_syntax
    test esi, eax                   # both operands are bare literals
    jnz fail_syntax
    test edx, BARE_LITERAL
    jz .binary_emitter
    or r13d, IMPLICIT_SHIFT
.binary_emitter:
    movsxd rax, dword ptr [r12+4]
    lea r12, [rip+binary_ops]
    add r12, rax
.emit_operator:
    mov rsi, r12
    call emit_text
    jmp .operator_loop
.expression_done:
    mov eax, r13d
    pop r13
    pop r12
    pop rbx
    ret

# A context-free let initializer or comparison must have a UInt64 type
# witness. In particular, an unannotated numeral would default to Nat.
word_evidence:
    test eax, TYPE_MASK
    jnz .evidence_done
    or eax, HAS_WORD
.evidence_done:
    ret

# Accept a line break in place of ';' for two lines starting at the same
# indentation. Only ASCII spaces may precede the two leading tokens.
line_indent:
    lea rcx, [rip+source]
    xor eax, eax
.indent:
    cmp rdi, rcx
    jbe .indent_done
    dec rdi
    cmp byte ptr [rdi], 10
    je .indent_done
    cmp byte ptr [rdi], ' '
    jne fail_syntax
    inc eax
    jmp .indent
.indent_done:
    ret

parse_let:
    guard
    push rbx
    push r12
    push r13
    mov r13, [rip+token_start]
    call next_token
    cmp dword ptr [rip+token], T_ID
    jne fail_syntax
    mov rbx, [rip+token_name]
    call next_token
    xor r12d, r12d
    cmp dword ptr [rip+token], T_COLON
    jne .initializer
    call next_token
    expect T_UINT64
    mov r12d, HAS_WORD
.initializer:
    expect T_ASSIGN
    call expression                 # previous bindings still visible here
    test eax, LARGE_LITERAL
    jnz fail_syntax
    call word_evidence
    test eax, HAS_WORD
    jnz .delimiter
    test r12d, r12d
    jz fail_syntax
.delimiter:
    cmp dword ptr [rip+token], T_SEMI
    je .explicit_semi
    mov rdi, r13
    call line_indent
    mov r12d, eax
    mov rdi, [rip+token_start]
    call line_indent
    cmp r12d, eax
    jne fail_syntax
    jmp .bind
.explicit_semi:
    call next_token
.bind:
    inc r14
    push r15
    push r14
    push rbx
    mov r15, rsp
    call expression
    add rsp, 16
    pop r15
    dec r14
    mov ebx, eax
    lea rsi, [rip+close_let]        # replace the initializer by the body
    call emit_text
    mov eax, ebx
    test eax, BARE_LITERAL
    jz .closed
    xor eax, BARE_LITERAL | NEEDS_CONTEXT
.closed:
    pop r13
    pop r12
    pop rbx
    ret

# Parse a condition from the UInt64 comparison fragment. A simple
# comparison leaves two operands and its relation in r12d. A compound
# condition leaves one normalized word and the sentinel -1 in r12d.
# Every emitter below uses the existing branch and stack fragments.
parse_if:
    guard
    push rbx
    push r12
    push r13
    call next_token
    call .guard_or
    expect T_THEN
    call .guard_begin
    call expression
    call word_evidence
    mov ebx, eax
    expect T_ELSE
    call .guard_else
    call expression
    call word_evidence
    or ebx, eax
    call .guard_end
    mov eax, ebx
    test eax, TYPE_MASK
    jz .joined
    test eax, IMPLICIT_SHIFT        # same ambiguity across the two branches
    jnz fail_syntax
    and eax, ~TYPE_MASK
    or eax, NEEDS_CONTEXT
.joined:
    pop r13
    pop r12
    pop rbx
    ret
.define_destination:
    call .destination
    lea rsi, [rip+end_label]
    jmp emit_text
.destination:
    call emit_text
    mov rdx, r13
    jmp emit_hex

# OR and AND associate to the right. The right operand is generated
# inside exactly one arm. It is still parsed and checked in every case.
.guard_or:
    guard
    push r13
    call .guard_and
    cmp dword ptr [rip+token], T_OR
    jne .guard_return
    call .guard_begin
    call .guard_one
    call .guard_else
    call next_token
    call .guard_or
    call .guard_value
    jmp .guard_join
.guard_and:
    guard
    push r13
    call .guard_relation
    cmp dword ptr [rip+token], T_AND
    jne .guard_return
    call .guard_begin
    call next_token
    call .guard_and
    call .guard_value
    call .guard_else
    call .guard_zero
.guard_join:
    call .guard_end
    mov r12d, -1
.guard_return:
    pop r13
    ret

.guard_relation:
    xor r13d, r13d
.guard_negation:
    cmp dword ptr [rip+token], T_NOT
    jne .guard_left
    xor r13d, 1
    call next_token
    jmp .guard_negation
.guard_left:
    cmp dword ptr [rip+token], T_LP
    jne .guard_numbers
    call .guard_group
    test eax, eax
    jz .guard_numbers
    call next_token
    call .guard_or
    expect T_RP
    jmp .guard_sign
.guard_numbers:
    xor edi, edi
    call parse_expression
    call word_evidence
    mov ebx, eax
    mov r12d, [rip+token]
    sub r12d, T_U64_EQ
    cmp r12d, T_U64_GE - T_U64_EQ
    ja fail_syntax
    call next_token
    inc r14
    xor edi, edi
    call parse_expression
    dec r14
    call word_evidence
    mov edx, eax
    or edx, ebx
    test edx, LARGE_LITERAL
    jnz fail_syntax
    test edx, IMPLICIT_SHIFT
    jz .comparison_types
    test edx, TYPE_MASK             # avoid specializing the other side to Nat
    jnz fail_syntax
.comparison_types:
    test edx, HAS_WORD              # one side must fix the comparison type
    jz fail_syntax
    test eax, HAS_WORD | BARE_LITERAL
    jz fail_syntax
    test ebx, HAS_WORD | BARE_LITERAL
    jz fail_syntax
.guard_sign:
    test r13d, r13d
    jz .guard_ready
    cmp r12d, -1
    jne .guard_complement
    call .guard_zero
    mov r12d, T_U64_EQ - T_U64_EQ
    ret
.guard_complement:
    # 0..5 = eq, ne, lt, le, gt, ge. Complement the comparison.
    cmp r12d, 2
    jb .guard_invert_eq
    mov eax, 7
    sub eax, r12d
    mov r12d, eax
    ret
.guard_invert_eq:
    xor r12d, 1
.guard_ready:
    ret

# A leading "(" may belong to a UInt64 operand, as in (x + y) < z.
# Classify it by the token after its matching ")". Use the lexer so
# comments, nested arithmetic and inner if expressions remain opaque.
# Restore all token fields. Keep charges for scanning and name lookup.
.guard_group:
    push rbx
    push qword ptr [rip+cursor]
    push qword ptr [rip+previous_end]
    push qword ptr [rip+token_start]
    push qword ptr [rip+token]
    push qword ptr [rip+token_name]
    push qword ptr [rip+token_number]
    push qword ptr [rip+token_oversized]
    sub rsp, 8
    mov ebx, 1
.guard_scan:
    guard
    call next_token
    mov eax, [rip+token]
    cmp eax, T_EOF
    je fail_syntax
    cmp eax, T_LP
    jne .guard_close
    inc ebx
    jmp .guard_scan
.guard_close:
    cmp eax, T_RP
    jne .guard_scan
    dec ebx
    jnz .guard_scan
    call next_token
    mov ecx, [rip+token]
    mov eax, 1
    cmp ecx, T_THEN
    je .guard_restore
    cmp ecx, T_RP
    je .guard_restore
    cmp ecx, T_AND
    je .guard_restore
    cmp ecx, T_OR
    je .guard_restore
    xor eax, eax
.guard_restore:
    add rsp, 8
    pop qword ptr [rip+token_oversized]
    pop qword ptr [rip+token_number]
    pop qword ptr [rip+token_name]
    pop qword ptr [rip+token]
    pop qword ptr [rip+token_start]
    pop qword ptr [rip+previous_end]
    pop qword ptr [rip+cursor]
    pop rbx
    ret

.guard_value:
    cmp r12d, -1
    je .guard_ready
    push r13
    call .guard_begin
    call .guard_one
    call .guard_else
    call .guard_zero
    call .guard_end
    mov r12d, -1
    pop r13
    ret
.guard_one:
    mov edx, 1
    jmp .guard_constant
.guard_zero:
    xor edx, edx
.guard_constant:
    push rdx
    lea rsi, [rip+immediate]
    call emit_text
    pop rdx
    call emit_hex
    lea rsi, [rip+push_rax]
    jmp emit_text

.guard_begin:
    cmp r12d, -1
    jne .guard_jump
    call .guard_zero
    mov r12d, T_U64_NE - T_U64_EQ
.guard_jump:
    mov r13, [rip+branch_count]
    inc qword ptr [rip+branch_count]
    lea rsi, [rip+compare_op]
    call emit_text
    lea rsi, [rip+false_jumps]
    movsxd rax, dword ptr [rsi+r12*4]
    add rsi, rax
    call emit_text
    lea rsi, [rip+else_prefix]
    call .destination
    lea rsi, [rip+end_jump]
    call emit_text
    ret
.guard_else:
    lea rsi, [rip+jump]
    call emit_text
    lea rsi, [rip+join_prefix]
    call .destination
    lea rsi, [rip+end_jump]
    call emit_text
    lea rsi, [rip+else_prefix]
    call .define_destination
    ret
.guard_end:
    lea rsi, [rip+join_prefix]
    jmp .define_destination

argument_atom:
    xor edi, edi                    # bare call arguments must have type UInt64
parse_atom:
    guard
    mov eax, [rip+token]
    cmp eax, T_ID
    je .variable
    cmp eax, T_NUM
    je .number
    cmp eax, T_LP
    jne fail_syntax
    push rbx
    call next_token
    call expression
    mov ebx, eax
    cmp dword ptr [rip+token], T_COLON
    jne .end_parenthesis
    call next_token
    expect T_UINT64
    and ebx, ~TYPE_MASK             # (e : UInt64) supplies the expected type
.end_parenthesis:
    expect T_RP
    mov eax, ebx
    pop rbx
    ret
.variable:
    mov esi, edi
    mov rdx, [rip+token_name]
    mov rcx, r15
.find_local:
    test rcx, rcx
    jz .parameters
    cmp [rcx], rdx
    je .load_local
    sub qword ptr [rip+fuel], 1
    jz fail_limit
    mov rcx, [rcx+16]
    jmp .find_local
.load_local:
    mov rdx, [rcx+8]
    shl rdx, 3
    push rdx
    lea rsi, [rip+local_prefix]
    call emit_text
    pop rdx
    call emit_hex
    lea rsi, [rip+local_suffix]
    jmp .push_variable
.parameters:
    mov rcx, [rip+parameter_count]
    lea rdi, [rip+parameters]
.find_arg:
    test ecx, ecx
    jz .global
    dec ecx
    cmp [rdi+rcx*8], rdx
    jne .find_arg
    lea rsi, [rip+arg_ops]
    movsxd rax, dword ptr [rsi+rcx*4]
    add rsi, rax
.push_variable:
    call emit_text
    call next_token
    mov eax, SELF_TYPED
    ret
# Look up a completely checked, earlier declaration. Its operands are
# atomic arguments: a nested function application must be parenthesized.
.global:
    mov rax, [rdx+24]
    cmp rax, 1
    jbe .unknown
    test esi, esi
    jnz .call
    cmp qword ptr [rax+8], 0
    jne fail_syntax
.call:
    push rbx
    push r12
    mov rbx, rax
    call next_token
    mov r12, [rbx+8]
.next_operand:
    test r12, r12
    jz .marshal
    mov rax, [rip+token_start]
    cmp rax, [rip+previous_end]
    je fail_syntax
    call argument_atom
    inc r14
    dec r12
    jmp .next_operand
.marshal:
    mov r12, [rbx+8]
    sub r14, r12
.next_register:
    test r12, r12
    jz .call_function
    dec r12
    lea rsi, [rip+pop_ops]
    movsxd rax, dword ptr [rsi+r12*4]
    add rsi, rax
    call emit_text
    jmp .next_register
.call_function:
    lea rsi, [rip+call_prep]
    call emit_text
    mov rdx, [rbx]
    call emit_symbol
    lea rsi, [rip+call_end]
    call emit_text
    pop r12
    pop rbx
    mov eax, SELF_TYPED
    ret
.unknown:
    mov rax, [rip+token_start]
    mov [rip+error_pos], rax
    jmp fail_scope
.number:
    lea rsi, [rip+immediate]
    call emit_text
    mov rdx, [rip+token_number]
    call emit_hex
    lea rsi, [rip+push_rax]
    call emit_text
    mov rax, [rip+token_oversized]
    lea eax, [rax*8+BARE_LITERAL]
    push rax
    call next_token
    pop rax
    ret

.endif

emit_symbol:
    push rdx
    lea rsi, [rip+symbol_prefix]
    call emit_text
    pop rdx
emit_hex:
    cmp qword ptr [rip+native_object_path], 0
    je 1f
    push rdx
    call .Lobj_number
    pop rdx
1:
    sub rsp, 24
    lea r8, [rip+hex]
    mov ecx, 16
.hex_digit:
    mov eax, edx
    and eax, 15
    mov al, [r8+rax]
    mov [rsp+rcx-1], al
    shr rdx, 4
    dec ecx
    jnz .hex_digit
    mov rsi, rsp
    mov edx, 16
    call emit_bytes
    add rsp, 24
    ret

emit_text:
    cmp qword ptr [rip+native_object_path], 0
    je 1f
    push rsi
    call .Lobj_text
    pop rsi
1:
    xor edx, edx
.measure:
    cmp byte ptr [rsi+rdx], 0
    je emit_bytes
    inc edx
    jmp .measure
emit_bytes:
    mov rcx, [rip+output_used]
    lea rax, [rcx+rdx]
    cmp rax, OUTPUT_LIMIT
    jbe .Lroom
    cmp byte ptr [rip+.Lrv_active],0
    jne .Lrv_bad
    jmp fail_limit
.Lroom:
    mov [rip+output_used], rax
    lea rdi, [rip+generated]
    add rdi, rcx
    mov rcx, rdx
    cmp qword ptr [rip+.Lasm_path],0
    jne .Lasm_compare
    rep movsb
    ret
.include "uint64-x64.inc"
.include "uint64-decode.inc"
.include "uint64-assemble.inc"
.include "uint64-program.inc"
.section .note.GNU-stack,"",@progbits
