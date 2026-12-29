# SPDX-License-Identifier: Apache-2.0
.intel_syntax noprefix
.include "defs.inc"
.ifdef CORE_CHECK
.include "core.inc"
.endif
.section .bss
.align 16
.globl token, token_name, token_number, previous_end
token: .quad 0
previous_end: .quad 0
token_number: .quad 0
.ifdef U64_COMPILER
.globl token_oversized
token_oversized: .quad 0
.endif
token_name: .quad 0
name_count: .quad 0
# Each occupied hash slot stores source pointer, length, token kind and a
# flag indicating an existing declaration. Interned slot addresses are stable.
names: .skip MAX_NAMES * 32
.section .rodata
special_words:
.ifdef CORE_CHECK
    .byte T_EXAMPLE
    .asciz "example"
    .byte T_SORT
    .asciz "Sort"
    .byte T_TYPE
    .asciz "Type"
    .byte T_FORALL
    .asciz "forall"
.endif
    .byte T_THEOREM
    .asciz "theorem"
    .byte T_DEF
    .asciz "def"
    .byte T_LET
    .asciz "let"
.ifdef U64_COMPILER
    .byte T_UINT64
    .asciz "UInt64"
    .byte T_IF
    .asciz "if"
    .byte T_THEN
    .asciz "then"
    .byte T_ELSE
    .asciz "else"
.else
    .byte T_HAVE
    .asciz "have"
    .byte T_BY
    .asciz "by"
.endif
    .byte T_FUN
    .asciz "fun"
    .byte T_PROP
    .asciz "Prop"
    .byte T_ANON
    .asciz "_"
    .byte 0
.include "init-words.inc"
.section .text
.globl init_words, next_token, intern_word
init_words:
    push rbx
    push r12
    lea rbx, [rip + reserved_words]
    mov r12d, T_RESERVED
    call .load_list
    lea rbx, [rip + root_names]
    mov r12d, -1
    call .load_list
    lea rbx, [rip + special_words]
.special:
    movzx r12d, byte ptr [rbx]
    inc rbx
    test r12d, r12d
    jz .init_done
    call .load_word
    jmp .special
.init_done:
    pop r12
    pop rbx
    ret
.load_list:
    cmp byte ptr [rbx], 0
    je .list_done
    call .load_word
    jmp .load_list
.list_done:
    ret
.load_word:
    mov rdi, rbx
    xor esi, esi
.length:
    cmp byte ptr [rbx + rsi], 0
    je .loaded
    inc rsi
    jmp .length
.loaded:
    lea rbx, [rbx + rsi + 1]
    call intern_word
    cmp r12d, -1
    je .root_name
    mov [rax + 16], r12
    ret
.root_name:
    mov qword ptr [rax + 24], 1
    ret

# Intern the byte slice (rdi, rsi), returning its slot. The multiplication
# mixes identifiers before linear probing. Always compare the full spelling.
intern_word:
    mov r8, rdi
    mov r9, rsi
    mov eax, 2166136261
    xor ecx, ecx
.hash:
    cmp rcx, r9
    jae .probe
    movzx edx, byte ptr [r8 + rcx]
    xor eax, edx
    imul eax, eax, 16777619
    inc rcx
    jmp .hash
.probe:
    lea r10, [rip + names]
.slot:
    and eax, MAX_NAMES - 1
    mov edx, eax
    shl rdx, 5
    add rdx, r10
    cmp qword ptr [rdx], 0
    je .new
    cmp [rdx + 8], r9
    jne .collision
    mov rdi, [rdx]
    mov rsi, r8
    mov rcx, r9
    repe cmpsb
    je .found
.collision:
    sub qword ptr [rip + fuel], 1
    jz fail_limit
    inc eax
    jmp .slot
.new:
    cmp dword ptr [rip + name_count], MAX_NAMES / 2
    jae fail_limit
    inc dword ptr [rip + name_count]
    mov [rdx], r8
    mov [rdx + 8], r9
    mov qword ptr [rdx + 16], T_ID
.found:
    mov rax, rdx
    ret

next_token:
    mov rdi, [rip + cursor]
    mov [rip + previous_end], rdi
    mov r8, [rip + source_end]
