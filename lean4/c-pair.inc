# SPDX-License-Identifier: Apache-2.0
# Two independent Lean C units. A callee is imported only through a
# complete declaration in the caller and a complete matching export in
# the provider. No dynamic lookup or address from either file is used.
# Reserved function-record bytes: +54 checked import, +56 owning EOF.
.bss
.balign 8
.Lpx_proto:  .quad 0
.Lpx_width:  .long 0
.Lpx_used:   .long 0
.text

# Only a line-leading, canonical scalar prototype can name an import.
# R12 is the start of the line. Do not advance it while probing.
.Lpx_plain:
    # The shared header reader subtracts the requested name length.
    # Its usual caller checks this first even on a truncated last line.
    mov rcx, r13
    sub rcx, r12
    cmp rcx, [rip+.Lcu_n]
    jb 2f
    mov rdi, r12
    call .Lsc_header
    test r9d, r9d
    jz 2f
    mov rsi, [rip+.Lcu_name]
    mov rcx, [rip+.Lcu_n]
    repe cmpsb
    jne 2f
    mov al, [rdi]
    call .Lcu_word
    jc 2f
    cmp al, 40
    jne fail_syntax
    cmp r13, [rip+source_end]
    jne fail_duplicate
    cmp qword ptr [rip+.Lpx_proto], 0
    jne fail_duplicate
    mov [rip+.Lpx_proto], rdi
    mov [rip+.Lpx_width], r9d
2:  ret

# No prototype/body may straddle the file boundary. A second export
# with the same identifier is rejected by the ordinary duplicate check.
.Lpx_end:
    cmp r13, [rip+source_end]
    jne .Lpx_done
    cmp qword ptr [rip+.Lcu_proto], 0
    je 1f
    cmp qword ptr [rip+.Lcu_body], 0
    je fail_syntax
    mov [r14+56], r13
1:  lea r12, [rip+pair_source]
    mov r13, [rip+pair_end]
    jmp .Lcu_header
.Lpx_done:
    cmp qword ptr [rip+.Lcu_body], 0
    je fail_syntax
    cmp qword ptr [r14+56], 0
    je .Lpx_provider
    cmp qword ptr [rip+.Lpx_proto], 0
    jne fail_duplicate
    mov r13, [r14+56]
    jmp .Lpx_ready
.Lpx_provider:
    mov [r14+56], r13
    mov rax, [rip+.Lcu_body]
    mov [rip+error_pos], rax
    lea rax, [rip+.Lsc_records]
    cmp r14, rax
    je fail_scope                       # root must belong to caller
    mov r12, [rip+.Lpx_proto]
    test r12, r12
    jz .Lpx_ready                       # provider-local dependency
    mov eax, [rip+.Lpx_width]
    mov [rip+error_pos], r12
    cmp eax, [rip+.Lsc_result]
    jne fail_type
    # Match the complete parameter spelling through the semicolon.
    # The export parser separately checks type, arity and definition.
    mov rdi, [rip+.Lcu_proto]
    mov rdx, [rip+source_end]
1:  cmp r12, rdx
    jae fail_syntax
    cmp rdi, r13
    jae fail_syntax
    mov al, [r12]
    cmp al, [rdi]
    jne fail_type
    inc r12
    inc rdi
    cmp al, 59
    je 2f
    cmp al, 32
    jb fail_syntax
    jmp 1b
2:  mov r13, rdx
    call .Lcu_eol
    mov r13, [r14+56]
    mov byte ptr [r14+54], 1
.Lpx_ready:
    mov r12, [rip+.Lcu_proto]
    ret
