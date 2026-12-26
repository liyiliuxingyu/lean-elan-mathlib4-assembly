# SPDX-License-Identifier: Apache-2.0
# R14 addresses the active section. R12 and R13 delimit the current line.
# Pool entries may be far apart in the source. Four independent scratch
# areas let each pool grow without moving references in other sections.
.Lea_string:
    cmp dword ptr [rax+CN_STR],0
    jne .Lca_ret
    mov dword ptr [rax+CN_STR],-1
    mov ecx,[rip+ca_long]
    lea rdx,[rip+ca_order]
    mov [rdx+rcx*8],rax
    inc dword ptr [rip+ca_long]
    ret

.Lea_new:
    call .Lea_string
    mov r8,rax
    mov edx,[rip+ca_sections]
    cmp edx,EA_MAX_SEC
    jae .Lca_full
    ea_by_id r14,rdx
    xor eax,eax
    mov rdi,r14
    mov ecx,8
    rep stosq
    mov [r14+ES_NAME],r8
    mov [r14+ES_ID],edx
    mov dword ptr [r14+ES_KIND],1
    mov dword ptr [r14+ES_ALIGN],1
    mov eax,[rip+ca_raw_used]
    mov [r14+ES_RAW],eax
    mov eax,[rip+ca_nrel]
    mov [r14+ES_FIRST],eax
    inc dword ptr [rip+ca_sections]
    ret

.Lea_close:
    cmp byte ptr [r14+ES_READY],1
    jne .Lca_bad
    cmp dword ptr [r14+ES_COUNT],0
    je .Lca_ret
    mov r8,[r14+ES_NAME]
    mov ecx,[r8+CN_LEN]
    mov eax,[rip+ea_rela_used]
    lea edx,[rax+rcx+5]
    cmp edx,EA_MAX_RELA_NAMES
    ja .Lca_full
    mov [rip+ea_rela_used],edx
    lea r9,[rip+ea_rela_names]
    add r9,rax
    mov dword ptr [r9],0x6c65722e      # .rel
    mov byte ptr [r9+4],97
    lea rdi,[r9+5]
    mov rsi,[r8+CN_PTR]
    lea edx,[rcx+5]
    rep movsb
    mov rsi,r9
    call .Lca_intern
    call .Lea_new
    mov dword ptr [r14+ES_KIND],4
    mov dword ptr [r14+ES_FLAGS],64
    mov dword ptr [r14+ES_ALIGN],8
    mov dword ptr [r14+ES_ENT],24
    imul eax,[r14-64+ES_COUNT],24
    mov [r14+ES_SIZE],eax
    ret

# Reserve EAX bytes in a materialized section, returning RDI.
.Lea_alloc:
    mov edi,[r14+ES_SIZE]
    mov ecx,edi
    add ecx,eax
    jc .Lca_full
    mov edx,[r14+ES_RAW]
    cmp byte ptr [r14+ES_POOL],0
    je 1f
    cmp ecx,EA_MAX_POOL
    ja .Lca_full
    jmp 2f
1:  add [rip+ca_raw_used],eax
    cmp dword ptr [rip+ca_raw_used],CA_MAX_RAW
    ja .Lca_full
2:  mov [r14+ES_SIZE],ecx
    add edi,edx
    lea rdx,[rip+ca_raw]
    add rdi,rdx
    ret

.Lca_directive:
    cmp dword ptr [rip+ca_signature],0
    jne .Lea_sig_item
    ca_match ea_nops,1f
    sub r12,6
    jmp .Lca_instruction
1:  ca_match ea_sect,2f
    call .Lea_close
    jmp .Lea_section
