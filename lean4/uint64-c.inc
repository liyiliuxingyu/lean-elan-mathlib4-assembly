# SPDX-License-Identifier: Apache-2.0
# Read one named, unboxed straight-line export from trusted Lean-generated C.
# Only the selected declaration and definition are compiled. No preprocessor,
# boxed wrapper, arbitrary C expression or call to a user function is evaluated.
# Keep the same code generator, object format, runtime stub and CLI data path
# as the direct UInt64 compiler.
.equ CU_NAMES, 518
.ifdef C_SCALAR
.equ CU_MAX_ID, 255
.equ .Lcu_entry_size, 32                      # add local type and lifetime
.else
.equ CU_MAX_ID, 127
.equ .Lcu_entry_size, 24
.endif

.section .bss
.balign 8
.Lcu_name:       .quad 0
.Lcu_n:          .quad 0
.Lcu_proto:      .quad 0
.Lcu_body:       .quad 0
.Lcu_bytes:      .quad 0
.Lcu_ar:         .quad 0
.Lcu_declared:   .quad 0
.Lcu_bound:      .quad 0
.Lcu_names:      .skip .Lcu_entry_size * CU_NAMES    # spelling pointer, length, one-based stack slot

.section .rodata
.Lcu_asm:     .asciz "--asm"
.Lcu_obj:     .asciz "--object"
.Lcu_prog:    .asciz "--program"
.Lcu_help:    .asciz "--help"
.Lcu_head:    .ascii "// Lean compiler output"
.equ CU_HEAD_N, .-.Lcu_head
.ifdef C_SCALAR
.Lcu_export:  .ascii "LEAN_EXPORT "
.else
.Lcu_export:  .ascii "LEAN_EXPORT uint64_t "
.endif
.equ CU_EXPORT_N, .-.Lcu_export
.Lcu_prologue:
    .asciz "#include <lean/lean.h>"
    .asciz "#if defined(__clang__)"
    .asciz "#pragma clang diagnostic ignored \"-Wunused-parameter\""
    .asciz "#pragma clang diagnostic ignored \"-Wunused-label\""
    .asciz "#elif defined(__GNUC__) && !defined(__CLANG__)"
    .asciz "#pragma GCC diagnostic ignored \"-Wunused-parameter\""
    .asciz "#pragma GCC diagnostic ignored \"-Wunused-label\""
    .asciz "#pragma GCC diagnostic ignored \"-Wunused-but-set-variable\""
    .asciz "#endif"
    .asciz "#ifdef __cplusplus"
    .asciz "extern \"C\" {"
    .asciz "#endif"
    .byte 0
.Lcu_trailer:
    .asciz "#ifdef __cplusplus"
    .asciz "}"
    .asciz "#endif"
    .byte 0
.Lcu_module_line: .asciz "// Module: "
.Lcu_import_line: .asciz "// Imports:"
.Lcu_u64:     .asciz "uint64_t"
.Lcu_start:   .asciz "_start"
.Lcu_ret:     .asciz "return"

.irp op,add,sub,mul,div,mod,land,lor,xor,shift_left,shift_right,neg,complement
.Lcu_op_\op: .asciz "lean_uint64_\op"
.endr
.balign 4
.Lcu_ops:
.macro cu_op name, ins, arity=2
    .long .Lcu_op_\name-.Lcu_ops, \ins-.Lcu_ops, \arity
.endm
    cu_op add, add_op
    cu_op sub, sub_op
    cu_op mul, mul_op
    cu_op div, div_op
    cu_op mod, mod_op
    cu_op land, bit_and_op
    cu_op lor, bit_or_op
    cu_op xor, bit_xor_op
    cu_op shift_left, shl_op
    cu_op shift_right, shr_op
    cu_op neg, neg_op, 1
    cu_op complement, complement_op, 1
    .long 0, 0, 0

.text
# Compare zero-terminated command-line arguments, returning ZF on equality.
.Lcu_arg_eq:
    lodsb
    cmp al, [rdi]
    jne 1f
    inc rdi
    test al, al
    jnz .Lcu_arg_eq
1:  ret

.globl cu64_options
cu64_options:
    mov r8, rdi
    cmp qword ptr [r8], 2
    jne .Lcu_modes
    mov rdi, [r8+16]
    lea rsi, [rip+.Lcu_help]
    call .Lcu_arg_eq
    jne .Lcu_usage
    mov rdi, -1
    ret
