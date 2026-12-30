# SPDX-License-Identifier: Apache-2.0
# Postorder of direct imports, preserving the order of each import array.
# Each frame is a module index. The cursor is in the module itself.
.equ EM_STATE, 0
.equ EM_FIRST, 4
.equ EM_COUNT, 8
.equ EM_NEXT, 12
.equ EM_TEXT, 16
.equ EM_SIZE, 256
.bss
.balign 16
.Lvd_modules: .skip MOD_LIMIT*EM_SIZE
.Lvd_table:   .skip MOD_LIMIT*2*4
.Lvd_stack:   .skip MOD_LIMIT*4
.Lvd_order:   .skip MOD_LIMIT*4
.Lvd_arcs:    .skip ARC_LIMIT*4
.Lvd_nmods:   .long 0
.Lvd_norder:  .long 0
.Lvd_narcs:   .long 0
.Lvd_depth:   .long 0
.Lvd_file:    .skip VP_PATH_MAX
.section .rodata
.Lvd_ext: .asciz ".olean"
.text

# EAX = slot number -> RDI = module
.Lvd_module:
    mov edi, eax
    shl edi, 8
    lea rax, [rip+.Lvd_modules]
    add rdi, rax
    ret

# RSI = module identifier -> EAX = slot number. Accept only the ASCII
# identifier components of this snapshot. No empty segments or separators.
.Lvd_intern_module:
    mov r8, rsi
    xor edx, edx
    mov eax, 2166136261
    xor r10d, r10d
.Lvd_letter:
    movzx ecx, byte ptr [rsi+rdx]
    test cl, cl
    jz .Lvd_end_module
    cmp edx, EM_SIZE-EM_TEXT-1
    jae .Lvd_bad_path
    cmp cl, '_'
    je .Lvd_good
    mov edi, ecx
    or dil, 32
    sub dil, 'a'
    cmp dil, 25
    jbe .Lvd_good
    test r10d, r10d
    jz .Lvd_bad_path
    cmp cl, '.'
    je .Lvd_dot
    cmp cl, '0'
    jb .Lvd_bad_path
    cmp cl, '9'
    ja .Lvd_bad_path
.Lvd_good:
    mov r10d, 1
    jmp .Lvd_hash_mod
.Lvd_dot:
    xor r10d, r10d
.Lvd_hash_mod:
    xor eax, ecx
    imul eax, eax, 16777619
    inc edx
    jmp .Lvd_letter
.Lvd_end_module:
    test r10d, r10d
    jz .Lvd_bad_path
    inc edx
    lea r9, [rip+.Lvd_table]
    mov r10d, eax
.Lvd_probe:
    and r10d, 2*MOD_LIMIT-1
    mov eax, [r9+r10*4]
    test eax, eax
    jz .Lvd_register
    dec eax
    mov edi, eax
    shl edi, 8
    lea rsi, [rip+.Lvd_modules+EM_TEXT]
    add rdi, rsi
    mov rsi, r8
    mov ecx, edx
    repe cmpsb
    je .Lvd_return
    inc r10d
    jmp .Lvd_probe
.Lvd_register:
    mov eax, [rip+.Lvd_nmods]
    cmp eax, MOD_LIMIT
    jae .Lvd_nospace
    lea ecx, [rax+1]
    mov [r9+r10*4], ecx
    mov [rip+.Lvd_nmods], ecx
    mov edi, eax
    shl edi, 8
    lea rsi, [rip+.Lvd_modules+EM_TEXT]
    add rdi, rsi
    mov rsi, r8
    mov ecx, edx
    rep movsb
.Lvd_return:
    ret

# EAX = slot number. Leave only the current module mapped.
.Lvd_open:
    call .Lvd_module
    lea r8, [rdi+EM_TEXT]
    mov rsi, [rip+.Lvd_root]
    lea rdi, [rip+.Lvd_file]
    mov ecx, VP_PATH_MAX-EM_SIZE-16
1:  lodsb
    test al, al
    jz 2f
    stosb
    dec ecx
    jnz 1b
    jmp .Lvd_bad_path
