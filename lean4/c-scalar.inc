# SPDX-License-Identifier: Apache-2.0
# Scalar exports from the fixed Lean C backend. Reuse the exact prologue,
# tokenizer, name table and emitters used by the UInt64 reader. A source
# name is an identifier only. It never becomes an assembler spelling.
#
# R12 is the source cursor, R13 is EOF, R14 is the function being emitted.
# Function records (64 bytes) contain a name pointer + length, prototype
# and definition cursors, object index (-1 while visiting), result width,
# arity and up to six argument widths. Callees are emitted before callers.
.equ SC_LIMIT, 32
.equ SC_BOX, 128
.equ SC_NAT, 129
.section .bss
.balign 8
.Lsc_records: .skip 64 * SC_LIMIT
.Lsc_count:   .long 0
.Lsc_result:  .long 0
.Lsc_floor:   .quad 0
.Lsc_ndrop:   .quad 0
.Lsc_drops:   .skip 8*CU_NAMES
.Lsc_ncase:   .long 0
.Lsc_cases:   .skip 4*512
.section .rodata
.Lsc_t8:      .asciz "uint8_t"
.Lsc_t16:     .asciz "uint16_t"
.Lsc_t32:     .asciz "uint32_t"
.Lsc_t64:     .asciz "uint64_t"
.Lsc_object:  .asciz "lean_object"
.Lsc_drop:    .asciz "lean_dec"
.Lsc_if:      .asciz "if"
.Lsc_else:    .asciz "else"
.Lsc_switch:  .asciz "switch"
.Lsc_case:    .asciz "case"
.Lsc_default: .asciz "default"
.text

# Only unsigned scalars have an external ABI here. The optional tags
# reader also admits a helper returning a proven small natural number.
# Such a helper uses a private calling convention and can never be the root.
# RDI points just past "LEAN_EXPORT ". Return R9D = 0 on a different line.
.Lsc_header:
    xor r9d, r9d
    mov rcx, r13
    sub rcx, rdi
    sub rcx, [rip+.Lcu_n]
.ifdef C_TAGS
    # Include the opening parenthesis in the bound. The unsigned cases
    # below still need RDI at the start of the result type on a miss.
    cmp rcx, 14
    jb 7f
    cmp dword ptr [rdi], 0x6e61656c       # lean
    jne 7f
    cmp dword ptr [rdi+4], 0x6a626f5f     # _obj
    jne 7f
    cmp dword ptr [rdi+8], 0x2a746365     # ect*
    jne 7f
    cmp byte ptr [rdi+12], 32
    jne 7f
    add rdi, 13
    mov r9d, SC_NAT
    ret
7:
.endif
    cmp rcx, 9
    jb 9f
    cmp dword ptr [rdi], 0x746e6975   # uint
    jne 9f
    cmp dword ptr [rdi+4], 0x20745f38 # 8_t SP
    jne 1f
    add rdi, 8
    mov r9d, 8
    ret
1:  cmp rcx, 10
    jb 9f
    cmp word ptr [rdi+6], 0x745f
    jne 9f
    cmp byte ptr [rdi+8], 32
    jne 9f
    movzx eax, word ptr [rdi+4]
    add rdi, 9
    cmp eax, 0x3631
    jne 2f
    mov r9d, 16
    ret
2:  cmp eax, 0x3233
    jne 3f
    mov r9d, 32
    ret
3:  cmp eax, 0x3436
    jne 9f
    mov r9d, 64
9:  ret

# Remain on a single line while skipping the bytes of a quoted string
# outside the selected function. A backslash consumes one non-control byte.
.Lsc_string:
    cmp r12, r13
    jae fail_syntax
    mov al, [r12]
    inc r12
    cmp al, 32
    jb fail_syntax
    cmp al, 34
    je .Lcu_next_line
    cmp al, 92
    jne .Lsc_string
    cmp r12, r13
    jae fail_syntax
    cmp byte ptr [r12], 32
    jb fail_syntax
    inc r12
    jmp .Lsc_string

# RSI, RDX describe an exact symbol. Preserve them on a miss.
.Lsc_find:
    mov r8d, [rip+.Lsc_count]
    lea rax, [rip+.Lsc_records]
    mov r10, rsi
1:  test r8d, r8d
    jz 3f
    cmp [rax+8], rdx
    jne 2f
    mov rsi, r10
    mov rdi, [rax]
    mov rcx, rdx
    repe cmpsb
    je 4f
