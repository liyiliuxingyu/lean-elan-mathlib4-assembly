# SPDX-License-Identifier: Apache-2.0
# Acyclic local joins in the Lean C backend. This file is enabled only
# in lean-c-flow. Lower a jump by emitting the target expression with
# the argument bindings of this edge. Every arm leaves one stack word.
# Compilation and generated code both have independent bounds.
.equ FL_LABELS, 32
.equ FL_VARS, 16
.equ FL_EDGES, 128
.section .bss
.balign 8
.Lfl_depth:     .long 0
.Lfl_nlabels:   .long 0
.Lfl_nvars:     .long 0
.Lfl_steps:     .long 0
.Lfl_root:      .quad 0
.Lfl_hide:      .quad 0
.Lfl_finish:    .quad 0
# Label records: token pointer and length, opening brace, token after
# the block, state (unseen / being expanded / checked).
.Lfl_labels:    .skip 64*FL_LABELS
# Alias records have the same first 32 bytes as .Lcu_names. They bind a
# stack slot, never a mutable C address. The last word tracks use.
.Lfl_vars:      .skip 64*FL_VARS
.section .rodata
.Lfl_goto:      .asciz "goto"
.Lfl_jp:        .ascii "v___jp_"
.Lfl_y:         .ascii "v___y_"
.text
.Lfl_reset:
    mov qword ptr [rip+.Lfl_depth], 0
    mov qword ptr [rip+.Lfl_nvars], 0
    mov qword ptr [rip+.Lfl_root], 0
    mov qword ptr [rip+.Lfl_hide], 0
    mov qword ptr [rip+.Lfl_finish], 0
    ret

# Accept an exact prefix followed by decimal digits and a final underscore.
# RSI prefix, ECX prefix length. Return EAX=1 for an exact match.
.Lfl_id:
    mov rdx, [rip+.Lcu_bytes]
    sub rdx, rcx
    jb 9f
    cmp rdx, 2
    jb 9f
    mov rdi, [rip+token_start]
    repe cmpsb
    jne 9f
    cmp byte ptr [rdi+rdx-1], 95
    jne 9f
    dec rdx
    cmp rdx, 1
    je 1f
    cmp byte ptr [rdi], 48
    je 9f
1:  movzx eax, byte ptr [rdi]
    sub eax, 48
    cmp eax, 9
    ja 9f
    inc rdi
    dec rdx
    jnz 1b
    mov eax, 1
    ret
9:  xor eax, eax
    ret

# The two tables use the same name lookup. Only earlier definitions
# participate while the label or variable table is being constructed.
.Lfl_var:
    lea rax, [rip+.Lfl_vars]
    mov r8d, [rip+.Lfl_nvars]
    jmp .Lfl_lookup
.Lfl_label:
    lea rax, [rip+.Lfl_labels]
    mov r8d, [rip+.Lfl_nlabels]
.Lfl_lookup:
    mov rdx, [rip+.Lcu_bytes]
1:  test r8d, r8d
    jz 3f
    cmp [rax+8], rdx
    jne 2f
    mov rsi, [rax]
    mov rdi, [rip+token_start]
    mov rcx, rdx
    repe cmpsb
    je 4f
2:  add rax, 64
    dec r8d
    jmp 1b
3:  xor eax, eax
4:  ret

# Index a contiguous suffix of labels at function-block depth one.
# This is a lexical pass. Real parsing still runs for each reachable arm.
# On entry and return, the current token is the opening brace.
.Lfl_index:
    push rbx
    push r15
    push qword ptr [rip+token_start]
    cmp al, 123
    jne fail_syntax
    mov ebx, 1
.Lfl_top:
    call .Lcu_token
    cmp al, 123
    jne 1f
    inc ebx
    jmp .Lfl_top
1:  cmp al, 125
    jne 2f
    dec ebx
    jnz .Lfl_top
    jmp .Lfl_indexed
2:  cmp ebx, 1
    jne .Lfl_top
    cmp r12, r13
    jae fail_syntax
    cmp byte ptr [r12], 58
    jne .Lfl_top
.Lfl_definition:
    lea rsi, [rip+.Lfl_jp]
    mov ecx, 7
    call .Lfl_id
    test eax, eax
    jz fail_syntax
    call .Lfl_label
    test rax, rax
    jnz fail_duplicate
    mov eax, [rip+.Lfl_nlabels]
    cmp eax, FL_LABELS
    jae fail_limit
    inc dword ptr [rip+.Lfl_nlabels]
    shl eax, 6
    lea r15, [rip+.Lfl_labels]
    add r15, rax
    mov rax, [rip+token_start]
    mov [r15], rax
    mov [r15+8], rdx
    mov dword ptr [r15+32], 0
    call .Lcu_token
    cu_char 58
    cmp al, 123
    jne fail_syntax
    mov rax, [rip+token_start]
    mov [r15+16], rax
    mov ebx, 1
