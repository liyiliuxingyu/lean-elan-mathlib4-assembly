# SPDX-License-Identifier: Apache-2.0
# First declaration fixes the vertex index. A later copy of an imported
# theorem supplies the named vertex's edges. Each original proof gets its
# own row with its own edges, including any shadowed copies.
.text
.Lvd_graph:
    mov eax, [rip+.Lvd_modno]
    cmp eax, [rip+.Lvd_norder]
    jae .Lvd_resolve
    lea rdi, [rip+.Lvd_order]
    mov eax, [rdi+rax*4]
    mov [rip+.Lvd_source], eax
    call .Lvd_open
    call .Lve_prepare
    xor ebp, ebp
.Lvd_declaration:
    cmp rbp, [rip+.Lvp_total]
    jae .Lvd_mapped
    call .Lvp_record
    call .Lvd_key
    mov r12d, [rdx+VK_ID]
    mov ecx, [rip+.Lvd_source]
    inc ecx
    cmp [rdx+VK_OWNER], ecx
    je .Lvd_duplicate
    mov [rdx+VK_OWNER], ecx
    lea r13, [rip+.Lvd_records]
    test r12d, r12d
    jnz .Lvd_repeated
    mov r12d, [rip+.Lvd_n]
    lea eax, [r12+1]
    mov [rdx+VK_ID], eax
    mov [rip+.Lvd_n], eax
    mov eax, r12d
    shl eax, 4
    add r13, rax
    mov eax, [rdx+VK_NAME]
    mov [r13+VR_TEXT], eax
    mov ecx, [rip+.Lvp_kind]
    lea rax, [rip+.Lvd_tags]
    movzx eax, byte ptr [rax+rcx]
    mov [r13+VR_KIND], eax
    cmp al, 'a'
    jne .Lvd_have_vertex
    inc dword ptr [rip+.Lvd_nax]
    cmp dword ptr [rip+.Lvd_nax], 128
    ja .Lvd_nospace
    jmp .Lvd_have_vertex
.Lvd_repeated:
    dec r12d
    mov eax, r12d
    shl eax, 4
    add r13, rax
    cmp dword ptr [r13+VR_KIND], 't'
    jne .Lvd_duplicate
    cmp dword ptr [rip+.Lvp_kind], 2
    jne .Lvd_duplicate
.Lvd_have_vertex:
    mov eax, [rip+.Lvd_n]
    add eax, [rip+.Lvd_nt]
    cmp dword ptr [rip+.Lvp_kind], 2
    jne 1f
    inc eax
1:  cmp eax, ROW_LIMIT
    ja .Lvd_nospace
    call .Lvd_expressions
    mov eax, [rip+.Lvd_start]
    mov [r13+VR_FIRST], eax
    mov eax, [rip+.Lvd_end]
    mov [r13+VR_END], eax
    cmp dword ptr [rip+.Lvp_kind], 2
    jne .Lvd_next_record
    lea rdi, [rip+.Lvd_extra]
    mov esi, VR_SIZE
    call catalog_extend
    test rax, rax
    jz .Lvd_nospace
    mov rdx, [r13+VR_FIRST]
    mov [rax+VR_FIRST], rdx
    mov edx, [rip+.Lvd_source]
    mov [rax+VR_TEXT], edx
    mov [rax+VR_KIND], r12d
    inc dword ptr [rip+.Lvd_nt]
.Lvd_next_record:
    inc rbp
    jmp .Lvd_declaration
.Lvd_mapped:
    call .Lvp_unmap
    inc dword ptr [rip+.Lvd_modno]
    jmp .Lvd_graph
.Lvd_resolve:
    mov eax, [rip+.Lvd_n]
    test eax, eax
    jz .Lvp_bad
    cmp eax, [rip+.Lvd_keynum]
    jne .Lvd_unknown
    shl eax, 4
    lea rdi, [rip+.Lvd_records]
    add rdi, rax
    mov rsi, [rip+.Lvd_extra+A_DATA]
    mov rcx, [rip+.Lvd_extra+A_USED]
    shr rcx, 3
    rep movsq
    lea r8, [rip+.Lvd_keys]
    mov rdi, [rip+.Lvd_edges+A_DATA]
    mov rcx, [rip+.Lvd_edges+A_USED]
    shr rcx, 2
    jz .Lvd_pack
1:  mov eax, [rdi]
    shl eax, 4
    mov eax, [r8+rax+VK_ID]
    dec eax
    js .Lvd_unknown
    stosd
    dec ecx
    jnz 1b
    jmp .Lvd_pack

# Single declaration in one module. The CLI takes a reversible name as
# printed by mathlib-v5. Keep type and value separate in this text mode.
.Lvd_show:
    xor ebp, ebp
1:  cmp rbp, [rip+.Lvp_total]
    jae .Lvd_not_found
    call .Lvp_record
    lea rsi, [rip+.Lvp_name]
    mov rdi, [rip+.Lvd_arg]
    call .Lvd_equal
    je .Lvd_display
    inc rbp
    jmp 1b
.Lvd_not_found:
    lea rsi, [rip+.Lvd_absent]
    call .Lvd_stderr
    mov edi, 1
    jmp .Lvd_exit
.Lvd_display:
    call .Lve_prepare
    call .Lvd_expressions
    call .Lvp_unmap
    vp_emit .Lvd_title
    lea rsi, [rip+.Lvd_tags]
    add rsi, [rip+.Lvp_kind]
    mov edx, 1
    call .Lvp_append
    vp_emit .Lvp_field
    mov rsi, [rip+.Lvd_arg]
    call .Lvp_text
    vp_emit .Lvp_stop
    mov ebp, [rip+.Lvd_start]
.Lvd_display_edge:
    cmp ebp, [rip+.Lvd_end]
    jae .Lvd_complete
    lea rsi, [rip+.Lvd_typ]
    cmp ebp, [rip+.Lvd_mid]
    jb 1f
    lea rsi, [rip+.Lvd_val]
    cmp dword ptr [rip+.Lvp_kind], 5
    jne 1f
    lea rsi, [rip+.Lvd_ctor]
1:  call .Lvp_text
    mov rdi, [rip+.Lvd_edges+A_DATA]
    mov eax, [rdi+rbp*4]
    shl eax, 4
    lea rdi, [rip+.Lvd_keys]
    mov esi, [rdi+rax+VK_NAME]
    add rsi, [rip+.Lvd_names+A_DATA]
    call .Lvp_text
    vp_emit .Lvp_stop
    inc ebp
    jmp .Lvd_display_edge