2:  add rax, 64
    dec r8d
    jmp 1b
3:  mov rsi, r10
    xor eax, eax
4:  ret

.Lcu_function:
    push r12
    push r13
.ifdef C_CHARS
    call .Lch_start
.else
.ifdef C_CLOSED
    call .Lcl_start
.else
    mov rsi, [rip+.Lcu_name]
    mov rdx, [rip+.Lcu_n]
    call .Lsc_visit
.endif
.endif
.ifdef C_PAIR
    cmp dword ptr [rip+.Lpx_used], 1
    jne fail_scope
.endif
    pop r13
    pop r12
    ret

# Scan the selected block for exported callees first. Then parse the
# complete signature and body again with known callees and checked types.
# Re-entering an in-progress record would form a cycle.
.Lsc_visit:
    guard
    call .Lsc_find
    test rax, rax
    jz 1f
    cmp qword ptr [rax+32], -1
    je fail_syntax
    ret
1:  push r12
    push r14
    push rbx
    mov eax, [rip+.Lsc_count]
    cmp eax, SC_LIMIT
    jae fail_limit
    inc dword ptr [rip+.Lsc_count]
    shl eax, 6
    lea r14, [rip+.Lsc_records]
    add r14, rax
    mov [r14], rsi
    mov [r14+8], rdx
    mov qword ptr [r14+32], -1
    mov [rip+.Lcu_name], rsi
    mov [rip+.Lcu_n], rdx
    mov qword ptr [rip+.Lcu_proto], 0
    mov qword ptr [rip+.Lcu_body], 0
    call .Lcu_locate
    mov [r14+16], r12
    mov r12, [rip+.Lcu_body]
    mov [r14+24], r12
    mov eax, [rip+.Lsc_result]
    mov [r14+40], eax
.ifdef C_TAGS
    cmp eax, SC_NAT
    jne 7f
    cmp dword ptr [rip+.Lsc_count], 1
    je fail_syntax
7:
.endif
    xor ebx, ebx
.Lsc_scan:
    call .Lcu_token
    cmp al, 123
    jne 2f
    inc ebx
    jmp .Lsc_scan
2:  cmp al, 125
    jne 3f
    dec ebx
    js fail_syntax
    jnz .Lsc_scan
    jmp .Lsc_compile
3:  cmp al, 108
    jne .Lsc_scan
    mov rdx, [rip+.Lcu_bytes]
    cmp edx, 3
    jb .Lsc_scan
    mov rsi, [rip+token_start]
    cmp word ptr [rsi], 0x5f6c
    je 4f
    cmp word ptr [rsi], 0x706c
    jne .Lsc_scan
    cmp byte ptr [rsi+2], 95
    jne .Lsc_scan
    cmp edx, 4
    jb fail_syntax
4:
.ifdef C_PAIR
    push r13
.endif
    call .Lsc_visit
.ifdef C_PAIR
    pop r13
.endif
    jmp .Lsc_scan

.Lsc_compile:
.ifdef C_FLOW
    call .Lfl_reset
.endif
    mov qword ptr [rip+parameter_count], 0
    mov qword ptr [rip+.Lcu_declared], 0
    mov qword ptr [rip+.Lcu_bound], 0
    mov r12, [r14+16]
    call .Lcu_token
    cu_char 40
    cmp al, 41
    je .Lsc_end_proto
.Lsc_signature:
    call .Lsc_type
    test eax, eax
    jz fail_syntax
    cmp eax, 64
    ja fail_syntax
    mov ecx, [r14+44]
    cmp ecx, 6
    jae fail_limit
    mov [r14+48+rcx], al
    inc dword ptr [r14+44]
    call .Lcu_token
    cmp al, 44
    jne .Lsc_end_proto
    call .Lcu_token
    jmp .Lsc_signature
.Lsc_end_proto:
    cu_char 41
    cmp al, 59
    jne fail_syntax
    call .Lcu_eol
    mov rdx, [rip+definition_count]
    mov [r14+32], rdx
    call emit_symbol
    lea rsi, [rip+entry]
    call emit_text
    mov r12, [r14+24]
    call .Lcu_token
    cu_char 40
    xor ebx, ebx
    cmp al, 41
    je .Lsc_body
