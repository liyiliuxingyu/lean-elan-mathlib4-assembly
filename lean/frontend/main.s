# SPDX-License-Identifier: Apache-2.0
.intel_syntax noprefix
.include "defs.inc"
.section .bss
.align 16
.globl source, source_end, cursor, token_start, stack_floor, fuel, error_pos
source: .skip MAX_SOURCE + 8
.align 8
source_end: .quad 0
.ifdef C_PAIR
.globl pair_path, pair_source, pair_end
pair_path: .quad 0
pair_end: .quad 0
pair_source: .skip MAX_SOURCE + 8
.align 8
.endif
cursor: .quad 0
token_start: .quad 0
error_pos: .quad 0
stack_floor: .quad 0
fuel: .quad 0
digits: .skip 32

.section .rodata
.ifdef U64_COMPILER
.ifdef U64_FROM_C
.ifdef C_SCALAR
.ifdef C_FLOW
.ifdef C_PAIR
usage:
    .ascii "Usage: lean-c-pair --asm NAME INPUT.c PROVIDER.c\n"
    .ascii "       lean-c-pair --object NAME INPUT.c PROVIDER.c OUTPUT.o\n"
    .ascii "       lean-c-pair --program NAME INPUT.c PROVIDER.c OUTPUT\n"
    .asciz "The named scalar export must call a matching export from the second file.\n"
io_msg: .asciz "lean-c-pair: input error\n"
prefix: .asciz "lean-c-pair:"
pair_prefix: .asciz "provider:"
.else
.ifdef C_TAGS
usage:
    .ascii "Usage: lean-c-tags --asm NAME INPUT.c\n"
    .ascii "       lean-c-tags --object NAME INPUT.c OUTPUT.o\n"
    .ascii "       lean-c-tags --program NAME INPUT.c OUTPUT\n"
    .asciz "Use - for stdin or redirected output. Read a scalar export with small natural number helpers.\n"
io_msg: .asciz "lean-c-tags: input error\n"
prefix: .asciz "lean-c-tags:"
.else
usage:
    .ascii "Usage: lean-c-flow --asm NAME INPUT.c\n"
    .ascii "       lean-c-flow --object NAME INPUT.c OUTPUT.o\n"
    .ascii "       lean-c-flow --program NAME INPUT.c OUTPUT\n"
    .asciz "Use - for stdin or redirected output. Read a scalar export with local joins in Lean-generated C.\n"
io_msg: .asciz "lean-c-flow: input error\n"
prefix: .asciz "lean-c-flow:"
.endif
.endif
.else
.ifdef C_CLOSED
usage:
    .ascii "Usage: lean-c-closed --asm NAME INPUT.c\n"
    .ascii "       lean-c-closed --object NAME INPUT.c OUTPUT.o\n"
    .ascii "       lean-c-closed --program NAME INPUT.c OUTPUT\n"
    .asciz "Use - for stdin or redirected output. Specialize a checked order closure or ASCII slice.\n"
io_msg: .asciz "lean-c-closed: input error\n"
prefix: .asciz "lean-c-closed:"
.else
.ifdef C_CHARS
usage:
    .ascii "Usage: lean-c-chars --asm NAME INPUT.c\n"
    .ascii "       lean-c-chars --object NAME INPUT.c OUTPUT.o\n"
    .ascii "       lean-c-chars --program NAME INPUT.c OUTPUT\n"
    .asciz "Use - for stdin or redirected output. Specialize a checked UnicodeLinter predicate from the pinned Mathlib C layout.\n"
io_msg: .asciz "lean-c-chars: input error\n"
prefix: .asciz "lean-c-chars:"
.else
.ifdef C_CTZ
usage:
    .ascii "Usage: lean-c-ctz --asm NAME INPUT.c\n"
    .ascii "       lean-c-ctz --object NAME INPUT.c OUTPUT.o\n"
    .ascii "       lean-c-ctz --program NAME INPUT.c OUTPUT\n"
    .asciz "Use - for stdin or redirected output. Read a nonzero trailing-zero loop. Narrowed zero returns the UInt64 sentinel 256.\n"
io_msg: .asciz "lean-c-ctz: input error\n"
prefix: .asciz "lean-c-ctz:"
.else
usage:
    .ascii "Usage: lean-c-scalar --asm NAME INPUT.c\n"
    .ascii "       lean-c-scalar --object NAME INPUT.c OUTPUT.o\n"
    .ascii "       lean-c-scalar --program NAME INPUT.c OUTPUT\n"
    .asciz "Use - for stdin or redirected output. Read a supported scalar export in Lean-generated C.\n"
io_msg: .asciz "lean-c-scalar: input error\n"
prefix: .asciz "lean-c-scalar:"
.endif
.endif
.endif
.endif
.else
usage:
    .ascii "Usage: lean-c-u64 --asm l_name INPUT.c\n"
    .ascii "       lean-c-u64 --object l_name INPUT.c OUTPUT.o\n"
    .ascii "       lean-c-u64 --program l_name INPUT.c OUTPUT\n"
    .asciz "Use - for stdin or redirected output. Only straight-line Lean UInt64 exports are supported.\n"