1:  call .Lcu_token
    cmp al, 123
    jne 2f
    inc ebx
    jmp 1b
2:  cmp al, 125
    jne 1b
    dec ebx
    jnz 1b
    call .Lcu_token
    mov rdx, [rip+token_start]
    mov [r15+24], rdx
    cmp al, 125
    jne .Lfl_definition
    mov [rip+.Lfl_finish], rdx
.Lfl_indexed:
    pop r12
    pop r15
    pop rbx
    jmp .Lcu_token

# Move only top-level scalar join parameters out of the ordinary local
# table. Parameters of the enclosing function retain their original ABI.
.Lfl_declaration:
    cmp dword ptr [rip+.Lfl_nlabels], 0
    je 1f
    cmp dword ptr [rip+.Lfl_depth], 1
    jne 1f
    push rax
    lea rsi, [rip+.Lfl_y]
    mov ecx, 6
    call .Lfl_id
    test eax, eax
    pop rsi
    jz 1f
    cmp dword ptr [rsi+24], 64
    ja fail_syntax
    mov eax, [rip+.Lfl_nvars]
    cmp eax, FL_VARS
    jae fail_limit
    inc dword ptr [rip+.Lfl_nvars]
    shl eax, 6
    lea rdi, [rip+.Lfl_vars]
    add rdi, rax
    mov ecx, 4
    rep movsq
    mov dword ptr [rdi], 0
    dec qword ptr [rip+.Lcu_declared]
1:  ret

.Lfl_scope:
    # Jumping to a label exits the scope of branch-local variables.
    # The source stack word lives long enough to pass its value by alias.
    cmp rax, [rip+.Lfl_root]
    jb 1f
    cmp rax, [rip+.Lfl_hide]
    jb fail_syntax
1:  lea rdx, [rip+.Lfl_vars]
    cmp rax, rdx
    jb 2f
    add rdx, 64*FL_VARS
    cmp rax, rdx
    jae 2f
    mov dword ptr [rax+32], 1
2:  ret

# A join assignment sequence must end immediately in a jump. Every
# binding is scoped to this edge and restored before compiling a sibling.
.Lfl_transfer:
    call .Lfl_edge
    jmp .Lsc_close
.Lfl_edge:
    guard
    lea rsi, [rip+.Lfl_goto]
    call .Lcu_equal
    je .Lfl_jump
    call .Lfl_var
    test rax, rax
    jz fail_syntax
    cmp qword ptr [rax+16], 0
    jne fail_syntax
    push rax
    call .Lcu_token
    cu_char 61
    call .Lsc_bound_name
    mov rdx, [rsp]
    mov ecx, [rax+24]
    cmp [rdx+24], ecx
    jne fail_syntax
    mov rax, [rax+16]
    mov [rdx+16], rax
    call .Lcu_token
    cu_char 59
    call .Lfl_edge
    pop rdx
    mov qword ptr [rdx+16], 0
    ret

.Lfl_jump:
    call .Lsc_ready
    call .Lcu_token
    call .Lfl_label
    test rax, rax
    jz fail_syntax
    cmp dword ptr [rax+32], 1
    je fail_syntax
    mov dword ptr [rax+32], 1
    inc dword ptr [rip+.Lfl_steps]
    cmp dword ptr [rip+.Lfl_steps], FL_EDGES
    ja fail_limit
    push r15
    mov r15, rax
    call .Lcu_token
    cmp al, 59
    jne fail_syntax
    push r12
    push qword ptr [rip+.Lfl_hide]
    mov rax, [rip+.Lcu_declared]
    shl rax, 5
    lea rdi, [rip+.Lcu_names]
    add rax, rdi
    mov [rip+.Lfl_hide], rax
    mov r12, [r15+16]
    call .Lcu_token
    call .Lsc_block
    mov rax, [rip+token_start]
    cmp rax, [r15+24]
    jne fail_syntax
    mov dword ptr [r15+32], 2
    pop qword ptr [rip+.Lfl_hide]
    pop r12
    pop r15
    jmp .Lcu_token

.Lfl_close:
    dec dword ptr [rip+.Lfl_depth]
    jnz 3f
    mov ecx, [rip+.Lfl_nlabels]
    test ecx, ecx
    jz 3f
    lea rsi, [rip+.Lfl_labels]
    mov rdx, [rip+token_start]
    cmp [rsi], rdx
    jne fail_syntax
1:  cmp dword ptr [rsi+32], 2
    jne fail_syntax
    add rsi, 64
    dec ecx
    jnz 1b
    mov ecx, [rip+.Lfl_nvars]
    lea rsi, [rip+.Lfl_vars]
    test ecx, ecx
    jz 4f
2:  cmp qword ptr [rsi+16], 0
    jne fail_syntax
    cmp dword ptr [rsi+32], 1
    jne fail_syntax
    add rsi, 64
    dec ecx
    jnz 2b
4:  mov r12, [rip+.Lfl_finish]
    jmp .Lcu_token
3:  ret