.Lsc_params:
    cmp ebx, [r14+44]
    jae fail_syntax
    call .Lsc_type
    cmp al, [r14+48+rbx]
    jne fail_syntax
    call .Lcu_token
    call .Lcu_declare
    movzx edx, byte ptr [r14+48+rbx]
    mov [rax+24], edx
    lea rdx, [rbx+1]
    mov [rax+16], rdx
    lea rsi, [rip+save_ops]
    movsxd rax, dword ptr [rsi+rbx*4]
    add rsi, rax
    call emit_text
    inc ebx
    call .Lcu_token
    cmp al, 44
    jne .Lsc_body
    call .Lcu_token
    jmp .Lsc_params
.Lsc_body:
    cmp ebx, [r14+44]
    jne fail_syntax
    mov [rip+.Lcu_bound], rbx
    mov [rip+parameter_count], rbx
    cu_char 41
    cu_char 123
    cu_word start
    cu_char 58
.ifdef C_FLOW
    call .Lfl_index
.endif
.ifdef C_CTZ
    call .Ltz_read
.else
    call .Lsc_block
.endif
    cmp al, 125
    jne fail_syntax
    call .Lcu_eol
    lea rsi, [rip+epilogue]
    call emit_text
    inc qword ptr [rip+definition_count]
    pop rbx
    pop r14
    pop r12
    ret

# Return the unsigned width, a local object marker, or zero.
.Lsc_type:
.irp w,8,16,32,64
    lea rsi, [rip+.Lsc_t\w]
    call .Lcu_equal
    jne 1f
    mov eax, \w
    ret
1:
.endr
    lea rsi, [rip+.Lsc_object]
    call .Lcu_equal
    mov eax, 0
    jne 1f
    mov eax, SC_BOX
1:  ret

# Emit a constant and use the same immediate tags as the direct compiler.
.Lsc_constant:
    push rdx
    lea rsi, [rip+immediate]
    call emit_text
    pop rdx
    call emit_hex
    lea rsi, [rip+push_rax]
    jmp emit_text

# EAX holds a scalar width. Keep each value zero extended in a native
# stack word. Incoming arguments may have arbitrary bits above that width.
.Lsc_truncate:
    cmp eax, 64
    jae 1f
    push rax
    mov ecx, eax
    mov edx, 1
    shl rdx, cl
    dec rdx
    call .Lsc_constant
    lea rsi, [rip+bit_and_op]
    call emit_text
    pop rax
1:  ret

# Convert a single canonical decimal token. EDI specifies the destination
# width. The internal marker 129 requests a u-suffixed unsigned constant.
.Lsc_decimal:
    mov rsi, [rip+token_start]
    mov ecx, [rip+.Lcu_bytes]
    cmp edi, 64
    jne 1f
    cmp ecx, 4
    jb fail_syntax
    sub ecx, 3
    cmp byte ptr [rsi+rcx], 85
    jne fail_syntax
    cmp word ptr [rsi+rcx+1], 0x4c4c
    jne fail_syntax
    jmp 2f
1:  cmp edi, SC_NAT
    jne 2f
    dec ecx
    jz fail_syntax
    cmp byte ptr [rsi+rcx], 117
    jne fail_syntax
    mov edi, 32
2:  cmp ecx, 20
    ja fail_syntax
    cmp ecx, 1
    je 3f
    cmp byte ptr [rsi], 48
    je fail_syntax
3:  xor eax, eax
    mov r10d, 10
4:  movzx r9d, byte ptr [rsi]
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
    jnz 4b
    mov rdx, rax
    cmp edi, 64
    jae 5f
    mov ecx, edi
    shr rax, cl
    jnz fail_syntax
5:  ret

.Lsc_bound_name:
    call .Lcu_find
    test rax, rax
    jz fail_syntax
    cmp qword ptr [rax+16], 0
    je fail_syntax
    cmp dword ptr [rax+28], 0
    jne fail_syntax
.ifdef C_FLOW
    call .Lfl_scope
.endif
    ret

# RAX = checked variable record. Return its representation in EAX.
.Lsc_load:
    mov rdx, [rax+16]
    mov eax, [rax+24]
    push rax
    cmp rdx, [rip+parameter_count]
    ja 1f
    dec edx
    lea rsi, [rip+arg_ops]
    movsxd rax, dword ptr [rsi+rdx*4]
    add rsi, rax
    call emit_text
    pop rax
    jmp .Lsc_truncate