io_msg: .asciz "lean-c-u64: input error\n"
prefix: .asciz "lean-c-u64:"
.endif
.else
usage: .asciz "usage: lean-u64-compile [FILE|-]\n"
io_msg: .asciz "lean-u64-compile: input error\n"
prefix: .asciz "lean-u64-compile:"
.endif
.else
.ifdef CORE_CHECK
usage: .asciz "usage: lean-core-check [FILE|-]\n"
io_msg: .asciz "lean-core-check: input error\n"
prefix: .asciz "lean-core-check:"
.else
usage: .asciz "usage: lean-check [FILE|-]\n"
io_msg: .asciz "lean-check: input error\n"
prefix: .asciz "lean-check:"
.endif
.endif
syntax_msg: .asciz "unexpected token or unsupported syntax"
limit_msg: .asciz "frontend resource limit exceeded"
scope_msg: .asciz "unknown identifier"
prop_msg: .asciz "expected a proposition"
type_msg: .asciz "proof type mismatch"
implicit_msg: .asciz "could not infer an implicit proposition argument"
.ifndef U64_COMPILER
unsolved_msg: .asciz "unsolved goal"
extra_msg: .asciz "no goals to be solved"
.endif
infer_msg: .asciz "lambda needs an argument type in this position"
app_msg: .asciz "application requires a function"
dup_msg: .asciz "declaration name already exists"
comment_msg: .asciz "unterminated block comment"
colon: .asciz ":"
space: .asciz ": "
newline: .asciz "\n"

.section .text
.ifdef LEAN_COMMAND
.globl lean_check_start
lean_check_start:
.else
.globl _start
_start:
.endif
    cld
    lea rax, [rsp - 65536]
    mov [rip + stack_floor], rax
    mov qword ptr [rip + fuel], 8000000
    xor ebx, ebx
.ifdef U64_FROM_C
    mov rdi, rsp
    call cu64_options
    cmp rdi, -1
    jne .Lcu_check_arg
    mov eax, 1
    mov edi, 1
    lea rsi, [rip+usage]
    mov edx, io_msg-usage-1
    syscall
    xor edi, edi
    jmp .exit
.Lcu_check_arg:
    test rdi, rdi
    jz .usage
.else
    cmp qword ptr [rsp], 1
    je .read_init
    cmp qword ptr [rsp], 2
    jne .usage
    mov rdi, [rsp + 16]
.endif
    cmp byte ptr [rdi], '-'
    jne .open
    cmp byte ptr [rdi + 1], 0
    je .read_init
.open:
    mov eax, 2                       # open(path, O_RDONLY)
    xor esi, esi
    xor edx, edx
    syscall
    cmp rax, -4
    je .open
    test rax, rax
    js .io
    mov ebx, eax
.read_init:
    lea r12, [rip + source]
    mov [rip + cursor], r12
    mov [rip + token_start], r12
    mov [rip + error_pos], r12
    lea r13, [r12 + MAX_SOURCE + 1]
.read:
    xor eax, eax
    mov edi, ebx
    mov rsi, r12
    mov rdx, r13
    sub rdx, r12
    syscall
    cmp rax, -4
    je .read
    test rax, rax
    js .io
    jz .parse
    add r12, rax
    cmp r12, r13
    jb .read
    jmp fail_limit
.ifdef PROP_BUFFER
# The combined driver already consumed stdin. Switch frontends without
# reopening the path or synthesizing a second stream.
.globl from_buffer
from_buffer:
    lea rax, [rsp-65536]
    mov [rip + stack_floor], rax
    mov qword ptr [rip + fuel], 8000000
    lea rdi, [rip + source]
    mov [rip + cursor], rdi
    mov [rip + token_start], rdi
    mov [rip + error_pos], rdi
    rep movsb
    mov r12, rdi
.endif
.parse:
.ifdef WIN64
.ifndef PROP_BUFFER
    # Windows editors may prepend UTF-8 BOM. Strip exactly one before
    # dispatching, so the two frontends agree on columns and byte ranges.
    lea rdi, [rip + source]
    mov rcx, r12
    sub rcx, rdi
    cmp rcx, 3
    jb .Lwin_utf8_ready
    cmp word ptr [rdi], 0xbbef
    jne .Lwin_utf8_ready
    cmp byte ptr [rdi+2], 0xbf
    jne .Lwin_utf8_ready
    lea rsi, [rdi+3]
    sub rcx, 3
    rep movsb
    mov r12, rdi
    mov dword ptr [rdi], 0
.Lwin_utf8_ready:
.endif
.endif
    mov [rip + source_end], r12
.ifdef C_PAIR
    # Keep each input bounded and zero-padded independently. The second
    # argument here is always a path. Only the caller may come from stdin.