2:  cmp byte ptr [rdi-1], '/'
    je 3f
.ifdef WIN64
    cmp byte ptr [rdi-1], 92
    je 3f
.endif
    mov al, '/'
    stosb
3:  mov rsi, r8
4:  lodsb
    test al, al
    jz 6f
    cmp al, '.'
    jne 5f
    mov al, '/'
5:  stosb
    jmp 4b
6:  lea rsi, [rip+.Lvd_ext]
    mov ecx, 7
    rep movsb
    lea rdi, [rip+.Lvd_file]
    push rbp
    push r12
    push r13
    push r14
    push r15
    call .Lvp_load
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    ret

# EAX = candidate module. Check for a live ancestor before descending.
.Lvd_discover:
    mov r12d, eax
    call .Lvd_module
    cmp dword ptr [rdi+EM_STATE], 2
    je .Lvd_resume
    cmp dword ptr [rdi+EM_STATE], 0
    jne .Lvd_loop
    mov dword ptr [rdi+EM_STATE], 1
    mov r13, rdi
    mov eax, [rip+.Lvd_depth]
    cmp eax, MOD_LIMIT
    jae .Lvd_nospace
    lea rdi, [rip+.Lvd_stack]
    mov [rdi+rax*4], r12d
    inc dword ptr [rip+.Lvd_depth]
    mov eax, r12d
    call .Lvd_open
    mov r14, [rip+.Lvp_imports]
    cmp r14, ARC_LIMIT
    ja .Lvd_nospace
    mov [r13+EM_COUNT], r14d
    mov r15d, [rip+.Lvd_narcs]
    mov [r13+EM_FIRST], r15d
    add r14d, r15d
    cmp r14d, ARC_LIMIT
    ja .Lvd_nospace
    mov [rip+.Lvd_narcs], r14d
    mov r12, [rip+.Lvp_import_data]
.Lvd_import:
    cmp r15d, r14d
    jae .Lvd_parsed
    mov rax, [r12]
    mov r10d, 19
    call .Lvp_pointer
    cmp dword ptr [rax+4], 0x010013
    jne .Lvp_bad
    test word ptr [rax+16], 0xfefe
    jnz .Lvp_bad
    cmp byte ptr [rax+18], 1
    ja .Lvp_bad
    mov r8, [rax+8]
    call .Lvp_render
    lea rsi, [rip+.Lvp_name]
    call .Lvd_intern_module
    lea rdi, [rip+.Lvd_arcs]
    mov [rdi+r15*4], eax
    inc r15d
    add r12, 8
    jmp .Lvd_import
.Lvd_parsed:
    call .Lvp_unmap
.Lvd_resume:
    mov eax, [rip+.Lvd_depth]
    test eax, eax
    jz .Lvd_return
    lea rdi, [rip+.Lvd_stack]
    mov r12d, [rdi+rax*4-4]
    mov eax, r12d
    call .Lvd_module
    mov edx, [rdi+EM_NEXT]
    cmp edx, [rdi+EM_COUNT]
    jae .Lvd_post
    inc dword ptr [rdi+EM_NEXT]
    add edx, [rdi+EM_FIRST]
    lea rsi, [rip+.Lvd_arcs]
    mov eax, [rsi+rdx*4]
    jmp .Lvd_discover
.Lvd_post:
    mov dword ptr [rdi+EM_STATE], 2
    mov eax, [rip+.Lvd_norder]
    lea rsi, [rip+.Lvd_order]
    mov [rsi+rax*4], r12d
    inc dword ptr [rip+.Lvd_norder]
    dec dword ptr [rip+.Lvd_depth]
    jmp .Lvd_resume

.Lvd_order_report:
    xor ebp, ebp
1:  cmp ebp, [rip+.Lvd_norder]
    jae .Lvd_complete
    lea rsi, [rip+.Lvd_order]
    mov eax, [rsi+rbp*4]
    call .Lvd_module
    lea rsi, [rdi+EM_TEXT]
    call .Lvp_text
    vp_emit .Lvp_stop
    inc ebp
    jmp 1b