1:  shl rdx, 3
    push rdx
    lea rsi, [rip+local_prefix]
    call emit_text
    pop rdx
    call emit_hex
    lea rsi, [rip+local_suffix]
    call emit_text
    pop rax
    ret

# Consume a reference of the exact requested type in EDI. The special
# value zero permits a small unsigned scalar known to fit in a Lean tag.
.Lsc_ref:
    push rdi
    call .Lsc_bound_name
    pop rdi
    test edi, edi
    jnz 1f
    cmp dword ptr [rax+24], 32
    ja fail_syntax
    jmp 2f
1:  cmp [rax+24], edi
    jne fail_syntax
2:  call .Lsc_load
    jmp .Lcu_token

# Inverse branches, one result on the stack from each arm. EBX holds
# the current branch index and is saved by nested statement emitters.
.Lsc_begin:
    mov ebx, [rip+branch_count]
    inc dword ptr [rip+branch_count]
    cmp ebx, 65536
    jae fail_limit
    push rdx
    lea rsi, [rip+compare_op]
    call emit_text
    pop rdx
    lea rsi, [rip+false_jumps]
    movsxd rax, dword ptr [rsi+rdx*4]
    add rsi, rax
    call emit_text
    lea rsi, [rip+else_prefix]
    call .Lsc_destination
    lea rsi, [rip+end_jump]
    jmp emit_text
.Lsc_else_branch:
    lea rsi, [rip+jump]
    call emit_text
    lea rsi, [rip+join_prefix]
    call .Lsc_destination
    lea rsi, [rip+end_jump]
    call emit_text
    lea rsi, [rip+else_prefix]
    jmp .Lsc_label
.Lsc_end:
    lea rsi, [rip+join_prefix]
.Lsc_label:
    call .Lsc_destination
    lea rsi, [rip+end_label]
    jmp emit_text
.Lsc_destination:
    call emit_text
    mov edx, ebx
    jmp emit_hex
.Lsc_decide:
    push rbx
    call .Lsc_begin
    mov edx, 1
    call .Lsc_constant
    call .Lsc_else_branch
    xor edx, edx
    call .Lsc_constant
    call .Lsc_end
    pop rbx
    ret

# Recheck calls against the completed function records and never accept an
# address from the input. Arity zero uses a call with no argument pops.
.Lsc_call:
    mov rsi, [rip+token_start]
    mov rdx, [rip+.Lcu_bytes]
    call .Lsc_find
    test rax, rax
    jz fail_syntax
    mov rdx, [rax+32]
.ifdef C_PAIR
    mov rcx, [rip+token_start]
    mov [rip+error_pos], rcx
    cmp r13, [rax+56]
    je 6f
    cmp r13, [rip+source_end]
    jne fail_scope
    cmp byte ptr [rax+54], 1
    jne fail_scope
    mov dword ptr [rip+.Lpx_used], 1
6:
.endif
    cmp rdx, [rip+definition_count]
    jae fail_syntax
    push r14
    push rbx
    mov r14, rax
    call .Lcu_token
    cu_char 40
    xor ebx, ebx
1:  cmp ebx, [r14+44]
    je 3f
    test ebx, ebx
    jz 2f
    cu_char 44
2:  movzx edi, byte ptr [r14+48+rbx]
    call .Lsc_ref
    inc ebx
    jmp 1b
3:  cmp al, 41
    jne fail_syntax
4:  test ebx, ebx
    jz 5f
    dec ebx
    lea rsi, [rip+pop_ops]
    movsxd rax, dword ptr [rsi+rbx*4]
    add rsi, rax
    call emit_text
    jmp 4b
5:  lea rsi, [rip+call_prep]
    call emit_text
    mov rdx, [r14+32]
    call emit_symbol
    lea rsi, [rip+call_end]
    call emit_text
    mov edx, [r14+40]
    pop rbx
    pop r14
    jmp .Lsc_after_value

# Every descriptor binds the exact C spelling to operand and result
# representations. A zero second operand denotes a unary operation.
.section .rodata
.macro sc_op name, left, right, result, action=0, code=none
.if SC_STRINGS
.Lsc_name_\name: .asciz "\name"
.else
    .long .Lsc_name_\name-.Lsc_ops
    .byte \left, \right, \result, \action
.ifc \code,none
    .long 0
.else
    .long \code-.Lsc_ops