.ifdef C_PAIR
.equ .Lcu_argc, 5
.else
.equ .Lcu_argc, 4
.endif
.Lcu_modes:
    cmp qword ptr [r8], .Lcu_argc
    jb .Lcu_usage
    mov rdi, [r8+16]
    lea rsi, [rip+.Lcu_asm]
    call .Lcu_arg_eq
    jne .Lcu_binary
    cmp qword ptr [r8], .Lcu_argc
    jne .Lcu_usage
    jmp .Lcu_input
.Lcu_binary:
    cmp qword ptr [r8], .Lcu_argc+1
    jne .Lcu_usage
    mov rdi, [r8+(.Lcu_argc+1)*8]
    cmp byte ptr [rdi], 0
    je .Lcu_usage
    mov [rip+native_object_path], rdi
    mov rdi, [r8+16]
    lea rsi, [rip+.Lcu_obj]
    call .Lcu_arg_eq
    je .Lcu_input
    mov rdi, [r8+16]
    lea rsi, [rip+.Lcu_prog]
    call .Lcu_arg_eq
    jne .Lcu_usage
    mov rdi, [r8+(.Lcu_argc+1)*8]
    mov [rip+native_program_path], rdi
.Lcu_input:
.ifdef C_PAIR
    mov rdi, [r8+40]
    cmp byte ptr [rdi], 0
    je .Lcu_usage
    cmp word ptr [rdi], 45
    je .Lcu_usage
    mov [rip+pair_path], rdi
.endif
    mov rsi, [r8+24]
    mov [rip+.Lcu_name], rsi
    xor ecx, ecx
1:  mov al, [rsi+rcx]
    test al, al
    jz 2f
    call .Lcu_word
    jnc .Lcu_usage
    inc ecx
    cmp ecx, CU_MAX_ID
    jbe 1b
    jmp .Lcu_usage
2:  cmp ecx, 3
    jb .Lcu_usage
    cmp word ptr [rsi], 0x5f6c         # l_
.ifdef C_SCALAR
    je 8f
    cmp ecx, 4
    jb .Lcu_usage
    cmp word ptr [rsi], 0x706c          # lp_
    jne .Lcu_usage
    cmp byte ptr [rsi+2], 95
    jne .Lcu_usage
8:
.else
    jne .Lcu_usage
.endif
    mov [rip+.Lcu_n], rcx
    mov rdi, [r8+32]
    cmp byte ptr [rdi], 0
    jne 3f
.Lcu_usage:
    xor edi, edi
3:  ret

# CF = an ASCII identifier character.
.Lcu_word:
    cmp al, 95
    je 3f
    cmp al, 48
    jb 2f
    cmp al, 57
    jbe 3f
    cmp al, 65
    jb 2f
    cmp al, 90
    jbe 3f
    cmp al, 97
    jb 2f
    cmp al, 122
    jbe 3f
2:  clc
    ret
3:  stc
    ret

# Locate the two line-leading canonical headers without treating any
# input substring as a command. Refuse ambiguous headers, NUL, comments
# spanning lines and C line splices. R12 advances, R13 is one past EOF.
.ifdef C_PAIR
.include "c-pair.inc"
.endif
.Lcu_locate:
.ifdef C_PAIR
    mov qword ptr [rip+.Lpx_proto], 0
.endif
    lea r12, [rip+source]
    mov r13, [rip+source_end]
.Lcu_header:
.ifdef C_PAIR
    # Windows has already stripped a leading BOM from the caller.
.ifdef WIN64
    cmp r13, [rip+source_end]
    je 1f
.endif
    cmp word ptr [r12], 0xbbef
    jne 1f
    cmp byte ptr [r12+2], 0xbf
    jne 1f
    add r12, 3
1:
.else
.ifndef WIN64
    cmp word ptr [r12], 0xbbef
    jne 1f
    cmp byte ptr [r12+2], 0xbf
    jne 1f
    add r12, 3
1:
.endif
.endif
    mov rax, r13
    sub rax, r12
    cmp rax, CU_HEAD_N+1
    jb fail_syntax
    mov rdi, r12
    lea rsi, [rip+.Lcu_head]
    mov ecx, CU_HEAD_N
    repe cmpsb
    jne fail_syntax
    mov r12, rdi
    call .Lcu_eol
    lea rsi, [rip+.Lcu_module_line]
    call .Lcu_metadata
    lea rsi, [rip+.Lcu_import_line]
    call .Lcu_metadata
    lea rsi, [rip+.Lcu_prologue]
    call .Lcu_block
.Lcu_line:
    cmp r12, r13
    jae fail_syntax
    mov [rip+token_start], r12
    cmp byte ptr [r12], 35
    je .Lcu_close
.ifdef C_PAIR
    cmp byte ptr [r12], 117
    jne 1f
    call .Lpx_plain
    jmp .Lcu_next_line