.skip:
    mov [rip + token_start], rdi
    cmp rdi, r8
    jae .eof
    movzx eax, byte ptr [rdi]
    cmp al, ' '
    je .blank
    cmp al, 13
    je .crlf
    cmp al, 10
    je .blank
    cmp al, '-'
    je .dash
    cmp al, '+'
    je .plus
    cmp al, '*'
    je .times
    mov edx, eax
    sub dl, '0'
    cmp dl, 9
    jbe .decimal
.ifdef U64_COMPILER
    cmp al, '%'
    je .modulo
    mov edx, T_BIT_OR
    cmp al, '|'
    je .triple
    mov edx, T_BIT_XOR
    cmp al, '^'
    je .triple
    mov edx, T_BIT_AND
    cmp al, '&'
    je .triple
    cmp al, ';'
    je .u64_semicolon
    cmp al, '='
    je .u64_equal
    cmp al, '!'
    je .u64_not_equal
    mov ecx, T_U64_LT
    mov edx, T_SHL
    cmp al, '<'
    je .u64_order
    mov ecx, T_U64_GT
    mov edx, T_SHR
    cmp al, '>'
    je .u64_order
    mov edx, T_COMPLEMENT
    cmp al, '~'
    je .triple
    cmp al, 0xc2
    je .u64_not
.else
.ifdef CORE_CHECK
    cmp al, ','
    je .core_comma
    cmp al, 0xce
    je .core_lambda
.endif
    cmp al, '.'
    je .bullet
    cmp al, '{'
    je .open_brace
    cmp al, '}'
    je .close_brace
    cmp al, ';'
    je .semicolon
    cmp al, '<'
    je .ascii_iff
    cmp al, 0xc2
    je .unicode_not
.endif
    cmp al, '/'
    je .slash
    cmp al, '('
    je .left
    cmp al, ')'
    je .right
    cmp al, ':'
    je .colon
    cmp al, '='
    je .fat
    # Three-byte UTF-8 connectives and rightwards arrow.
    cmp al, 0xe2
    je .unicode_arrow
    cmp al, '_'
    je .word
    or al, 32
    sub al, 'a'
    cmp al, 25
    ja fail_syntax
.word:
.ifndef U64_COMPILER
    xor r11d, r11d
.endif
    mov rsi, rdi
.word_loop:
    inc rsi
    movzx eax, byte ptr [rsi]
    cmp al, '_'
    je .word_loop
    cmp al, 39
    je .word_loop
    mov edx, eax
    sub dl, '0'
    cmp dl, 9
    jbe .word_loop
    or al, 32
    sub al, 'a'
    cmp al, 25
    jbe .word_loop
.ifndef U64_COMPILER
    cmp byte ptr [rsi], '.'
    jne .end_word
    movzx eax, byte ptr [rsi + 1]
    cmp al, '_'
    je .component
    or al, 32
    sub al, 'a'
    cmp al, 25
    ja .end_word
.component:
    mov r11d, T_QUAL
    inc rsi
    jmp .word_loop
.endif
.end_word:
    mov [rip + cursor], rsi
    sub rsi, rdi
.ifndef U64_COMPILER
    push r11
.endif
    call intern_word
    mov [rip + token_name], rax
    mov eax, [rax + 16]
.ifndef U64_COMPILER
    pop rcx
    test ecx, ecx
    cmovnz eax, ecx
.endif
    mov [rip + token], rax
    ret
.crlf:
    cmp byte ptr [rdi + 1], 10
    jne fail_syntax
.blank:
    inc rdi
    jmp .skip
.dash:
    cmp byte ptr [rdi + 1], '>'
    je .arrow2
    cmp byte ptr [rdi + 1], '-'
    jne .minus
    add rdi, 2
.line:
    cmp rdi, r8
    jae .skip
    cmp byte ptr [rdi], 10
    je .skip
    inc rdi
    jmp .line
.slash:
    cmp byte ptr [rdi + 1], '-'
.ifdef U64_COMPILER
    jne .division
.else
    jne fail_syntax