2:  ca_match ea_addrsig,3f
    ca_finished
    call .Lea_close
    mov rax,[r14+ES_NAME]
    cmp dword ptr [rax+CN_LEN],15
    jne .Lca_bad
    mov rdi,[rax+CN_PTR]
    lea rsi,[rip+ea_stack]
    mov ecx,15
    repe cmpsb
    jne .Lca_bad
    lea rsi,[rip+ea_sig]
    mov edx,13
    call .Lca_intern
    call .Lea_new
    mov dword ptr [r14+ES_KIND],EA_ADDSIG
    mov dword ptr [r14+ES_FLAGS],0x80000000
    mov dword ptr [rip+ca_signature],1
    jmp .Lca_loop
3:  ca_match ea_type,4f
    call .Lca_token
    call .Lea_touch
    mov rbx,rax
    test dword ptr [rbx+CN_ROLE],EA_DEF|EA_TYPED
    jnz .Lca_bad
    ca_match ea_object,1f
    or dword ptr [rbx+CN_ROLE],EA_TYPED|1
    jmp 2f
1:  ca_need ea_func
    or dword ptr [rbx+CN_ROLE],EA_TYPED|2
2:  ca_finished
    jmp .Lca_loop
4:  cmp dword ptr [r14+ES_ID],2
    jbe .Lca_bad
    ca_match ea_align,5f
    cmp byte ptr [r14+ES_READY],0
    jne .Lca_bad
    cmp byte ptr [r14+ES_ALIGNED],0
    jne .Lca_bad
    call .Lca_number
    ca_finished
    cmp rax,4
    ja .Lca_bad
    mov ecx,eax
    mov eax,1
    shl eax,cl
    mov [r14+ES_ALIGN],eax
    mov byte ptr [r14+ES_ALIGNED],1
    jmp .Lca_loop
5:  cmp byte ptr [r14+ES_READY],1
    jne .Lca_bad
    ca_match ea_glob,6f
    call .Lca_token
    ca_finished
    call .Lea_touch
    test dword ptr [rax+CN_ROLE],EA_DEF|16
    jnz .Lca_bad
    or dword ptr [rax+CN_ROLE],16
    jmp .Lca_loop
6:  ca_match ea_size,.Lea_data
    call .Lca_token
    mov rbx,rax
    mov eax,[rbx+CN_ROLE]
    and eax,EA_SIZED|EA_DEF|EA_TYPED
    cmp eax,EA_DEF|EA_TYPED
    jne .Lca_bad
    mov eax,[rbx+CN_SECTION]
    cmp eax,[r14+ES_ID]
    jne .Lca_bad
    cmp r12,r13
    jae .Lca_bad
    cmp byte ptr [r12],44
    jne .Lca_bad
    inc r12
    call .Lca_number
    ca_finished
    cmp rax,CA_MAX_INPUT
    ja .Lca_full
    or dword ptr [rbx+CN_ROLE],EA_SIZED
    lea rdi,[rip+ca_name]
    sub rbx,rdi
    shr rbx,3
    lea rdi,[rip+ea_sizes]
    mov [rdi+rbx],eax
    jmp .Lca_loop

.Lea_section:
    mov r15,r12
    ca_match ea_stack,1f
    mov rsi,r15
    mov edx,15
    call .Lca_intern
    mov r15,rax
    ca_need ea_attr
    xor ebx,ebx
    jmp .Lea_form
1:  call .Lca_token
    mov r15,rax
    ca_need ea_attr
    mov ebx,6
    ca_match ea_ax,2f
    jmp .Lea_form
2:  mov ebx,3
    ca_match ea_aw,3f
    jmp .Lea_form
3:  mov ebx,0x32
    ca_match ea_ams,4f
    jmp .Lea_form
4:  mov ebx,0x12
    ca_match ea_am,5f
    jmp .Lea_form
5:  mov ebx,2
    ca_need ea_a
