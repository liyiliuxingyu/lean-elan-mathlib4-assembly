# SPDX-License-Identifier: Apache-2.0
# Partial evaluator for four uint32_t -> uint8_t predicates of the pinned
# Mathlib.Tactic.Linter.TextBased.UnicodeLinter module. The control flow,
# array identities, uses, and all other bytes are bound to a reviewed
# template. Only the 1,365 canonical character literals can change.
# Never execute C or initialize a Lean object in the compiler.
.equ CH_LIMIT, 0x110000
.equ CH_VALUES, 1365
.equ CH_RUNS, CH_VALUES+3
.equ CH_TEMPLATE, 1827146
.section .rodata
.Lch_name0: .asciz "lp_mathlib___private_Mathlib_Tactic_Linter_TextBased_UnicodeLinter_0__Mathlib_Linter_TextBased_UnicodeLinter_ASCII_allowedWhitespace"
.Lch_name1: .asciz "lp_mathlib___private_Mathlib_Tactic_Linter_TextBased_UnicodeLinter_0__Mathlib_Linter_TextBased_UnicodeLinter_ASCII_printable"
.Lch_name2: .asciz "lp_mathlib___private_Mathlib_Tactic_Linter_TextBased_UnicodeLinter_0__Mathlib_Linter_TextBased_UnicodeLinter_ASCII_allowed"
.Lch_name3: .asciz "lp_mathlib_Mathlib_Linter_TextBased_UnicodeLinter_isAllowedCharacter"
.Lch_box: .ascii "_ = lean_box_uint32("
.equ CH_BOX_SIZE, .-.Lch_box
.Lch_template:
.byte 0x64,0xc7,0xfd,0x0d,0xde,0x97,0x29,0xce
.byte 0x75,0x72,0x3e,0x9d,0x1a,0xe6,0x8c,0x28
.byte 0x3c,0xac,0x6b,0x12,0x87,0xf7,0x03,0xd6
.byte 0x1c,0xc2,0xb4,0x28,0xd1,0xa7,0xf2,0x1c
.section .bss
.balign 8
.Lch_hash:   .skip 32
.Lch_text:   .skip MAX_SOURCE
.Lch_bitmap: .skip CH_LIMIT+1
.balign 8
.Lch_ranges: .skip CH_RUNS*8
.text
.Lch_start:
.irp n,0,1,2,3
    lea rsi, [rip+.Lch_name\n]
    mov rdi, [rip+.Lcu_name]
    call .Lcu_arg_eq
    mov ebx, \n
    je .Lch_select
.endr
    jmp fail_scope
.Lch_select:
    lea rsi, [rip+source]
    mov r13, [rip+source_end]
.ifndef WIN64
    cmp word ptr [rsi], 0xbbef
    jne 1f
    cmp byte ptr [rsi+2], 0xbf
    jne 1f
    add rsi, 3
1:
.endif
    # Input bounds are checked before writing. Keep LF and normalize
    # CRLF. Zero is reserved exclusively for normalized literal slots.
    mov rcx, r13
    sub rcx, rsi
    cmp rcx, MAX_SOURCE
    ja fail_limit
    cmp rcx, CH_TEMPLATE
    jb fail_syntax
    lea rdi, [rip+.Lch_text]
.Lch_lines:
    lodsb
    test al, al
    jz fail_syntax
    cmp al, 13
    jne 1f
    cmp rsi, r13
    jae fail_syntax
    lodsb
    cmp al, 10
    jne fail_syntax
1:  stosb
    cmp rsi, r13
    jb .Lch_lines
    mov r13, rdi
    lea rdi, [rip+.Lch_text]
    mov rsi, rdi
    lea r14, [rip+.Lch_bitmap]
    xor r15d, r15d

# Compact in place. RDI never advances beyond RSI. A candidate begins
# after "= " and ends before ";\nv___x_<digits>_ = lean_box_uint32(".
# The hash below checks all the other bytes, including the use of the
# literal's temporary in that boxing operation and every array push.
.Lch_scan:
    cmp rsi, r13
    jae .Lch_check
    lodsb
    stosb
    cmp al, 61
    jne .Lch_scan
    cmp rsi, r13
    jae .Lch_scan
    cmp byte ptr [rsi], 32
    jne .Lch_scan
    lea r8, [rsi+1]
    mov r9, r8
1:  cmp r9, r13
    jae .Lch_scan
    movzx eax, byte ptr [r9]
    sub eax, 48
    cmp eax, 9
    ja 2f
    inc r9
    jmp 1b
2:  cmp r9, r8
    je .Lch_scan
    lea rax, [r9+8+1+CH_BOX_SIZE]
    cmp rax, r13
    ja .Lch_scan
    mov rax, 0x5f785f5f5f760a3b
    cmp [r9], rax
    jne .Lch_scan
    lea r10, [r9+8]
3:  cmp r10, r13
    jae .Lch_scan
    movzx eax, byte ptr [r10]
    sub eax, 48
    cmp eax, 9
    ja 4f
    inc r10
    jmp 3b
