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
# Each declared name points to its (function index, arity) record after its
# body has been checked. The current and later functions remain out of scope.
.equ MAX_U64_DEFINITIONS, 8192
definitions: .skip MAX_U64_DEFINITIONS * 16
output_used: .quad 0
.equ OUTPUT_LIMIT, 4 * 1024 * 1024
generated: .skip OUTPUT_LIMIT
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
export_last: .asciz ".globl lean_u64_eval\n.type lean_u64_eval,@function\n.set lean_u64_eval, "
finish: .asciz "\n.size lean_u64_eval, .-lean_u64_eval\n.section .note.GNU-stack,\"\",@progbits\n"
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
immediate: .asciz "    movabs rax, 0x"
push_rax: .asciz "\n    push rax\n"
add_op: .asciz "    pop r10\n    pop rax\n    add rax, r10\n    push rax\n"
sub_op: .asciz "    pop r10\n    pop rax\n    sub rax, r10\n    push rax\n"
mul_op: .asciz "    pop r10\n    pop rax\n    imul rax, r10\n    push rax\n"
neg_op: .asciz "    pop rax\n    neg rax\n    push rax\n"
# Use the hardware unsigned dividend in RDX:RAX after guarding division by zero.
div_op:
    .ascii "    pop r10\n    pop rax\n    test r10, r10\n    jz 1f\n"
    .ascii "    xor edx, edx\n    div r10\n    jmp 2f\n"
    .asciz "1:  xor eax, eax\n2:  push rax\n"
mod_op:
    .ascii "    pop r10\n    pop rax\n    test r10, r10\n    jz 1f\n"
    .ascii "    xor edx, edx\n    div r10\n    mov rax, rdx\n"
    .asciz "1:  push rax\n"
hex: .ascii "0123456789abcdef"
write_failure: .ascii "lean-u64-compile: output error\n"
.equ WRITE_FAILURE_LEN, .-write_failure

.text
.globl check_file
.type check_file,@function
check_file:
    push rbx
    lea rsi, [rip+preamble]
    call emit_text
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
    lea rsi, [rip+export_last]
    call emit_text
    mov rdx, [rip+definition_count]
    dec rdx
    call emit_symbol
    lea rsi, [rip+finish]
    call emit_text

    # Emit only after the entire input is well-typed in the supported grammar.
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

# expression = product (("+" | "-") product)*
expression:
    guard
    push rbx
    call product
.sum_loop:
    mov ebx, [rip+token]
    cmp ebx, T_ADD
    je .sum_rhs
    cmp ebx, T_SUB
    jne .sum_end
.sum_rhs:
    call next_token
    call product
    lea rsi, [rip+add_op]
    cmp ebx, T_ADD
    je .sum_emit
    lea rsi, [rip+sub_op]
.sum_emit:
    call emit_text
    jmp .sum_loop
.sum_end:
    pop rbx
    ret

# product = atom (("*" | "/" | "%") atom)*
product:
    push rbx
    call atom
.product_loop:
    mov eax, [rip+token]
    lea rbx, [rip+mul_op]
    cmp eax, T_MUL
    je .product_rhs
    lea rbx, [rip+div_op]
    cmp eax, T_DIV
    je .product_rhs
    lea rbx, [rip+mod_op]
    cmp eax, T_MOD
    jne .product_end
.product_rhs:
    call next_token
    call atom
    mov rsi, rbx
    call emit_text
    jmp .product_loop
.product_end:
    pop rbx
    ret

atom:
    mov edi, 1                      # function application is allowed here
    jmp parse_atom
argument_atom:
    xor edi, edi                    # bare call arguments must have type UInt64
parse_atom:
    guard
    mov eax, [rip+token]
    cmp eax, T_ID
    je .variable
    cmp eax, T_NUM
    je .number
    cmp eax, T_SUB
    je .negative
    cmp eax, T_LP
    jne fail_syntax
    call next_token
    call expression
    expect T_RP
    ret
.negative:
    test edi, edi
    jz fail_syntax
    call next_token
    call atom
    lea rsi, [rip+neg_op]
    jmp emit_text
.variable:
    mov esi, edi
    mov rdx, [rip+token_name]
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
    call emit_text
    jmp next_token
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
    dec r12
    jmp .next_operand
.marshal:
    mov r12, [rbx+8]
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
    jmp next_token

emit_symbol:
    push rdx
    lea rsi, [rip+symbol_prefix]
    call emit_text
    pop rdx
emit_hex:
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
    ja fail_limit
    mov [rip+output_used], rax
    lea rdi, [rip+generated]
    add rdi, rcx
    mov rcx, rdx
    rep movsb
    ret
.section .note.GNU-stack,"",@progbits