.Lea_form:
    ca_match ea_prog,.Lea_nobits
    xor ebp,ebp
    test ebx,0x10
    jz .Lea_open
    cmp r12,r13
    jae .Lca_bad
    cmp byte ptr [r12],44
    jne .Lca_bad
    inc r12
    call .Lca_number
    ca_finished
    cmp rax,32
    ja .Lca_bad
    mov ebp,eax
    cmp ebx,0x32
    jne 1f
    cmp ebp,1
    jne .Lca_bad
    jmp .Lea_open
1:  cmp ebp,4
    jb .Lca_bad
    lea eax,[rbp-1]
    test eax,ebp
    jnz .Lca_bad
    lea rdx,[rip+ea_pool]
    xor ecx,ecx
2:  cmp ecx,[rip+ea_pools]
    jae .Lea_open
    mov r14,[rdx+rcx*8]
    inc ecx
    cmp r15,[r14+ES_NAME]
    jne 2b
    cmp ebp,[r14+ES_ENT]
    jne .Lca_bad
    jmp .Lca_loop
.Lea_open:
    ca_finished
    mov rax,r15
    call .Lea_new
    mov [r14+ES_FLAGS],ebx
    mov [r14+ES_ENT],ebp
    cmp ebx,0x12
    jne .Lca_loop
    mov ecx,[rip+ea_pools]
    cmp ecx,4
    jae .Lca_full
    lea rdx,[rip+ea_pool]
    mov [rdx+rcx*8],r14
    inc dword ptr [rip+ea_pools]
    imul ecx,ecx,EA_MAX_POOL
    add ecx,CA_MAX_RAW
    mov [r14+ES_RAW],ecx
    mov byte ptr [r14+ES_POOL],1
    jmp .Lca_loop
.Lea_nobits:
    cmp ebx,3
    jne .Lca_bad
    ca_need ea_bss
    ca_finished
    mov rax,r15
    call .Lea_new
    mov dword ptr [r14+ES_KIND],8
    mov dword ptr [r14+ES_FLAGS],3
    jmp .Lca_loop

.Lca_label:
    cmp dword ptr [rip+ca_signature],0
    jne .Lca_bad
    cmp dword ptr [r14+ES_ID],2
    jbe .Lca_bad
    dec r13
    cmp byte ptr [r13],58
    jne .Lca_bad
    mov r15,r12
    call .Lca_token
    ca_finished
    test dword ptr [rax+CN_ROLE],EA_DEF
    jnz .Lca_bad
    mov rbx,rax
    mov r12,r15
    ca_match ea_sec,1f
    cmp byte ptr [r14+ES_READY],0
    jne .Lca_bad
    call .Lca_number
    ca_finished
    cmp rax,EA_MAX_SEC
    ja .Lca_bad
    cmp eax,[r14+ES_ID]
    jne .Lca_bad
    cmp dword ptr [rbx+CN_ROLE],0
    jne .Lca_bad
    mov [r14+ES_START],rbx
    mov byte ptr [r14+ES_READY],1
    or dword ptr [rbx+CN_ROLE],EA_SECTION|3
    jmp .Lea_define
1:  ca_match ea_jump,2f
    cmp byte ptr [r14+ES_READY],1
    jne .Lca_bad
    cmp dword ptr [r14+ES_FLAGS],6
    jne .Lca_bad
    cmp dword ptr [rbx+CN_ROLE],0
    jne .Lca_bad
    or dword ptr [rbx+CN_ROLE],EA_JUMP
    jmp .Lea_bind
2:  ca_match ea_cpi,3f
    cmp byte ptr [r14+ES_POOL],1
    jne .Lca_bad
    test dword ptr [rbx+CN_ROLE],EA_TYPED|16
    jnz .Lca_bad
    mov byte ptr [r14+ES_READY],1
    jmp .Lea_define
3:  cmp byte ptr [r14+ES_READY],1
    jne .Lca_bad
    test dword ptr [rbx+CN_ROLE],EA_TYPED
    jz .Lca_bad
    mov eax,[rbx+CN_ROLE]
    and eax,15
    cmp eax,2
    sete al
    cmp dword ptr [r14+ES_FLAGS],6
    sete dl
    cmp al,dl
    jne .Lca_bad
