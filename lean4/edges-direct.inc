# SPDX-License-Identifier: Apache-2.0
# One temporary ID per reversible Lean Name. An expression may mention a
# declaration before its defining record. Keep the public numbering in
# first declaration order and resolve temporary IDs after reading all files.
.equ V5_DIRECT_REFS, 1
.include "v5_expr.inc"
.equ VK_NAME, 0
.equ VK_ID, 4
.equ VK_EPOCH, 8
.equ VK_OWNER, 12
.equ VK_SIZE, 16
.equ VR_FIRST, 0
.equ VR_END, 4
.equ VR_TEXT, 8
.equ VR_KIND, 12
.equ VR_SIZE, 16
.bss
.balign 16
.Lvd_slots:   .skip KEY_LIMIT*2*4
.Lvd_keys:    .skip KEY_LIMIT*VK_SIZE
.Lvd_records: .skip ROW_LIMIT*VR_SIZE
.Lvd_names:   .skip A_BYTES
.Lvd_edges:   .skip A_BYTES
.Lvd_extra:   .skip A_BYTES
.Lvd_refs:    .skip A_BYTES
.Lvd_labels:  .skip A_BYTES
.Lvd_keynum:  .long 0
.Lvd_modno:   .long 0
.Lvd_source:  .long 0
.Lvd_start:   .long 0
.Lvd_mid:     .long 0
.Lvd_end:     .long 0
.Lvd_nax:     .long 0
.balign 8
.Lvd_header:  .skip 8
.Lvd_n:       .long 0
.Lvd_nt:      .long 0
.Lvd_m:       .long 0
.Lvd_bytes:   .long 0
.section .rodata
.Lvd_tags: .ascii "adtoqicr"
.Lvd_title:.asciz "kind\tdeclaration\n"
.Lvd_typ:  .asciz "type\t"
.Lvd_val:  .asciz "value\t"
.Lvd_ctor: .asciz "constructor\t"
.text
.Lvp_newline:
    lea rsi, [rip+.Lvp_stop]
    jmp .Lvp_text

# Use the full spelling for equality, including percent escapes and numeric
# Name components. The 32-bit hash only chooses an initial probe position.
.Lvd_key:
    mov r10, [rip+.Lvp_name_size]
    cmp r10, 4095
    ja .Lvd_nospace
    lea rsi, [rip+.Lvp_name]
    mov eax, 2166136261
    mov rcx, r10
    test ecx, ecx
    jz .Lvp_bad
1:  movzx edx, byte ptr [rsi]
    xor eax, edx
    imul eax, eax, 16777619
    inc rsi
    dec ecx
    jnz 1b
    mov r11d, eax
    lea r8, [rip+.Lvd_slots]
    lea r9, [rip+.Lvd_keys]
.Lvd_probe_key:
    and r11d, 2*KEY_LIMIT-1
    mov eax, [r8+r11*4]
    test eax, eax
    jz .Lvd_new_key
    dec eax
    mov edx, eax
    shl edx, 4
    mov edi, [r9+rdx+VK_NAME]
    add rdi, [rip+.Lvd_names+A_DATA]
    lea rsi, [rip+.Lvp_name]
    lea ecx, [r10+1]
    repe cmpsb
    je .Lvd_found
    inc r11d
    jmp .Lvd_probe_key
.Lvd_new_key:
    mov eax, [rip+.Lvd_keynum]
    cmp eax, KEY_LIMIT
    jae .Lvd_nospace
    lea ecx, [rax+1]
    mov [rip+.Lvd_keynum], ecx
    mov [r8+r11*4], ecx
    mov edx, eax
    shl edx, 4
    mov rdi, [rip+.Lvd_names+A_USED]
    mov [r9+rdx+VK_NAME], edi
    lea rsi, [r10+1]
    add rdi, rsi
    cmp rdi, LABEL_LIMIT*2
    ja .Lvd_nospace
    push rax
    lea rdi, [rip+.Lvd_names]
    call catalog_extend
    test rax, rax
    jz .Lvd_nospace
    mov rdi, rax
    lea rsi, [rip+.Lvp_name]
    mov rcx, [rip+.Lvp_name_size]
    inc rcx
    rep movsb
    pop rax
.Lvd_found:
    lea rdx, [rip+.Lvd_keys]
    mov ecx, eax
    shl ecx, 4
    add rdx, rcx
    ret

# Invoked only for const and proj nodes on first visit within each Expr.
# Suppress duplicate names within a type or body, never across both roots.
.Lvd_capture:
    call .Lvp_render
    call .Lvd_key
    mov ecx, [rip+.Lve_epoch]
    cmp [rdx+VK_EPOCH], ecx
    je .Lvd_captured
    mov [rdx+VK_EPOCH], ecx
.Lvd_add_edge:
    cmp qword ptr [rip+.Lvd_edges+A_USED], EDGE_LIMIT*4
    jae .Lvd_nospace
    push rax
    lea rdi, [rip+.Lvd_edges]
    mov esi, 4
    call catalog_extend
    test rax, rax
    jz .Lvd_nospace
    pop rdx
    mov [rax], edx
.Lvd_captured:
    ret

# RBP = declaration ordinal. The record and its ConstantVal were validated
# by the common v5 reader. Extend validation to definition and opaque bodies.
.Lvd_expressions:
    mov eax, [rip+.Lvd_edges+A_USED]
    shr eax, 2
    mov [rip+.Lvd_start], eax
    mov [rip+.Lvd_mid], eax
    cmp qword ptr [rip+.Lvp_kind], 4
    je .Lvd_end_edges                  # quotient primitives have no edges
    mov rax, [rip+.Lvp_type]
    call .Lve_graph
    mov eax, [rip+.Lvd_edges+A_USED]
    shr eax, 2
    mov [rip+.Lvd_mid], eax
    mov edx, [rip+.Lvp_kind]
    cmp edx, 5
    je .Lvd_payload
    dec edx
    cmp edx, 2
    ja .Lvd_end_edges
.Lvd_payload:
    mov rax, [rip+.Lvp_constants]
    mov rax, [rax+rbp*8]
    mov r10d, 16
    call .Lvp_pointer
    mov rax, [rax+8]
    mov r10d, 24
    cmp qword ptr [rip+.Lvp_kind], 5
    je .Lvd_constructors
    call .Lvp_pointer
    mov rax, [rax+16]
    call .Lve_graph
    jmp .Lvd_end_edges
.Lvd_constructors:
    # InductiveVal.ctors is a list of names, including the nullary case.
    mov r10d, 48
    call .Lvp_pointer
    mov rax, [rax+40]
    inc dword ptr [rip+.Lve_epoch]
1:  cmp rax, 1
    je .Lvd_end_edges
    mov r10d, 24
    call .Lvp_pointer
    cmp dword ptr [rax+4], 0x01020018
    jne .Lvp_bad
    push qword ptr [rax+16]
    mov r8, [rax+8]
    call .Lvp_render
    call .Lvd_key
    mov ecx, [rip+.Lve_epoch]
    cmp [rdx+VK_EPOCH], ecx
    je .Lvp_bad                         # repeated constructor or a cyclic list
    mov [rdx+VK_EPOCH], ecx
    call .Lvd_add_edge
    pop rax
    jmp 1b
.Lvd_end_edges:
    mov eax, [rip+.Lvd_edges+A_USED]
    shr eax, 2
    mov [rip+.Lvd_end], eax
    ret

.include "lean4/edges-collect.inc"
.include "lean4/edges-write.inc"
