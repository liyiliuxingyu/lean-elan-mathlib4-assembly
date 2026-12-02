# SPDX-License-Identifier: Apache-2.0
.intel_syntax noprefix
.include "defs.inc"

# Compile one Lean UInt64 definition to a SysV function, lean_u64_eval.
# Each operand emits one stack word. A binary operator replaces the top
# two words by their result. The six incoming argument registers stay live.
.section .bss
.align 8
parameters: .skip 6 * 8
parameter_count: .quad 0
output_used: .quad 0
.equ OUTPUT_LIMIT, 4 * 1024 * 1024
generated: .skip OUTPUT_LIMIT
.section .rodata
preamble:
    .asciz ".intel_syntax noprefix\n.text\n.globl lean_u64_eval\n.type lean_u64_eval,@function\nlean_u64_eval:\n"
finish:
    .asciz "    pop rax\n    ret\n.size lean_u64_eval, .-lean_u64_eval\n.section .note.GNU-stack,\"\",@progbits\n"
arg0: .asciz "    push rdi\n"
arg1: .asciz "    push rsi\n"
arg2: .asciz "    push rdx\n"
arg3: .asciz "    push rcx\n"
arg4: .asciz "    push r8\n"
arg5: .asciz "    push r9\n"
.align 4
arg_ops: .long arg0-arg_ops,arg1-arg_ops,arg2-arg_ops,arg3-arg_ops,arg4-arg_ops,arg5-arg_ops
immediate: .asciz "    movabs rax, 0x"
push_rax: .asciz "\n    push rax\n"
add_op: .asciz "    pop r10\n    pop rax\n    add rax, r10\n    push rax\n"
sub_op: .asciz "    pop r10\n    pop rax\n    sub rax, r10\n    push rax\n"
mul_op: .asciz "    pop r10\n    pop rax\n    imul rax, r10\n    push rax\n"
neg_op: .asciz "    pop rax\n    neg rax\n    push rax\n"
# div uses RDX:RAX. Preserve the original third parameter in R11.
div_op:
    .ascii "    pop r10\n    pop rax\n    test r10, r10\n    jz 1f\n"
    .ascii "    mov r11, rdx\n    xor edx, edx\n    div r10\n    mov rdx, r11\n    jmp 2f\n"
    .asciz "1:  xor eax, eax\n2:  push rax\n"
mod_op:
    .ascii "    pop r10\n    pop rax\n    test r10, r10\n    jz 1f\n"
    .ascii "    mov r11, rdx\n    xor edx, edx\n    div r10\n    mov rax, rdx\n    mov rdx, r11\n"
    .asciz "1:  push rax\n"
hex: .ascii "0123456789abcdef"
write_failure: .ascii "lean-u64-compile: output error\n"
.equ WRITE_FAILURE_LEN, .-write_failure

.text
.globl check_file
.type check_file,@function
check_file:
    expect T_DEF
    cmp dword ptr [rip+token], T_ID
    jne fail_syntax
    mov rax, [rip+token_name]
    cmp qword ptr [rax+24], 0           # default Init already declares this name
    jne fail_duplicate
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
    lea rsi, [rip+preamble]
    call emit_text
    call expression
    cmp dword ptr [rip+token], T_EOF
    jne fail_syntax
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
    call next_token
    call atom
    lea rsi, [rip+neg_op]
    jmp emit_text
.variable:
    mov rdx, [rip+token_name]
    mov rcx, [rip+parameter_count]
    lea rdi, [rip+parameters]
.find_arg:
    test ecx, ecx
    jz .unknown
    dec ecx
    cmp [rdi+rcx*8], rdx
    jne .find_arg
    lea rsi, [rip+arg_ops]
    movsxd rax, dword ptr [rsi+rcx*4]
    add rsi, rax
    call emit_text
    jmp next_token
.unknown:
    mov rax, [rip+token_start]
    mov [rip+error_pos], rax
    jmp fail_scope
.number:
    lea rsi, [rip+immediate]
    call emit_text
    sub rsp, 24
    mov rdx, [rip+token_number]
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
    lea rsi, [rip+push_rax]
    call emit_text
    jmp next_token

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
