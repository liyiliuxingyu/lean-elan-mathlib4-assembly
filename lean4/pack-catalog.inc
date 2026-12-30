# SPDX-License-Identifier: Apache-2.0
# Index the fixed path-to-SHA-256 lines of ASSEMBLY.json and the five
# executable object lines in NATIVE.json. Lookups also require a byte
# comparison. Paths in these tables are never passed to the filesystem.
.equ PK_CATALOG,4194304
.equ PK_NOTICES,2097152
.bss
.balign 16
pk_catalog:    .skip PK_CATALOG
pk_map:        .skip 65536*16
pk_notices:    .skip PK_NOTICES
pk_notice_len: .skip 14*4
pk_remaining:  .skip 4

.ifdef LEANASM_COFF
.section .rdata,"dr"
.else
.section .rodata
.endif
pk_catalog_file: .asciz "ASSEMBLY.json"
pk_native_key:   .asciz "\n  \"native\": \""
pk_src_error:    .asciz "The input SHA-256 differs from ASSEMBLY.json.\n"
pk_notice_error: .asciz "Unmatched source, driver or notice in the manifest.\n"

.text
.Lpk_inventory:
    sub rsp,8
    lea rdi,[rip+pk_catalog_file]
    lea rsi,[rip+pk_catalog]
    mov edx,PK_CATALOG
    call .Lpk_read
    lea r12,[rip+pk_catalog]
    lea r13,[r12+rax]
    .ifdef PACK_FIXED
    mov ecx,OFFSET FX_TAG_BYTES
    cmp eax,ecx
    jb .Lpk_meta
    lea rsi,[rip+fx_tag]
    mov rdi,r12
    repe cmpsb
    jne .Lpk_meta
    .endif
    mov r8,r12
    mov r9,r13
    lea rsi,[rip+pk_native_key]
    call .Lpk_find_bounds
    lea rdx,[rax+64]
    cmp rdx,r13
    jae .Lpk_meta
    cmp byte ptr [rdx],34
    jne .Lpk_meta
    mov rdx,rax
    lea rdi,[rip+pk_meta]
    mov rsi,[rip+pk_meta_size]
    call .Lpk_hash
    jne .Lpk_content
    xor ebp,ebp
    call .Lpk_collect
    inc ebp
    lea r12,[rip+pk_meta]
    mov r13,[rip+pk_meta_end]
    call .Lpk_collect
    add rsp,8
    ret

# Collect only anchored lines of the form four spaces, quoted path,
# colon, space, then a quoted 64-byte digest. Each name must be unique.
.Lpk_collect:
    cmp r12,r13
    jae .Lca_ret
    mov r14,r12
    mov rdi,r12
    mov rcx,r13
    sub rcx,r12
    mov al,10
    repne scasb
    jne .Lpk_meta
    mov r12,rdi
    sub rdi,r14
    cmp rdi,79
    jb .Lpk_collect
    cmp dword ptr [r14],0x20202020
    jne .Lpk_collect
    cmp byte ptr [r14+4],34
    jne .Lpk_collect
    add r14,5
    test ebp,ebp
    jnz 1f
    cmp dword ptr [r14],0x2f637273     # src/
    je 2f
    movabs rax,0x5345534e4543494c      # LICENSES
    cmp [r14],rax
    jne .Lpk_collect
    cmp byte ptr [r14+8],47
    jne .Lpk_collect
    jmp 2f
1:  movabs rax,0x736d6172676f7270      # programs
    cmp [r14],rax
    jne .Lpk_collect
    cmp byte ptr [r14+8],47
    jne .Lpk_collect
2:  mov rdi,r14
    mov rcx,r12
    sub rcx,r14
    mov al,34
    repne scasb
    jne .Lpk_meta
    dec rdi
    lea rax,[rdi+69]
    cmp rax,r12
    jae .Lpk_meta
    cmp dword ptr [rdi],0x22203a22
    jne .Lpk_meta
    cmp byte ptr [rdi+68],34
    jne .Lpk_meta
    cmp byte ptr [rax],44
    jne 3f
    inc rax
3:  inc rax
    cmp rax,r12
    jne .Lpk_meta
    mov rdx,rdi
    sub rdx,r14
    cmp rdx,PK_MAX_MODULE+8
    ja .Lpk_full
    mov rsi,r14
    call .Lpk_slot
    cmp qword ptr [rdi],0
    jne .Lpk_meta
    cmp dword ptr [rip+pk_remaining],32768
    jae .Lpk_full
    mov [rdi],r14
    mov [rdi+8],edx
    inc dword ptr [rip+pk_remaining]
    jmp .Lpk_collect

# RSI name, EDX length. At most half of the table can be occupied.
.Lpk_slot:
    mov r10,rsi
    mov eax,2166136261
    xor ecx,ecx
1:  xor al,[rsi+rcx]
    imul eax,eax,16777619
    inc ecx
    cmp ecx,edx
    jb 1b
    mov r9d,eax
    shr eax,16
    xor r9d,eax
    lea r11,[rip+pk_map]
2:  movzx eax,r9w
    shl eax,4
    lea rdi,[r11+rax]
    mov r8,[rdi]
    test r8,r8
    jz .Lca_ret
    cmp [rdi+8],edx
    jne 3f
    mov rsi,r10
    mov ecx,edx
    mov rdi,r8
    repe cmpsb
    lea rdi,[r11+rax]
    je .Lca_ret
3:  inc r9d
    jmp 2b

# Relative file name in RSI. Each digest has exactly one consumer.
.Lpk_take:
    xor edx,edx
1:  cmp byte ptr [rsi+rdx],0
    je 2f
    inc edx
    jmp 1b
2:  test edx,edx
    jz .Lpk_meta
    call .Lpk_slot
    mov rax,[rdi]
    test rax,rax
    jz .Lpk_unmatched
    cmp dword ptr [rdi+12],0
    jne .Lpk_unmatched
    inc dword ptr [rdi+12]
    dec dword ptr [rip+pk_remaining]
    lea rax,[rax+rdx+4]
    ret

# RDI bytes, RSI length. Return the checked byte count in RAX.
.Lpk_auth:
    push rsi
    push rdi
    mov rsi,[rip+pk_file]
    call .Lpk_take
    mov rdx,rax
    pop rdi
    mov rsi,[rsp]
    call .Lpk_hash
    pop rax
    jne .Lpk_content
    ret

# The verified copies are held until the archive is complete, so changes
# to the source directory cannot substitute an unchecked license later.
.Lpk_notices:
    sub rsp,8
    lea r12,[rip+pk_license]
    lea r13,[rip+pk_notices]
    xor ebx,ebx
1:  mov rdi,r12
    mov rsi,r13
    lea rdx,[rip+pk_notices+PK_NOTICES]
    sub rdx,r13
    call .Lpk_read
    mov rdi,r13
    mov rsi,rax
    .ifdef PACK_FIXED
    cmp dword ptr [rip+fx_export],0
    je 2f
    call .Lfx_add_hash
    jmp 3f
2:
    .endif
    call .Lpk_auth
    .ifdef PACK_FIXED
3:
    .endif
    lea rdi,[rip+pk_notice_len]
    mov [rdi+rbx*4],eax
    inc ebx
    add r13,rax
    call .Lpk_advance
    jne 1b
    mov qword ptr [rip+pk_file],0
    add rsp,8
    ret
.Lpk_content:
    lea rsi,[rip+pk_src_error]
    jmp .Lpk_stop
.Lpk_unmatched:
    lea rsi,[rip+pk_notice_error]
    jmp .Lpk_stop