.endif
.endif
.endm
.macro sc_family w
    sc_op lean_uint\w\()_dec_eq, \w, \w, 8, 1
    sc_op lean_uint\w\()_dec_lt, \w, \w, 8, 2
    sc_op lean_uint\w\()_dec_le, \w, \w, 8, 3
    sc_op lean_uint\w\()_add, \w, \w, \w, 0, add_op
    sc_op lean_uint\w\()_sub, \w, \w, \w, 0, sub_op
    sc_op lean_uint\w\()_mul, \w, \w, \w, 0, mul_op
    sc_op lean_uint\w\()_div, \w, \w, \w, 0, div_op
    sc_op lean_uint\w\()_mod, \w, \w, \w, 0, mod_op
    sc_op lean_uint\w\()_land, \w, \w, \w, 0, bit_and_op
    sc_op lean_uint\w\()_lor, \w, \w, \w, 0, bit_or_op
    sc_op lean_uint\w\()_xor, \w, \w, \w, 0, bit_xor_op
    sc_op lean_uint\w\()_neg, \w, 0, \w, 0, neg_op
    sc_op lean_uint\w\()_complement, \w, 0, \w, 0, complement_op
    sc_op lean_uint\w\()_shift_left, \w, \w, \w, 6, shl_op
    sc_op lean_uint\w\()_shift_right, \w, \w, \w, 6, shr_op
.if \w != 8
    sc_op lean_uint\w\()_to_uint8, \w, 0, 8, 4
.endif
.if \w != 16
    sc_op lean_uint\w\()_to_uint16, \w, 0, 16, 4
.endif
.if \w != 32
    sc_op lean_uint\w\()_to_uint32, \w, 0, 32, 4
.endif
.if \w != 64
    sc_op lean_uint\w\()_to_uint64, \w, 0, 64, 4
    sc_op lean_uint\w\()_to_nat, \w, 0, SC_NAT, 4
.endif
.endm
.macro sc_all
    sc_family 8
    sc_family 16
    sc_family 32
    sc_family 64
    sc_op lean_box, 0, 0, SC_BOX, 4
    sc_op lean_obj_tag_nat, SC_BOX, 0, SC_NAT, 4
    sc_op lean_unsigned_to_nat, 0, 0, SC_NAT, 5
    sc_op lean_nat_dec_eq, SC_NAT, SC_NAT, 8, 1
    sc_op lean_nat_dec_lt, SC_NAT, SC_NAT, 8, 2
    sc_op lean_nat_dec_le, SC_NAT, SC_NAT, 8, 3
.endm
.set SC_STRINGS, 1
    sc_all
.balign 4
.Lsc_ops:
.set SC_STRINGS, 0
    sc_all
    .long 0, 0, 0
.text

# Install the slot only after a complete, well-typed RHS and semicolon.
.Lsc_value:
    cmp al, 48
    jb .Lsc_primitive
    cmp al, 57
    ja .Lsc_primitive
    mov edi, [r15+24]
    cmp edi, 64
    ja fail_syntax
    call .Lsc_decimal
    call .Lsc_constant
    jmp .Lcu_token

.Lsc_primitive:
    push rbx
    lea rbx, [rip+.Lsc_ops]
1:  movsxd rsi, dword ptr [rbx]
    test rsi, rsi
    jz .Lsc_external
    lea rax, [rip+.Lsc_ops]
    add rsi, rax
    call .Lcu_equal
    je 2f
    add rbx, 12
    jmp 1b
.Lsc_external:
    pop rbx
    jmp .Lsc_call
2:  call .Lcu_token
    cu_char 40
    cmp byte ptr [rbx+7], 5
    je .Lsc_small_nat
    movzx edi, byte ptr [rbx+4]
    call .Lsc_ref
    cmp byte ptr [rbx+5], 0
    je 3f
    cu_char 44
    movzx edi, byte ptr [rbx+5]
    call .Lsc_ref
3:  cmp al, 41
    jne fail_syntax
    movzx edx, byte ptr [rbx+7]
    test edx, edx
    jz .Lsc_native
    cmp edx, 4
    je .Lsc_width
    cmp edx, 6
    je .Lsc_shift
    cmp edx, 1
    jne 4f
    xor edx, edx
4:  call .Lsc_decide
    jmp .Lsc_op_done
