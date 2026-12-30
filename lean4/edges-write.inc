# SPDX-License-Identifier: Apache-2.0
# Emit L4AX01 as consumed by lean-axioms. The graph carries direct edges
# only. No reference graphs, transitive closures or axiom sets are read.
.text
.Lvd_pack:
    xor ebp, ebp
    mov r14d, [rip+.Lvd_n]
    mov r15d, r14d
    add r15d, [rip+.Lvd_nt]
    lea r13, [rip+.Lvd_records]
.Lvd_row:
    mov edx, [r13+VR_FIRST]
    mov r12d, [r13+VR_END]
    sub r12d, edx
    mov rsi, [rip+.Lvd_edges+A_DATA]
    lea rsi, [rsi+rdx*4]
    cmp ebp, r14d
    jb .Lvd_append
    # Compare to the canonical vertex. Reuse that range if *every* ID
    # agrees in order. A different proof may still have equal axiom sets.
    mov eax, [r13+VR_KIND]
    shl eax, 4
    lea r8, [rip+.Lvd_records]
    add r8, rax
    mov edx, [r8+VR_FIRST]
    mov ecx, [r8+VR_END]
    sub ecx, edx
    cmp ecx, r12d
    jne .Lvd_append
    mov rdi, [rip+.Lvd_refs+A_DATA]
    lea rdi, [rdi+rdx*4]
    push rsi
    repe cmpsd
    pop rsi
    jne .Lvd_append
    mov rax, [r8+VR_FIRST]
    mov [r13+VR_FIRST], rax
    jmp .Lvd_label
.Lvd_append:
    mov eax, [rip+.Lvd_m]
    mov [r13+VR_FIRST], eax
    add eax, r12d
    cmp eax, EDGE_LIMIT
    ja .Lvd_nospace
    mov [rip+.Lvd_m], eax
    mov [r13+VR_END], eax
    test r12d, r12d
    jz .Lvd_label
    push rsi
    lea rdi, [rip+.Lvd_refs]
    lea esi, [r12*4]
    call catalog_extend
    test rax, rax
    jz .Lvd_nospace
    pop rsi
    mov rdi, rax
    mov ecx, r12d
    rep movsd
.Lvd_label:
    mov eax, [r13+VR_TEXT]
    cmp ebp, r14d
    jb .Lvd_symbol
    call .Lvd_module
    lea rsi, [rdi+EM_TEXT]
    jmp .Lvd_encode
.Lvd_symbol:
    mov rsi, [rip+.Lvd_names+A_DATA]
    add rsi, rax
.Lvd_encode:
    # Internal keys are reversible. The public graph uses the legacy
    # human-readable spelling. Decode only escapes we generated ourselves.
    lea rdi, [rip+.Lvp_name]
.Lvd_character:
    lodsb
    test al, al
    jz .Lvd_copy_label
    cmp al, '%'
    jne .Lvd_character_out
    lodsb
    cmp al, '_'
    je .Lvd_character
    call .Lvd_nibble
    shl al, 4
    mov dl, al
    lodsb
    call .Lvd_nibble
    or al, dl
    cmp al, 127
    je .Lvp_bad
    cmp al, 32
    jae .Lvd_character_out
    mov byte ptr [rdi], 92
    inc rdi
    cmp al, 9
    je .Lvd_tab
    cmp al, 10
    je .Lvd_lf
    cmp al, 13
    jne .Lvp_bad
    mov al, 'r'
    jmp .Lvd_character_out
.Lvd_tab:
    mov al, 't'
    jmp .Lvd_character_out
.Lvd_lf:
    mov al, 'n'
.Lvd_character_out:
    stosb
    jmp .Lvd_character
.Lvd_nibble:
    sub al, '0'
    cmp al, 9
    jbe 1f
    sub al, 7
1:  ret
.Lvd_copy_label:
    stosb
    lea rax, [rip+.Lvp_name]
    sub rdi, rax
    cmp edi, 2
    jb .Lvp_bad
    cmp edi, 4096
    ja .Lvd_nospace
    mov r12d, edi
    cmp ebp, r14d
    jae 1f
    cmp dword ptr [r13+VR_KIND], 'a'
    jne 1f
    lea rdi, [rip+.Lvp_name]
    mov ecx, r12d
    mov al, ','
    repne scasb
    je .Lvp_bad
1:  mov eax, [rip+.Lvd_bytes]
    mov [r13+VR_TEXT], eax
    add eax, r12d
    cmp eax, LABEL_LIMIT
    ja .Lvd_nospace
    mov [rip+.Lvd_bytes], eax
    lea rdi, [rip+.Lvd_labels]
    mov esi, r12d
    call catalog_extend
    test rax, rax
    jz .Lvd_nospace
    mov rdi, rax
    lea rsi, [rip+.Lvp_name]
    mov ecx, r12d
    rep movsb
    add r13, VR_SIZE
    inc ebp
    cmp ebp, r15d
    jb .Lvd_row
    # Defer all stdout until the full closure has been resolved.
    mov rax, 0x0a0d31305841344c
    lea rsi, [rip+.Lvd_header]
    mov [rsi], rax
    mov edx, 24
    call .Lvd_block
    lea rsi, [rip+.Lvd_records]
    mov edx, r15d
    shl edx, 4
    call .Lvd_block
    mov rsi, [rip+.Lvd_refs+A_DATA]
    mov rdx, [rip+.Lvd_refs+A_USED]
    call .Lvd_block
    mov rsi, [rip+.Lvd_labels+A_DATA]
    mov rdx, [rip+.Lvd_labels+A_USED]
    call .Lvd_block
    jmp .Lvd_complete
.Lvd_block:
    mov edi, 1
    call catalog_write
    test eax, eax
    jnz .Lvp_write_error
    ret