.endif
    # Lean recognizes documentation as syntax in its own right.
    cmp byte ptr [rdi + 2], '-'
    je fail_syntax
    cmp byte ptr [rdi + 2], '!'
    je fail_syntax
    add rdi, 2
    mov ecx, 1
.block:
    cmp rdi, r8
    jae fail_comment
    cmp word ptr [rdi], 0x2d2f
    je .nest
    cmp word ptr [rdi], 0x2f2d
    je .unnest
    inc rdi
    jmp .block
.nest:
    inc ecx
    add rdi, 2
    jmp .block
.unnest:
    add rdi, 2
    dec ecx
    jnz .block
    jmp .skip
.decimal:
    xor r9d, r9d
.ifdef U64_COMPILER
    # Only the UInt64 compiler consumes a reduced machine word. The
    # proposition and core frontends still expect a decimal source slice.
    xor r10d, r10d                   # sticky high bits before reduction
    mov r11d, 10
    cmp byte ptr [rdi], '0'
    jne .u64_need_digit
    lea rax, [rdi+1]
    cmp rax, r8
    jae .u64_need_digit
    movzx eax, byte ptr [rax]
    # Lean does not admit a separator immediately after the initial
    # zero of a decimal numeral. 00_1 and 0x_1 are both well formed.
    cmp al, '_'
    je fail_syntax
    or al, 32                        # fold the case of B, O or X
    cmp al, 'b'
    je .u64_binary
    cmp al, 'o'
    je .u64_octal
    cmp al, 'x'
    jne .u64_need_digit
    mov r11d, 16
    jmp .u64_prefix
.u64_binary:
    mov r11d, 2
    jmp .u64_prefix
.u64_octal:
    mov r11d, 8
.u64_prefix:
    add rdi, 2
.u64_need_digit:
    mov ecx, 1                       # after a prefix or underscore
.u64_read_digit:
    cmp rdi, r8
    jae .u64_number_end
    movzx esi, byte ptr [rdi]
    cmp sil, '_'
    je .u64_separator
    sub esi, '0'
    cmp esi, 9
    jbe .u64_accumulate
    cmp r11d, 16
    jne .u64_number_end
    movzx esi, byte ptr [rdi]
    or esi, 32
    sub esi, 'a'
    cmp esi, 5
    ja .u64_number_end
    add esi, 10
.u64_accumulate:
    cmp esi, r11d
    jae fail_syntax                  # 2 in binary or 8/9 in octal
    mov rax, r9
    mul r11
    add rax, rsi
    adc rdx, 0
    or r10, rdx                      # preserve overflow across all later digits
    mov r9, rax
    inc rdi
    xor ecx, ecx
    jmp .u64_read_digit
.u64_separator:
    inc rdi
    jmp .u64_need_digit
.u64_number_end:
    test ecx, ecx
    jnz fail_syntax
    xor eax, eax
    test r10, r10
    setnz al
    mov [rip + token_oversized], rax
.else
.digit:
    imul r9, r9, 10
    movzx eax, byte ptr [rdi]
    sub eax, '0'
    add r9, rax
    inc rdi
    movzx eax, byte ptr [rdi]
    sub eax, '0'
    cmp eax, 9
    jbe .digit
.endif
    mov [rip + token_number], r9
    mov qword ptr [rip + token], T_NUM
    mov [rip + cursor], rdi
    ret
.plus:
    mov eax, T_ADD
    jmp .single
.minus:
    mov eax, T_SUB
    jmp .single
.ifdef U64_COMPILER
.division:
    mov eax, T_DIV
    jmp .single
.modulo:
    mov eax, T_MOD
    jmp .single
.u64_semicolon:
    mov eax, T_SEMI
    jmp .single
.u64_equal:
    mov eax, T_U64_EQ
    cmp byte ptr [rdi + 1], '='
    je .double
    jmp .single
.u64_not_equal:
    mov eax, T_U64_NE
    cmp byte ptr [rdi + 1], '='
    jne fail_syntax
    jmp .double
.u64_order:
    cmp byte ptr [rdi + 1], al
    je .triple                      # <<< and >>> retain their existing tokens
    mov eax, ecx
    cmp byte ptr [rdi + 1], '='
    jne .single
    inc eax                         # LT -> LE or GT -> GE
    jmp .double