.Lpair_open:
    mov rdi, [rip+pair_path]
    mov eax, 2
    xor esi, esi
    xor edx, edx
    syscall
    cmp rax, -4
    je .Lpair_open
    test rax, rax
    js .io
    mov ebx, eax
    lea r12, [rip+pair_source]
    mov [rip+token_start], r12
    lea r13, [r12+MAX_SOURCE+1]
.Lpair_read:
    xor eax, eax
    mov edi, ebx
    mov rsi, r12
    mov rdx, r13
    sub rdx, r12
    syscall
    cmp rax, -4
    je .Lpair_read
    test rax, rax
    js .io
    jz .Lpair_eof
    add r12, rax
    cmp r12, r13
    jb .Lpair_read
    jmp fail_limit
.Lpair_eof:
    mov [rip+pair_end], r12
    mov edi, ebx
    mov eax, 3
    syscall
    test rax, rax
    js .io
.endif
.ifndef U64_FROM_C
    call init_words
    call next_token
.endif
.ifdef LEAN_COMMAND
    # A file beginning with theorem uses the proposition/tactic frontend.
    # All other inputs follow the native Expr frontend with no fallback.
    cmp dword ptr [rip + token], T_THEOREM
    jne .native
    lea rsi, [rip + source]
    mov rcx, [rip + source_end]
    sub rcx, rsi
    jmp prop_from_buffer
.native:
.endif
    call check_file
    xor edi, edi
    jmp .exit
.usage:
    lea rdi, [rip + usage]
    jmp .io_usage
.io:
    lea rdi, [rip + io_msg]
.io_usage:
    call printz
    mov edi, 2
.exit:
    mov eax, 60
    syscall

# Token errors use the current lookahead. The checker saves the offending
# expression's own source position even after the enclosing term has parsed.
.globl fail_syntax, fail_limit, fail_scope, fail_prop, fail_type, fail_infer
.globl fail_app, fail_duplicate, fail_comment, fail_implicit
fail_syntax:
    lea r12, [rip + syntax_msg]
    jmp .at_token
fail_comment:
    lea r12, [rip + comment_msg]
    jmp .at_token
fail_limit:
    lea r12, [rip + limit_msg]
    jmp .at_token
fail_duplicate:
    lea r12, [rip + dup_msg]
.at_token:
    mov rbx, [rip + token_start]
    jmp .report
fail_scope:
    lea r12, [rip + scope_msg]
    jmp .at_expr
fail_prop:
    lea r12, [rip + prop_msg]
    jmp .at_expr
fail_type:
    lea r12, [rip + type_msg]
    jmp .at_expr
.ifndef U64_COMPILER
.globl fail_unsolved_goal, fail_extra_tactic
fail_unsolved_goal:
    lea r12, [rip + unsolved_msg]
    jmp .at_expr
fail_extra_tactic:
    lea r12, [rip + extra_msg]
    jmp .at_expr
.endif
fail_implicit:
    lea r12, [rip + implicit_msg]
    jmp .at_expr
fail_infer:
    lea r12, [rip + infer_msg]
    jmp .at_expr
fail_app:
    lea r12, [rip + app_msg]
.at_expr:
    mov rbx, [rip + error_pos]
.report:
.ifdef CORE_CHECK
    # Parse errors can arrive while constructing either side of a judgment.
    and rsp, -16
    call core_cleanup
.endif
    lea rdi, [rip + prefix]
    call printz
    lea rax, [rip + source]
.ifdef C_PAIR
    lea rcx, [rip+pair_source]
    cmp rbx, rcx
    jb 1f
    lea rdi, [rip+pair_prefix]
    call printz
    lea rax, [rip+pair_source]
1:
.endif
    mov r13d, 1
    mov r14d, 1
.scan:
    cmp rax, rbx
    jae .position
    inc r14
    cmp byte ptr [rax], 10
    jne .advance
    inc r13
    mov r14d, 1
.advance:
    inc rax
    jmp .scan
.position:
    mov rdi, r13
    call printnum
    lea rdi, [rip + colon]
    call printz
    mov rdi, r14
    call printnum
    lea rdi, [rip + space]
    call printz
    mov rdi, r12
    call printz
    lea rdi, [rip + newline]
    call printz
    mov edi, 1
    jmp .exit
printnum:
    mov rax, rdi
    lea rsi, [rip + digits + 32]
    mov r8d, 10
.number:
    xor edx, edx
    div r8
    add dl, '0'
    dec rsi
    mov [rsi], dl
    test rax, rax
    jnz .number
    lea rdx, [rip + digits + 32]
    sub rdx, rsi
    jmp .write
printz:
    mov rsi, rdi
    xor edx, edx
.strlen:
    cmp byte ptr [rsi + rdx], 0
    je .write
    inc rdx
    jmp .strlen
.write:
    mov edi, 2
.retry:
    mov eax, 1
    syscall
    cmp rax, -4
    je .retry
    test rax, rax
    jle .written
    add rsi, rax
    sub rdx, rax
    jnz .retry
.written:
    ret
.section .note.GNU-stack,"",@progbits