1:
.endif
    mov rax, r13
    sub rax, r12
    mov rcx, [rip+.Lcu_n]
    add rcx, CU_EXPORT_N+1
    cmp rax, rcx
    jb .Lcu_next_line
    lea rsi, [rip+.Lcu_export]
    mov ecx, CU_EXPORT_N
    mov rdi, r12
    repe cmpsb
    jne .Lcu_next_line
.ifdef C_SCALAR
    call .Lsc_header
    test r9d, r9d
    jz .Lcu_next_line
.endif
    mov rsi, [rip+.Lcu_name]
    mov rcx, [rip+.Lcu_n]
    repe cmpsb
    jne .Lcu_next_line
    mov al, [rdi]
    call .Lcu_word
    jc .Lcu_next_line
    cmp al, 40                         # (
    jne fail_syntax
    cmp qword ptr [rip+.Lcu_proto], 0
    jne .Lcu_second
.ifdef C_SCALAR
    mov [rip+.Lsc_result], r9d
.endif
    mov [rip+.Lcu_proto], rdi
    jmp .Lcu_next_line
.Lcu_second:
    cmp qword ptr [rip+.Lcu_body], 0
    jne fail_duplicate
.ifdef C_SCALAR
    cmp r9d, [rip+.Lsc_result]
    jne fail_syntax
.endif
    mov [rip+.Lcu_body], rdi
    jmp .Lcu_next_line
.Lcu_next_line:
    cmp r12, r13
    jae fail_syntax
    mov al, [r12]
    inc r12
    test al, al
    jz fail_syntax
    cmp al, 10
    je .Lcu_line
.ifdef C_SCALAR
    cmp al, 34                        # a quoted static string can contain '#'
    je .Lsc_string
    cmp al, 37                        # no %: digraph
    jne 3f
    cmp byte ptr [r12], 58
    je fail_syntax
3:  cmp al, 47
    jne 4f
    cmp byte ptr [r12], 47
    je fail_syntax
4:
.endif
    cmp al, 35                        # no other C directives
    je fail_syntax
    cmp al, 13
    jne 1f
    cmp byte ptr [r12], 10            # source includes zero padding
    jne fail_syntax
1:  cmp al, 47
    jne 2f
    cmp byte ptr [r12], 42
    je fail_syntax
2:  cmp al, 92
    jne .Lcu_next_line
    cmp byte ptr [r12], 10
    je fail_syntax
    cmp byte ptr [r12], 13
    jne .Lcu_next_line
    jmp fail_syntax
.Lcu_close:
    lea rsi, [rip+.Lcu_trailer]
    call .Lcu_block
    cmp r12, r13
    jne fail_syntax
.ifdef C_PAIR
    jmp .Lpx_end
.else
    cmp qword ptr [rip+.Lcu_body], 0
    je fail_syntax
    mov r12, [rip+.Lcu_proto]
    ret
.endif

# Only the fixed Lean 4.39 prologue and trailer are recognized. An
# extra conditional or a redefinition could change the code selected.
.Lcu_text:
    mov [rip+token_start], r12
1:  lodsb
    test al, al
    jz 2f
    cmp r12, r13
    jae fail_syntax
    cmp al, [r12]
    jne fail_syntax
    inc r12
    jmp 1b
2:  ret

.Lcu_metadata:
    call .Lcu_text
1:  cmp r12, r13
    jae fail_syntax
    mov al, [r12]
    cmp al, 13
    je .Lcu_eol
    cmp al, 10
    je .Lcu_eol
    cmp al, 32
    jb fail_syntax
    cmp al, 92
    je fail_syntax
    inc r12
    jmp 1b

.Lcu_block:
    call .Lcu_text
    call .Lcu_eol
    cmp byte ptr [rsi], 0
    jne .Lcu_block
    ret

.Lcu_eol:
    cmp r12, r13
    je 2f
    mov al, [r12]
    inc r12
    cmp al, 10
    je 2f
    cmp al, 32
    je .Lcu_eol
    cmp al, 9
    je .Lcu_eol
    cmp al, 13
    jne fail_syntax
    cmp byte ptr [r12], 10
    jne fail_syntax
    inc r12
2:  ret

# Tokenize identifiers and unsigned literals as whole words. Punctuation
# is always a single token. The owner of the last closing brace checks EOL.
.Lcu_token:
    mov [rip+token_start], r12
    cmp r12, r13
    jae fail_syntax
    mov al, [r12]
    inc r12
    cmp al, 32
    je .Lcu_token
    cmp al, 9
    je .Lcu_token
    cmp al, 10
    je .Lcu_token
    cmp al, 13
    je .Lcu_token
    call .Lcu_word
    jnc 2f