4:  lea rax, [r10+CH_BOX_SIZE]
    cmp rax, r13
    ja .Lch_scan
    push rdi
    push rsi
    mov rdi, r10
    lea rsi, [rip+.Lch_box]
    mov ecx, CH_BOX_SIZE
    repe cmpsb
    pop rsi
    pop rdi
    jne .Lch_scan
    # Reject octal spelling, overflow, surrogates, and out-of-range
    # scalars. The digits were already checked while locating the end.
    mov rcx, r9
    sub rcx, r8
    cmp rcx, 7
    ja fail_syntax
    cmp ecx, 1
    je 5f
    cmp byte ptr [r8], 48
    je fail_syntax
5:  xor eax, eax
6:  imul eax, eax, 10
    movzx edx, byte ptr [r8]
    lea eax, [rax+rdx-48]
    inc r8
    cmp r8, r9
    jb 6b
    cmp eax, CH_LIMIT
    jae fail_syntax
    lea edx, [rax-0xd800]
    cmp edx, 0x800
    jb fail_syntax
    cmp r15d, CH_VALUES
    jae fail_syntax
    # Only the first two slots feed ASCII.allowedWhitespace. The public
    # predicate also consumes every other slot. The remaining nonempty
    # array reuses one of those entries, and the nonEmojis array is empty.
    cmp ebx, 3
    je 7f
    cmp ebx, 1
    je 8f
    cmp r15d, 2
    jae 8f
7:  mov byte ptr [r14+rax], 1
8:  inc r15d
    mov rsi, r9
    mov ax, 32                         # space, NUL
    stosw
    jmp .Lch_scan

.Lch_check:
    cmp r15d, CH_VALUES
    jne fail_syntax
    lea rax, [rip+.Lch_text+CH_TEMPLATE]
    cmp rdi, rax
    jne fail_syntax
    lea rdi, [rip+.Lch_text]
    mov esi, CH_TEMPLATE
    lea rdx, [rip+.Lch_hash]
    call mathlib_sha256
    lea rsi, [rip+.Lch_template]
    lea rdi, [rip+.Lch_hash]
    mov ecx, 32
    repe cmpsb
    jne fail_syntax
    test ebx, ebx
    jz .Lch_collect
    lea rdi, [r14+33]
    mov ecx, 94
    mov al, 1
    rep stosb
    cmp ebx, 3
    jne .Lch_collect
    mov word ptr [r14+0xfe0e], 0x0101

# The byte just above 0x10ffff is a zero sentinel. The number of maximal
# runs cannot exceed literals + ASCII range + two selectors.
.Lch_collect:
    lea r8, [rip+.Lch_ranges]
    xor r15d, r15d
    xor edx, edx
1:  cmp edx, CH_LIMIT
    jae 4f
    cmp byte ptr [r14+rdx], 0
    jne 2f
    inc edx
    jmp 1b
2:  cmp r15d, CH_RUNS
    jae fail_limit
    mov [r8+r15*8], edx
3:  inc edx
    cmp byte ptr [r14+rdx], 0
    jne 3b
    lea eax, [rdx-1]
    mov [r8+r15*8+4], eax
    inc r15d
    jmp 1b
4:  test r15d, r15d
    jz fail_syntax
    mov qword ptr [rip+parameter_count], 1
    xor edx, edx
    call emit_symbol
    lea rsi, [rip+entry]
    call emit_text
    lea rsi, [rip+save0]
    call emit_text
    lea rsi, [rip+arg0]
    call emit_text
    mov eax, 32
    call .Lsc_truncate
    # The narrowed UInt32 stays in the first local stack slot.
    lea rax, [rip+.Lcu_names]
    mov qword ptr [rax+16], 2
    mov dword ptr [rax+24], 32
    xor r14d, r14d
    call .Lch_tree
    lea rsi, [rip+close_let]
    call emit_text
    lea rsi, [rip+epilogue]
    call emit_text
    mov qword ptr [rip+definition_count], 1
    ret

# Emit a balanced binary decision tree over [R14, R15). The lower half
# handles values below the first member of the upper half. Each recursive
# call preserves the enclosing branch number and both input bounds.
.Lch_tree:
    lea eax, [r14+1]
    cmp eax, r15d
    je .Lch_leaf
    push rbx
    push r14
    push r15
    lea eax, [r14+r15]
    shr eax, 1
    mov r15d, eax
    lea rax, [rip+.Lcu_names]
    call .Lsc_load
    lea rax, [rip+.Lch_ranges]
    mov edx, [rax+r15*8]
    call .Lsc_constant
    mov edx, 2
    call .Lsc_begin
    call .Lch_tree
    call .Lsc_else_branch
    mov r14d, r15d
    mov r15, [rsp]
    call .Lch_tree
    call .Lsc_end
    pop r15
    pop r14
    pop rbx
    ret
.Lch_leaf:
    lea rax, [rip+.Lcu_names]
    call .Lsc_load
    lea rax, [rip+.Lch_ranges]
    mov edx, [rax+r14*8]
    call .Lsc_constant
    lea rax, [rip+.Lch_ranges]
    mov edx, [rax+r14*8+4]
    sub edx, [rax+r14*8]
    jz 1f
    # Unsigned subtraction also rejects an argument below the lower bound.
    push rdx
    lea rsi, [rip+sub_op]
    call emit_text
    pop rdx
    call .Lsc_constant
    mov edx, 3
    jmp .Lsc_decide
1:  xor edx, edx
    jmp .Lsc_decide