.Lea_define:
    mov rax,rbx
    call .Lea_touch
.Lea_bind:
    or dword ptr [rbx+CN_ROLE],EA_DEF
    mov eax,[r14+ES_ID]
    mov [rbx+CN_SECTION],eax
    mov eax,[r14+ES_SIZE]
    mov [rbx+CN_VALUE],eax
    jmp .Lca_loop

.Lea_data:
    cmp dword ptr [r14+ES_FLAGS],6
    je .Lca_bad
    cmp dword ptr [r14+ES_FLAGS],0
    je .Lca_bad
    ca_match ea_zero,.Lea_nonzero
    call .Lca_number
    ca_finished
    test rax,rax
    jz .Lca_bad
    cmp rax,CA_MAX_INPUT
    ja .Lca_full
    cmp dword ptr [r14+ES_KIND],8
    jne 1f
    cmp dword ptr [r14+ES_SIZE],0
    jne .Lca_bad
    mov [r14+ES_SIZE],eax
    jmp .Lca_loop
1:  mov ebx,eax
    call .Lea_alloc
    mov ecx,ebx
    xor eax,eax
    rep stosb
    jmp .Lca_loop
.Lea_nonzero:
    cmp dword ptr [r14+ES_KIND],1
    jne .Lca_bad
    ca_match ea_asciz,.Lea_bytes
.Lea_ascii:
    cmp r12,r13
    jae .Lca_bad
    mov bl,[r12]
    inc r12
    cmp bl,34
    je 3f
    cmp bl,32
    jb .Lca_bad
    cmp bl,126
    ja .Lca_bad
    cmp bl,92
    jne 2f
    cmp r12,r13
    jae .Lca_bad
    mov bl,[r12]
    inc r12
    cmp bl,92
    je 2f
    cmp bl,34
    jne .Lca_bad
2:  mov eax,1
    call .Lea_alloc
    mov [rdi],bl
    jmp .Lea_ascii
3:  ca_finished
    mov eax,1
    call .Lea_alloc
    mov byte ptr [rdi],0
    jmp .Lca_loop
.Lea_bytes:
    ca_match ea_byte,.Lea_expr
1:  ca_need ea_hex
    call .Lea_nibble
    shl eax,4
    mov ebx,eax
    call .Lea_nibble
    or ebx,eax
    mov eax,1
    call .Lea_alloc
    mov [rdi],bl
    cmp r12,r13
    je .Lca_loop
    ca_need ea_comma
    jmp 1b
.Lea_nibble:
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

.Lea_expr:
    test dword ptr [r14+ES_FLAGS],0x10
    jnz .Lca_bad
    mov ebx,1
    ca_match ea_quad,1f
    jmp 2f
1:  mov ebx,2
    ca_need ea_long
2:  call .Lca_token
    mov r15,rax
    call .Lca_delta
    mov rbp,rax
    cmp ebx,1
    je 3f
    ca_need ea_minus
3:  ca_finished
    mov esi,8
    cmp ebx,1
    je 4f
    mov esi,4
4:  mov eax,esi
    call .Lea_alloc
    xor eax,eax
    mov ecx,esi
    rep stosb
    mov edx,[r14+ES_SIZE]
    sub edx,esi
    mov rcx,rbp
    mov r8d,ebx
    mov rax,r15
    call .Lea_fix
    jmp .Lca_loop

.Lea_sig_item:
    ca_need ea_sig_sym
    call .Lca_token
    ca_finished
    call .Lea_reference
    mov ecx,[rip+ca_nsig]
    cmp ecx,CA_MAX_SIG
    jae .Lca_full
    lea rdx,[rip+ca_sig]
    mov [rdx+rcx*8],rax
    inc dword ptr [rip+ca_nsig]
    jmp .Lca_loop