1:  cmp r12, r13
    jae 2f
    mov al, [r12]
    call .Lcu_word
    jnc 2f
    inc r12
    jmp 1b
2:  mov rdi, [rip+token_start]
    mov rcx, r12
    sub rcx, rdi
    cmp rcx, CU_MAX_ID
    ja fail_limit
    mov [rip+.Lcu_bytes], rcx
    mov al, [rdi]
    ret

# RSI points to a constant keyword. Equal tokens return ZF.
.Lcu_equal:
    mov rdi, [rip+token_start]
    mov rcx, [rip+.Lcu_bytes]
1:  lodsb
    test al, al
    jz 2f
    cmp al, [rdi]
    jne 3f
    inc rdi
    dec rcx
    jnz 1b
    cmp byte ptr [rsi], 0
    ret
2:  cmp rcx, 0
3:  ret

.macro cu_char ch
    cmp al, \ch
    jne fail_syntax
    call .Lcu_token
.endm
.macro cu_word name
    lea rsi, [rip+.Lcu_\name]
    call .Lcu_equal
    jne fail_syntax
    call .Lcu_token
.endm

# Small per-function symbol table. Bound the number of entries and
# compare the whole spelling. Names are never passed to the assembler.
.Lcu_find:
    mov rdx, [rip+.Lcu_bytes]
    cmp edx, 4
    jb fail_syntax
    mov rdi, [rip+token_start]
    cmp word ptr [rdi], 0x5f76         # v_
    jne fail_syntax
    cmp byte ptr [rdi+rdx-1], 95
    jne fail_syntax
    lea rax, [rip+.Lcu_names]
    mov r8d, [rip+.Lcu_declared]
1:  test r8d, r8d
    jz 3f
    cmp rdx, [rax+8]
    jne 2f
    mov rsi, [rax]
    mov rdi, [rip+token_start]
    mov rcx, rdx
    repe cmpsb
    je 4f
2:  add rax, .Lcu_entry_size
    dec r8d
    jmp 1b
3:
.ifdef C_FLOW
    jmp .Lfl_var
.else
    xor eax, eax
.endif
4:  ret

.Lcu_declare:
    call .Lcu_find
    test rax, rax
    jnz fail_duplicate
    mov rdx, [rip+.Lcu_declared]
    cmp edx, CU_NAMES
    jae fail_limit
    mov rcx, rdx
    sub rcx, [rip+parameter_count]
    cmp rcx, 512
    jae fail_limit
.ifdef C_SCALAR
    lea rcx, [rdx*4]
.else
    lea rcx, [rdx+rdx*2]
.endif
    lea rax, [rip+.Lcu_names]
    lea rax, [rax+rcx*8]
    mov rdi, [rip+token_start]
    mov [rax], rdi
    mov rdi, [rip+.Lcu_bytes]
    mov [rax+8], rdi
.ifdef C_SCALAR
    mov qword ptr [rax+16], 0
    mov qword ptr [rax+24], 0
.endif
    inc qword ptr [rip+.Lcu_declared]
    ret

.ifdef C_SCALAR
.include "c-scalar.inc"
.else
.Lcu_reference:
    call .Lcu_find
    test rax, rax
    jz fail_syntax
    mov rdx, [rax+16]
    test edx, edx
    jz fail_syntax
    cmp rdx, [rip+parameter_count]
    ja 1f
    dec edx
    lea rsi, [rip+arg_ops]
    movsxd rax, dword ptr [rsi+rdx*4]
    add rsi, rax
    call emit_text
    jmp .Lcu_token
1:  shl rdx, 3
    push rdx
    lea rsi, [rip+local_prefix]
    call emit_text
    pop rdx
    call emit_hex
    lea rsi, [rip+local_suffix]
    call emit_text
    jmp .Lcu_token

# Match a canonical decimal constant with the ULL suffix. Reject
# leading zeroes, oversized values and all other casts or suffixes.
.Lcu_number:
    mov rsi, [rip+token_start]
    mov rcx, [rip+.Lcu_bytes]
    sub rcx, 3
    cmp rcx, 1
    jb fail_syntax
    cmp rcx, 20
    ja fail_syntax
    cmp byte ptr [rsi+rcx], 85
    jne fail_syntax
    cmp word ptr [rsi+rcx+1], 0x4c4c
    jne fail_syntax
    cmp ecx, 1
    je 1f
    cmp byte ptr [rsi], 48
    je fail_syntax