.Lsc_small_nat:
    mov edi, SC_NAT
    call .Lsc_decimal
    call .Lsc_constant
    call .Lcu_token
    cmp al, 41
    jne fail_syntax
    jmp .Lsc_op_done
.Lsc_shift:
    movzx edx, byte ptr [rbx+4]
    dec edx
    call .Lsc_constant
    lea rsi, [rip+bit_and_op]
    call emit_text
.Lsc_native:
    movsxd rsi, dword ptr [rbx+8]
    lea rax, [rip+.Lsc_ops]
    add rsi, rax
    call emit_text
.Lsc_width:
    movzx eax, byte ptr [rbx+6]
    call .Lsc_truncate
.Lsc_op_done:
    movzx edx, byte ptr [rbx+6]
    pop rbx
.Lsc_after_value:
    cmp edx, SC_NAT
    jne 5f
    cmp dword ptr [r15+24], SC_BOX
    jne fail_syntax
    mov [r15+24], edx
5:  cmp edx, [r15+24]
    jne fail_syntax
    jmp .Lcu_token

# Each block introduces local slots, ends with one value, and restores
# the parent's bindings and use-after-drop flags at each return. Only
# immediate tags and small natural numbers are carried in object slots.
.Lsc_block:
    guard
.ifdef C_FLOW
    inc dword ptr [rip+.Lfl_depth]
.endif
    push rbx
    push r15
    push qword ptr [rip+.Lsc_floor]
    push qword ptr [rip+.Lsc_ndrop]
    mov rbx, [rip+.Lcu_declared]
    mov [rip+.Lsc_floor], rbx
    cu_char 123
.Lsc_declare:
    call .Lsc_type
    test eax, eax
    jz .Lsc_statement
    push rax
    call .Lcu_token
    cmp dword ptr [rsp], SC_BOX
    jne 1f
    cu_char 42
1:  call .Lcu_declare
    pop rdx
    mov [rax+24], edx
.ifdef C_FLOW
    call .Lfl_declaration
.endif
    call .Lcu_token
    cu_char 59
    jmp .Lsc_declare
.Lsc_statement:
.ifdef C_FLOW
    cmp dword ptr [rip+.Lfl_nlabels], 0
    je 2f
    cmp qword ptr [rip+.Lfl_root], 0
    jne 1f
    mov rdx, [rip+.Lcu_declared]
    shl rdx, 5
    lea rdi, [rip+.Lcu_names]
    add rdx, rdi
    mov [rip+.Lfl_root], rdx
1:  lea rsi, [rip+.Lfl_goto]
    call .Lcu_equal
    je .Lfl_transfer
    call .Lfl_var
    test rax, rax
    jnz .Lfl_transfer
2:
.endif
    lea rsi, [rip+.Lcu_ret]
    call .Lcu_equal
    je .Lsc_return
    lea rsi, [rip+.Lsc_if]
    call .Lcu_equal
    je .Lsc_condition
    lea rsi, [rip+.Lsc_switch]
    call .Lcu_equal
    je .Lsc_dispatch
    lea rsi, [rip+.Lsc_drop]
    call .Lcu_equal
    je .Lsc_drop_local
    call .Lcu_find
    test rax, rax
    jz fail_syntax
    cmp qword ptr [rax+16], 0
    jne fail_syntax
    mov r15, rax
    call .Lcu_token
    cu_char 61
    call .Lsc_value
    cmp al, 59
    jne fail_syntax
    mov rdx, [rip+.Lcu_bound]
    inc rdx
    mov [rip+.Lcu_bound], rdx
    mov [r15+16], rdx
    call .Lcu_token
    jmp .Lsc_statement
.Lsc_drop_local:
    call .Lcu_token
    cu_char 40
    call .Lsc_bound_name
    cmp dword ptr [rax+24], SC_BOX
    jb fail_syntax
    mov rcx, [rip+.Lsc_ndrop]
    cmp rcx, CU_NAMES
    jae fail_limit
    lea rdx, [rip+.Lsc_drops]
    mov [rdx+rcx*8], rax
    inc qword ptr [rip+.Lsc_ndrop]
    mov dword ptr [rax+28], 1
    call .Lcu_token
    cu_char 41
    cu_char 59
    jmp .Lsc_statement
.Lsc_return:
    call .Lcu_token
    mov edi, [r14+40]
    call .Lsc_ref
    cu_char 59
    jmp .Lsc_close
