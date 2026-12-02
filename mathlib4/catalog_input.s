# SPDX-License-Identifier: Apache-2.0
.intel_syntax noprefix
.include "catalog_layout.inc"
.equ READ_SIZE, 64 * 1024
.bss
.balign 8
.Lcursor: .skip 8
.Lend: .skip 8
.Lpartial: .skip A_BYTES
.Lblock: .skip READ_SIZE
.text
.globl catalog_input_next
.hidden catalog_input_next
.type catalog_input_next, @function
# Return a NUL-ended record, 0 at clean EOF, -1 on read error, -2 for
# truncated input, or -3 on allocation failure. Pointer valid until next call.
catalog_input_next:
    push rbx
    push r12
    push r13
    mov qword ptr [rip+.Lpartial+A_USED], 0
.Lscan:
    mov rbx, [rip+.Lcursor]
    mov rcx, [rip+.Lend]
    sub rcx, rbx
    jz .Lread
    mov rdi, rbx
    xor eax, eax
    repne scasb
    sete r13b                         # includes a terminator, even at block end
    mov [rip+.Lcursor], rdi
    test r13b, r13b
    jz .Lappend
    mov rax, rbx
    cmp qword ptr [rip+.Lpartial+A_USED], 0
    je .Lreturn                       # entire record in the input buffer
.Lappend:
    mov r12, rdi
    sub r12, rbx
    lea rdi, [rip+.Lpartial]
    mov rsi, r12
    call catalog_extend
    test rax, rax
    jz .Lnomem
    mov rdi, rax
    mov rsi, rbx
    mov rcx, r12
    rep movsb
    test r13b, r13b
    jz .Lread
    mov rax, [rip+.Lpartial+A_DATA]
    jmp .Lreturn
.Lread:
    xor eax, eax                      # read(STDIN_FILENO, block, READ_SIZE)
    xor edi, edi
    lea rsi, [rip+.Lblock]
    mov edx, READ_SIZE
    syscall
    cmp rax, -4                       # EINTR
    je .Lread
    test rax, rax
    js .Lio_error
    jz .Leof
    mov [rip+.Lcursor], rsi
    add rax, rsi
    mov [rip+.Lend], rax
    jmp .Lscan
.Leof:
    cmp qword ptr [rip+.Lpartial+A_USED], 0
    je .Lreturn
    mov rax, -2
    jmp .Lreturn
.Lio_error:
    mov rax, -1
    jmp .Lreturn
.Lnomem:
    mov rax, -3
.Lreturn:
    pop r13
    pop r12
    pop rbx
    ret
.size catalog_input_next, .-catalog_input_next
.section .note.GNU-stack,"",@progbits