1:  xor eax, eax
    mov r10d, 10
2:  movzx r9d, byte ptr [rsi]
    sub r9d, 48
    cmp r9d, 9
    ja fail_syntax
    mul r10
    test rdx, rdx
    jnz fail_syntax
    add rax, r9
    jc fail_syntax
    inc rsi
    dec ecx
    jnz 2b
    push rax
    lea rsi, [rip+immediate]
    call emit_text
    pop rdx
    call emit_hex
    lea rsi, [rip+push_rax]
    call emit_text
    jmp .Lcu_token

.Lcu_value:
    cmp al, 48
    jb .Lcu_operation
    cmp al, 57
    jbe .Lcu_number
.Lcu_operation:
    lea r14, [rip+.Lcu_ops]
1:  movsxd rsi, dword ptr [r14]
    test rsi, rsi
    jz fail_syntax
    lea rdx, [rip+.Lcu_ops]
    add rsi, rdx
    call .Lcu_equal
    je 2f
    add r14, 12
    jmp 1b
2:  call .Lcu_token
    cu_char 40
    call .Lcu_reference
    cmp dword ptr [r14+8], 2
    jne 3f
    cu_char 44
    call .Lcu_reference
3:  cu_char 41
    push rax
    movsxd rsi, dword ptr [r14+4]
    lea rdx, [rip+.Lcu_ops]
    add rsi, rdx
    call emit_text
    pop rax
    ret

.Lcu_function:
    push r12
    push r13
    call .Lcu_locate
    call .Lcu_token
    cu_char 40
.Lcu_sig:
    cu_word u64
    inc qword ptr [rip+.Lcu_ar]
    cmp qword ptr [rip+.Lcu_ar], 6
    ja fail_limit
    cmp al, 44
    jne 1f
    call .Lcu_token
    jmp .Lcu_sig
1:  cu_char 41
    cmp al, 59
    jne fail_syntax
    call .Lcu_eol
    mov r12, [rip+.Lcu_body]
    call .Lcu_token
    cu_char 40
    xor edx, edx
    call emit_symbol
    lea rsi, [rip+entry]
    call emit_text
.Lcu_param:
    cu_word u64
    call .Lcu_declare
    mov rdx, [rip+.Lcu_bound]
    cmp rdx, [rip+.Lcu_ar]
    jae fail_syntax
    inc qword ptr [rip+.Lcu_bound]
    lea rcx, [rdx+1]
    mov [rax+16], rcx
    lea rsi, [rip+save_ops]
    movsxd rax, dword ptr [rsi+rdx*4]
    add rsi, rax
    call emit_text
    call .Lcu_token
    cmp al, 44
    jne 1f
    call .Lcu_token
    jmp .Lcu_param
1:  mov rdx, [rip+.Lcu_bound]
    cmp rdx, [rip+.Lcu_ar]
    jne fail_syntax
    mov [rip+parameter_count], rdx
    cu_char 41
    cu_char 123
    cu_word start
    cu_char 58
    cu_char 123
.Lcu_declarations:
    lea rsi, [rip+.Lcu_u64]
    call .Lcu_equal
    jne .Lcu_assign
    call .Lcu_token
    call .Lcu_declare
    call .Lcu_token
    cu_char 59
    jmp .Lcu_declarations
.Lcu_assign:
    lea rsi, [rip+.Lcu_ret]
    call .Lcu_equal
    je .Lcu_result
    call .Lcu_find
    test rax, rax
    jz fail_syntax
    cmp qword ptr [rax+16], 0
    jne fail_syntax
    mov r15, rax
    call .Lcu_token
    cu_char 61
    call .Lcu_value
    cmp al, 59
    jne fail_syntax
    mov rdx, [rip+.Lcu_bound]
    inc rdx
    mov [rip+.Lcu_bound], rdx
    mov [r15+16], rdx                 # publish only after the RHS
    call .Lcu_token
    jmp .Lcu_assign
.Lcu_result:
    mov rdx, [rip+.Lcu_bound]
    cmp rdx, [rip+.Lcu_declared]
    jne fail_syntax
    call .Lcu_token
    call .Lcu_reference
    cu_char 59
    cu_char 125
    cmp al, 125
    jne fail_syntax
    call .Lcu_eol
    mov r14, [rip+.Lcu_bound]
    sub r14, [rip+parameter_count]
    jz 2f
1:  lea rsi, [rip+close_let]
    call emit_text
    dec r14d
    jnz 1b
2:  lea rsi, [rip+epilogue]
    call emit_text
    mov qword ptr [rip+definition_count], 1
    pop r13
    pop r12
    ret
.endif