.Lsc_ready:
    mov rcx, [rip+.Lcu_declared]
    cmp rcx, [rip+.Lcu_bound]
    jne fail_syntax
    ret
.Lsc_condition:
    call .Lsc_ready
    call .Lcu_token
    cu_char 40
    call .Lsc_bound_name
    call .Lsc_load
    cmp eax, 32
    ja fail_syntax
    push rax
    call .Lcu_token
    cmp byte ptr [r12], 61            # == must be adjacent
    jne fail_syntax
    cu_char 61
    cu_char 61
    pop rdi
    call .Lsc_decimal
    call .Lsc_constant
    xor edx, edx
    call .Lsc_begin
    call .Lcu_token
    cu_char 41
    call .Lsc_block
    lea rsi, [rip+.Lsc_else]
    call .Lcu_equal
    jne fail_syntax
    call .Lsc_else_branch
    call .Lcu_token
    call .Lsc_block
    call .Lsc_end
    jmp .Lsc_close
.Lsc_dispatch:
    call .Lsc_ready
    call .Lcu_token
    cu_char 40
    call .Lsc_bound_name
    cmp dword ptr [rax+24], 32
    ja fail_syntax
    mov r15, rax
    call .Lcu_token
    cu_char 41
    cu_char 123
    lea rsi, [rip+.Lsc_case]
    call .Lcu_equal
    jne fail_syntax
    mov edx, [rip+.Lsc_ncase]
    call .Lsc_choices
    cmp al, 125
    jne fail_syntax
    call .Lcu_token
.Lsc_close:
    call .Lsc_ready
.ifdef C_FLOW
    call .Lfl_close
.endif
    mov rax, [rip+token_start]
    cmp byte ptr [rax], 125
    jne fail_syntax
    mov rbx, [rip+.Lcu_bound]
    mov rax, [rip+.Lsc_floor]
    mov [rip+.Lcu_bound], rax
    mov [rip+.Lcu_declared], rax
    sub rbx, rax
    jz 2f
1:  lea rsi, [rip+close_let]
    call emit_text
    dec ebx
    jnz 1b
2:  pop r8
    mov rcx, [rip+.Lsc_ndrop]
    lea rdx, [rip+.Lsc_drops]
3:  cmp rcx, r8
    je 4f
    dec rcx
    mov rax, [rdx+rcx*8]
    mov dword ptr [rax+28], 0
    jmp 3b
4:  mov [rip+.Lsc_ndrop], r8
    pop qword ptr [rip+.Lsc_floor]
    pop r15
    pop rbx
    jmp .Lcu_token

# A switch with unique numeric labels in any order and a final default
# is lowered to nested equalities. No fallthrough or partial returns.
.Lsc_choices:
    guard
    push rbx
    push rdx
    lea rsi, [rip+.Lsc_default]
    call .Lcu_equal
    je .Lsc_fallback
    lea rsi, [rip+.Lsc_case]
    call .Lcu_equal
    jne fail_syntax
    call .Lcu_token
    mov edi, [r15+24]
    call .Lsc_decimal
    mov ecx, [rip+.Lsc_ncase]
    cmp ecx, 512
    jae fail_limit
    mov r8, [rsp]
    lea r9, [rip+.Lsc_cases]
2:  cmp r8d, ecx
    je 3f
    cmp [r9+r8*4], edx
    je fail_duplicate
    inc r8d
    jmp 2b
3:  mov [r9+rcx*4], edx
    inc dword ptr [rip+.Lsc_ncase]
    push rdx
    mov rax, r15
    call .Lsc_load
    pop rdx
    call .Lsc_constant
    xor edx, edx
    call .Lsc_begin
    call .Lcu_token
    cu_char 58
    call .Lsc_block
    call .Lsc_else_branch
    mov rdx, [rsp]
    call .Lsc_choices
    dec dword ptr [rip+.Lsc_ncase]
    call .Lsc_end
    mov rax, [rip+token_start]
    mov al, [rax]
    jmp 1f
.Lsc_fallback:
    call .Lcu_token
    cu_char 58
    call .Lsc_block
1:  add rsp, 8
    pop rbx
    ret

.ifdef C_FLOW
.include "c-flow.inc"
.endif

.ifdef C_CTZ
.include "c-ctz.inc"
.endif

.ifdef C_CHARS
.include "c-chars.inc"
.endif

.ifdef C_CLOSED
.include "c-closed.inc"
.endif
