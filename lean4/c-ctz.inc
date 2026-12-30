# SPDX-License-Identifier: Apache-2.0
# Dedicated reader for the unboxed tail loop emitted by the Lean C backend:
#   (word v, uint8_t c) -> uint8_t
#   while ((v & 1) == 0) { v >>= 1; c += step; }
# The mathematical domain excludes v == 0. The generated standalone
# UInt64 entry returns 256 on that input. No call to the loop is emitted.
# Names are compared by declaration position, never by lucky spellings.
.section .rodata
.Ltz_goto: .asciz "goto"
.section .bss
.Ltz_step: .long 0
.text

.macro tz_word symbol
    lea rsi, [rip+\symbol]
    call .Lcu_equal
    jne fail_syntax
    call .Lcu_token
.endm

# Each temporary gets a new, unique v_..._ spelling in the ordinary
# symbol table. "word" always denotes the width from the first parameter.
.macro tz_declare type
    call .Lsc_type
.ifc \type,word
    cmp al, [r14+48]
.else
    cmp eax, \type
.endif
    jne fail_syntax
    call .Lcu_token
    call .Lcu_declare
    call .Lcu_token
    cu_char 59
.endm

.macro tz_name index
    call .Lcu_find
    lea rdx, [rip+.Lcu_names+.Lcu_entry_size*\index]
    cmp rax, rdx
    jne fail_syntax
    call .Lcu_token
.endm

.macro tz_assign index
    tz_name \index
    cu_char 61
.endm

.macro tz_constant index, value
    tz_assign \index
    movzx edi, byte ptr [r14+48]
    call .Lsc_decimal
    cmp rdx, \value
    jne fail_syntax
    call .Lcu_token
    cu_char 59
.endm

# Check the width encoded in the actual Lean primitive as well as both
# argument positions. Use only the spelling table of the scalar reader.
.macro tz_call index, op, a, b
    tz_assign \index
.ifc \op,add
    tz_word .Lsc_name_lean_uint8_add
.else
    cmp byte ptr [r14+48], 8
    jne 1f
    tz_word .Lsc_name_lean_uint8_\op
    jmp 2f
1:
    cmp byte ptr [r14+48], 16
    jne 1f
    tz_word .Lsc_name_lean_uint16_\op
    jmp 2f
1:
    cmp byte ptr [r14+48], 32
    jne 1f
    tz_word .Lsc_name_lean_uint32_\op
    jmp 2f
1:
    cmp byte ptr [r14+48], 64
    jne 1f
    tz_word .Lsc_name_lean_uint64_\op
    jmp 2f
1:
    jmp fail_syntax
2:
.endif
    cu_char 40
    tz_name \a
    cu_char 44
    tz_name \b
    cu_char 41
    cu_char 59
.endm

.Ltz_read:
    cmp dword ptr [rip+.Lsc_count], 1
    jne fail_syntax
    cmp dword ptr [r14+40], 8
    jne fail_syntax
    cmp dword ptr [r14+44], 2
    jne fail_syntax
    cmp byte ptr [r14+49], 8
    jne fail_syntax
    cu_char 123
    tz_declare word
    tz_declare word
    tz_declare word
    tz_declare 8
    tz_constant 2, 1
    tz_call 3, land, 0, 2
    tz_constant 4, 0
    tz_call 5, dec_eq, 3, 4
    tz_word .Lsc_if
    cu_char 40
    tz_name 5
    cmp r12, r13
    jae fail_syntax
    cmp byte ptr [r12], 61
    jne fail_syntax
    cu_char 61
    cu_char 61
    mov edi, 8
    call .Lsc_decimal
    test rdx, rdx
    jnz fail_syntax
    call .Lcu_token
    cu_char 41
    cu_char 123
    cu_word ret
    tz_name 1
    cu_char 59
    cu_char 125
    tz_word .Lsc_else
    cu_char 123
    tz_declare word
    tz_declare 8
    tz_declare 8
    tz_call 6, shift_right, 0, 2
    tz_assign 7
    mov edi, 8
    call .Lsc_decimal
    mov [rip+.Ltz_step], edx
    call .Lcu_token
    cu_char 59
    tz_call 8, add, 1, 7
    tz_assign 0
    tz_name 6
    cu_char 59
    tz_assign 1
    tz_name 8
    cu_char 59
    tz_word .Ltz_goto
    cu_word start
    cu_char 59
    cu_char 125
    cu_char 125
    cmp al, 125
    jne fail_syntax

# Use a single temporary at rbp-24 for h = v & -v (at most one bit).
# For nonzero v this is exactly 2^ctz(v). Bit j of the desired index
# equals (-(h & mask[j])) >> 63. It is one iff h intersects that mask.
# The shared assembler understands every fragment below on both targets.
    lea rax, [rip+.Lcu_names]
    call .Lsc_load
    lea rax, [rip+.Lcu_names]
    call .Lsc_load
    lea rsi, [rip+neg_op]
    call emit_text
    lea rsi, [rip+bit_and_op]
    call emit_text
    lea rax, [rip+.Lcu_names+.Lcu_entry_size*2]
    mov qword ptr [rax+16], 3
    mov dword ptr [rax+24], 64
    call .Lsc_load
    xor edx, edx
    call .Lsc_constant
    xor edx, edx
    call .Lsc_begin
    mov edx, 256
    call .Lsc_constant
    call .Lsc_else_branch

.macro tz_bit mask, weight
    lea rax, [rip+.Lcu_names+.Lcu_entry_size*2]
    call .Lsc_load
    mov rdx, \mask
    call .Lsc_constant
    lea rsi, [rip+bit_and_op]
    call emit_text
    lea rsi, [rip+neg_op]
    call emit_text
    mov edx, 63
    call .Lsc_constant
    lea rsi, [rip+shr_op]
    call emit_text
.if \weight != 1
    mov edx, \weight
    call .Lsc_constant
    lea rsi, [rip+mul_op]
    call emit_text
    lea rsi, [rip+add_op]
    call emit_text
.endif
.endm

    tz_bit 0xaaaaaaaaaaaaaaaa, 1
    tz_bit 0xcccccccccccccccc, 2
    tz_bit 0xf0f0f0f0f0f0f0f0, 4
    cmp byte ptr [r14+48], 8
    je .Ltz_add
    tz_bit 0xff00ff00ff00ff00, 8
    cmp byte ptr [r14+48], 16
    je .Ltz_add
    tz_bit 0xffff0000ffff0000, 16
    cmp byte ptr [r14+48], 32
    je .Ltz_add
    tz_bit 0xffffffff00000000, 32
.Ltz_add:
    mov edx, [rip+.Ltz_step]
    cmp edx, 1
    je 1f
    call .Lsc_constant
    lea rsi, [rip+mul_op]
    call emit_text
1:  lea rax, [rip+.Lcu_names+.Lcu_entry_size]
    call .Lsc_load
    lea rsi, [rip+add_op]
    call emit_text
    mov eax, 8
    call .Lsc_truncate
    call .Lsc_end
    # Drop h under the answer so the canonical decoder sees exactly
    # one result on entry to the shared epilogue.
    lea rsi, [rip+close_let]
    call emit_text
    mov al, 125
    ret
