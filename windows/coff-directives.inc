# SPDX-License-Identifier: Apache-2.0
# Source order determines the symbol order and physical data offsets. The
# .Lsec labels give the independent COFF header order for associative COMDATs.
.Lca_new_section:
    mov eax,[rip+ca_sections]
    cmp eax,CA_MAX_SECTIONS
    jae .Lca_full
    shl eax,6
    lea r14,[rip+ca_sec]
    add r14,rax
    mov rdi,r14
    xor eax,eax
    mov ecx,8
    rep stosq
    mov eax,[rip+ca_raw_used]
    mov [r14+CS_RAW],eax
    mov eax,[rip+ca_nrel]
    mov [r14+CS_FIRST],eax
    mov eax,[rip+ca_symbols]
    mov [r14+CS_SYM],eax
    add dword ptr [rip+ca_symbols],2
    inc dword ptr [rip+ca_sections]
    mov byte ptr [r14+CS_STORAGE],3
    ret

.Lca_directive:
    cmp dword ptr [rip+ca_signature],0
    jne .Lca_sig_item
    cmp r13,r12
    jbe .Lca_bad
    ca_match ca_nops,1f
    sub r12,6
    jmp .Lca_instruction
1:  ca_match ca_def_s,2f
    cmp qword ptr [rip+ca_def],0
    jne .Lca_bad
    call .Lca_token
    mov [rip+ca_def],rax
    ca_need ca_class_s
    call .Lca_number
    cmp rax,2
    je 3f
    cmp rax,3
    jne .Lca_bad
3:  mov [rip+ca_def_class],eax
    ca_need ca_type_s
    ca_finished
    jmp .Lca_loop
2:  ca_match ca_sec_s,4f
    jmp .Lca_section
4:  ca_match ca_addrsig,5f
    ca_finished
    call .Lca_new_section
    lea rsi,[rip+ca_addr]
    mov edx,13
    call .Lca_intern
    mov [r14+CS_NAME],rax
    call .Lca_long_name
    mov dword ptr [r14+CS_FLAGS],0x100800
    mov eax,[rip+ca_next_id]
    call .Lca_section_id
    mov byte ptr [r14+CS_READY],2
    mov dword ptr [rip+ca_signature],1
    jmp .Lca_loop
5:  cmp dword ptr [rip+ca_sections],3
    jbe .Lca_bad
    ca_match ca_once,6f
    ca_finished
    cmp byte ptr [r14+CS_READY],0
    jne .Lca_bad
    cmp byte ptr [r14+CS_SELECT],0
    jne .Lca_bad
    mov byte ptr [r14+CS_SELECT],2
    or dword ptr [r14+CS_FLAGS],0x1000
    jmp .Lca_loop
6:  ca_match ca_glob,7f
    cmp byte ptr [r14+CS_READY],0
    jne .Lca_bad
    call .Lca_token
    ca_finished
    cmp rax,[r14+CS_KEY]
    jne .Lca_bad
    cmp byte ptr [r14+CS_GLOBAL],0
    jne .Lca_bad
    cmp word ptr [r14+CS_TYPE],32
    jne 1f
    cmp byte ptr [r14+CS_STORAGE],2
    jne .Lca_bad
1:  mov byte ptr [r14+CS_GLOBAL],1
    mov byte ptr [r14+CS_STORAGE],2
    jmp .Lca_loop
7:  ca_match ca_align,8f
    cmp byte ptr [r14+CS_READY],0
    jne .Lca_bad
    cmp byte ptr [r14+CS_STORAGE],2
    jne 1f
    cmp byte ptr [r14+CS_GLOBAL],1
    jne .Lca_bad
1:  call .Lca_number
    ca_finished
    cmp rax,4
    ja .Lca_bad
    inc eax
    shl eax,20
    or [r14+CS_FLAGS],eax
    mov byte ptr [r14+CS_READY],1
    jmp .Lca_loop
8:  cmp byte ptr [r14+CS_READY],2
    jne .Lca_bad
    test dword ptr [r14+CS_FLAGS],0x20
    jnz .Lca_bad
    test dword ptr [r14+CS_FLAGS],0x80
    jz .Lca_literal
    ca_need ca_zero
    cmp dword ptr [r14+CS_SIZE],0
    jne .Lca_bad
    call .Lca_number
    ca_finished
    cmp rax,CA_MAX_INPUT
    ja .Lca_full
    mov [r14+CS_SIZE],eax
    jmp .Lca_loop

.Lca_section:
    call .Lca_new_section
    call .Lca_token
    mov [r14+CS_NAME],rax
    call .Lca_long_name
    mov ebx,0x60000020
    ca_match ca_xr,1f
    jmp 4f
1:  mov ebx,0x40000040
    ca_match ca_dr,2f
    mov rax,[r14+CS_NAME]
    cmp dword ptr [rax+CN_LEN],8
    jne 4f
    mov rax,[rax+CN_PTR]
    movabs rdx,0x532467756265642e       # .debug$S
    cmp [rax],rdx
    jne 4f
    or ebx,0x02000000
    jmp 4f
2:  mov ebx,0xc0000040
    ca_match ca_dw,3f
    jmp 4f
3:  mov ebx,0xc0000080
    ca_need ca_bw
4:  mov [r14+CS_FLAGS],ebx
    cmp r12,r13
    je .Lca_definition
    or dword ptr [r14+CS_FLAGS],0x1000
    mov ebx,1
    ca_match ca_one,5f
    jmp 7f
5:  inc ebx
    ca_match ca_any,6f
    jmp 7f