.triple:
    cmp byte ptr [rdi + 1], al
    jne fail_syntax
    cmp byte ptr [rdi + 2], al
    jne fail_syntax
    mov eax, edx
    inc rdi
    jmp .double
.endif
.times:
    mov eax, T_MUL
    jmp .single
.left:
    mov eax, T_LP
    jmp .single
.right:
    mov eax, T_RP
    jmp .single
.colon:
    mov eax, T_COLON
    cmp byte ptr [rdi + 1], '='
    jne .single
    mov eax, T_ASSIGN
    jmp .double
.fat:
    cmp byte ptr [rdi + 1], '>'
    jne fail_syntax
    mov eax, T_FAT
    jmp .double
.ifdef CORE_CHECK
.core_comma:
    mov eax, T_COMMA
    jmp .single
.core_lambda:
    cmp byte ptr [rdi + 1], 0xbb         # U+03BB
    jne fail_syntax
    mov eax, T_FUN
    jmp .double
.endif
.unicode_arrow:
.ifdef CORE_CHECK
    mov eax, T_FORALL
    cmp word ptr [rdi + 1], 0x8088       # U+2200
    je .connective
    mov eax, T_FAT
    cmp word ptr [rdi + 1], 0xa686       # U+21A6
    je .connective
.endif
.ifdef U64_COMPILER
    mov eax, T_AND
    cmp word ptr [rdi + 1], 0xa788       # U+2227
    je .u64_relation
    mov eax, T_OR
    cmp word ptr [rdi + 1], 0xa888       # U+2228
    je .u64_relation
    mov eax, T_U64_NE
    cmp word ptr [rdi + 1], 0xa089       # U+2260
    je .u64_relation
    mov eax, T_U64_LE
    cmp word ptr [rdi + 1], 0xa489       # U+2264
    je .u64_relation
    mov eax, T_U64_GE
    cmp word ptr [rdi + 1], 0xa589       # U+2265
    jne .try_arrow
.u64_relation:
    inc rdi
    jmp .double
.u64_not:
    cmp byte ptr [rdi + 1], 0xac         # U+00AC
    jne fail_syntax
    mov eax, T_NOT
    jmp .double
.try_arrow:
.else
    cmp word ptr [rdi + 1], 0x9486       # U+2194, left-right arrow
    je .iff
    cmp word ptr [rdi + 1], 0xa788       # U+2227, logical and
    je .unicode_and
    cmp word ptr [rdi + 1], 0xa888       # U+2228, logical or
    jne .try_arrow
    mov eax, T_OR
    jmp .connective
.unicode_and:
    mov eax, T_AND
.connective:
    inc rdi
    jmp .double
.ascii_iff:
    cmp word ptr [rdi + 1], 0x3e3b       # remaining bytes of <;>
    jne .try_iff
    mov eax, T_ANDTHEN
    jmp .connective
.try_iff:
    cmp word ptr [rdi + 1], 0x3e2d       # remaining bytes of <->
    jne fail_syntax
.iff:
    mov eax, T_IFF
    jmp .connective
.unicode_not:
    cmp byte ptr [rdi + 1], 0xb7      # U+00B7 tactic bullet
    je .utf8_bullet
    cmp byte ptr [rdi + 1], 0xac      # U+00AC
    jne fail_syntax
    mov eax, T_NOT
    jmp .double
.utf8_bullet:
    inc rdi
.bullet:
    mov eax, T_BULLET
    jmp .single
.open_brace:
    mov eax, T_LBRACE
    jmp .single
.close_brace:
    mov eax, T_RBRACE
    jmp .single
.semicolon:
    mov eax, T_SEMI
    jmp .single
.try_arrow:
.endif
    cmp word ptr [rdi + 1], 0x9286
    jne fail_syntax
    inc rdi
.arrow2:
    mov eax, T_ARROW
.double:
    inc rdi
.single:
    inc rdi
    mov [rip + cursor], rdi
    mov [rip + token], rax
    ret
.eof:
    mov qword ptr [rip + token], T_EOF
    mov [rip + cursor], rdi
    ret
.section .note.GNU-stack,"",@progbits