6:  ca_need ca_assoc
    call .Lca_token
    mov [r14+CS_PARENT],rax
    mov byte ptr [r14+CS_SELECT],5
    jmp .Lca_definition
7:  call .Lca_token
    mov [r14+CS_KEY],rax
    mov [r14+CS_SELECT],bl
.Lca_definition:
    ca_finished
    mov rax,[rip+ca_def]
    test rax,rax
    jz .Lca_loop
    cmp [r14+CS_KEY],rax
    jne .Lca_bad
    test dword ptr [r14+CS_FLAGS],0x20
    jz .Lca_bad
    mov edx,[rip+ca_def_class]
    mov [r14+CS_STORAGE],dl
    mov word ptr [r14+CS_TYPE],32
    mov qword ptr [rip+ca_def],0
    jmp .Lca_loop

.Lca_section_id:
    cmp rax,4
    jb .Lca_bad
    cmp rax,CA_MAX_SECTIONS
    ja .Lca_bad
    lea rdx,[rip+ca_used]
    cmp byte ptr [rdx+rax],0
    jne .Lca_bad
    mov byte ptr [rdx+rax],1
    mov [r14+CS_ID],eax
    ret

.Lca_label:
    cmp dword ptr [rip+ca_signature],0
    jne .Lca_bad
    cmp dword ptr [rip+ca_sections],3
    jbe .Lca_bad
    dec r13
    cmp byte ptr [r13],58
    jne .Lca_bad
    mov r15,r12
    call .Lca_token
    ca_finished
    cmp dword ptr [rax+CN_ROLE],1
    ja .Lca_bad
    mov rbx,rax
    mov r12,r15
    ca_match ca_sec_alias,2f
    cmp byte ptr [r14+CS_READY],1
    jne .Lca_bad
    call .Lca_number
    ca_finished
    call .Lca_section_id
    mov [rbx+CN_SECTION],eax
    cmp byte ptr [r14+CS_SELECT],5
    je 1f
    cmp eax,[rip+ca_next_id]
    jne .Lca_bad
    inc dword ptr [rip+ca_next_id]
1:  mov eax,[r14+CS_SYM]
    inc eax
    mov [rbx+CN_SYM],eax
    mov dword ptr [rbx+CN_ROLE],4
    mov byte ptr [r14+CS_READY],2
    jmp .Lca_loop
2:  cmp byte ptr [r14+CS_READY],2
    jne .Lca_bad
    mov eax,[r14+CS_ID]
    mov [rbx+CN_SECTION],eax
    ca_match ca_local,3f
    test dword ptr [r14+CS_FLAGS],0x20
    jz .Lca_bad
    mov dword ptr [rbx+CN_ROLE],3
    mov eax,[r14+CS_SIZE]
    mov [rbx+CN_VALUE],eax
    jmp .Lca_loop
3:  cmp rbx,[r14+CS_KEY]
    jne .Lca_bad
    cmp dword ptr [r14+CS_SIZE],0
    jne .Lca_bad
    mov dword ptr [rbx+CN_ROLE],2
    mov rax,rbx
    call .Lca_long_name
    mov eax,[rip+ca_symbols]
    inc eax
    mov [rip+ca_symbols],eax
    mov [rbx+CN_SYM],eax
    jmp .Lca_loop

.Lca_literal:
    ca_match ca_byte,.Lca_expr
1:  ca_need ca_hex
    call .Lca_nibble
    shl eax,4
    mov ebx,eax
    call .Lca_nibble
    or eax,ebx
    mov ecx,[rip+ca_raw_used]
    cmp ecx,CA_MAX_RAW
    jae .Lca_full
    lea rdx,[rip+ca_raw]
    mov [rdx+rcx],al
    inc dword ptr [rip+ca_raw_used]
    inc dword ptr [r14+CS_SIZE]
    cmp r12,r13
    je .Lca_loop
    ca_need ca_comma
    jmp 1b
.Lca_nibble:
    cmp r12,r13
    jae .Lca_bad
    movzx eax,byte ptr [r12]
    inc r12
    sub eax,48
    cmp eax,9
    jbe .Lca_ret
    sub eax,49
    cmp eax,5
    ja .Lca_bad
    add eax,10
    ret

.Lca_expr:
    mov ebx,1
    ca_match ca_quad,1f
    jmp 3f
1:  mov ebx,3
    ca_match ca_rva,2f
    jmp 3f
2:  mov ebx,4
    ca_need ca_long_s
3:  call .Lca_token
    call .Lca_reference
    mov r15,rax
    call .Lca_delta
    mov rcx,rax
    cmp ebx,4
    jne 4f
    ca_need ca_minus
    add rcx,4
    jo .Lca_bad
4:  ca_finished
    mov esi,4
    cmp ebx,1
    jne 5f
    mov esi,8
5:  mov edx,[r14+CS_SIZE]
    add [r14+CS_SIZE],esi
    add [rip+ca_raw_used],esi
    cmp dword ptr [rip+ca_raw_used],CA_MAX_RAW
    ja .Lca_full
    mov rax,r15
    mov r8d,ebx
    call .Lca_fixup
    jmp .Lca_loop

.Lca_sig_item:
    ca_need ca_sig_sym
    call .Lca_token
    ca_finished
    call .Lca_reference
    mov ecx,[rip+ca_nsig]
    cmp ecx,CA_MAX_SIG
    jae .Lca_full
    lea rdx,[rip+ca_sig]
    mov [rdx+rcx*8],rax
    inc dword ptr [rip+ca_nsig]
    jmp .Lca_loop
