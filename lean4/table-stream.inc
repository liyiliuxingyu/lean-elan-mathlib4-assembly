# SPDX-License-Identifier: Apache-2.0
# Pack independent objects or independent text listings in a bounded
# length-prefixed stream. No filenames are taken from an input stream.
.equ TA_LIMIT,201326592             # 192 MiB per stream
.equ TA_COUNT,8192
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
ta_dump: .asciz "dump-all"
ta_build:.asciz "build-all"
ta_obj:  .ascii "LEANOBJS"
ta_src:  .ascii "LEANTEXT"
.bss
.balign 8
ta_store: .skip 8
ta_back:  .skip 4

.text
.Lta_build:
    mov dword ptr [rip+ta_back],1
.Lta_dump:
    mov rdi,[rip+rt_argv]
    mov rdi,[rdi+16]
    mov esi,TA_LIMIT
    call .Lpie_load
    cmp rdx,16
    jbe .Lrt_invalid
    lea r12,[rax+16]
    lea r13,[rax+rdx]
    mov ebp,[rax+8]
    lea ecx,[rbp-1]
    cmp ecx,TA_COUNT-1
    ja .Lrt_invalid
    cmp dword ptr [rax+12],0
    jne .Lrt_invalid
    mov rsi,[rip+ta_obj]
    cmp dword ptr [rip+ta_back],0
    je 1f
    mov rsi,[rip+ta_src]
1:  cmp [rax],rsi
    jne .Lrt_invalid
    mov edi,TA_LIMIT
    call .Lpie_reserve
    mov [rip+rt_text],rax
    lea r14,[rax+16]
    lea r15,[rax+TA_LIMIT]
    mov [rax+8],rbp
    mov rsi,[rip+ta_src]
    .ifdef FIELD_VIEW
    cmp dword ptr [rip+fv_flag],0
    je .Lfv_regular_stream
    mov rsi,[rip+fv_magic]
.Lfv_regular_stream:
    .endif
    mov edi,IM_MAX
    cmp dword ptr [rip+ta_back],0
    je 2f
    mov rsi,[rip+ta_obj]
    mov edi,RT_LIMIT
2:  mov [rax],rsi
    call .Lpie_reserve
    mov [rip+ta_store],rax
.Lta_record:
    lea rax,[r12+4]
    cmp rax,r13
    jae .Lrt_invalid
    mov ebx,[r12]
    test ebx,ebx
    jz .Lrt_invalid
    mov r12,rax
    add rax,rbx
    cmp rax,r13
    ja .Lrt_invalid
    mov rdi,r12
    mov rsi,rbx
    lea rdx,[r14+4]
    mov rcx,r15
    sub rcx,rdx
    jbe .Lpie_mem_bad
    cmp dword ptr [rip+ta_back],0
    jne .Lta_read_src
    cmp ebx,IM_MAX
    ja .Lpie_mem_bad
    cmp ecx,RT_LIMIT
    jbe 1f
    mov ecx,RT_LIMIT
1:  call lean_asm_image_dump
    call .Lrt_positive
    mov [r14],eax
    lea rdi,[r14+4]
    mov rsi,rax
    mov rdx,[rip+ta_store]
    mov rcx,rbx
    call lean_asm_image_build
    jmp .Lta_compare
.Lta_read_src:
    cmp ebx,RT_LIMIT
    ja .Lpie_mem_bad
    cmp ecx,IM_MAX
    jbe 1f
    mov ecx,IM_MAX
1:  call lean_asm_image_build
    call .Lrt_positive
    mov [r14],eax
    lea rdi,[r14+4]
    mov rsi,rax
    mov rdx,[rip+ta_store]
    mov rcx,rbx
    call lean_asm_image_dump
.Lta_compare:
    call .Lrt_positive
    cmp rax,rbx
    jne .Lrt_mismatch
    mov rcx,rbx
    mov rdi,[rip+ta_store]
    mov rsi,r12
    repe cmpsb
    jne .Lrt_mismatch
    .ifdef FIELD_VIEW
    cmp dword ptr [rip+fv_flag],0
    je .Lfv_regular_size
    call .Lfv_batch
.Lfv_regular_size:
    .endif
    add r12,rbx
    mov eax,[r14]
    lea r14,[r14+rax+4]
    dec ebp
    jnz .Lta_record
    cmp r12,r13
    jne .Lrt_invalid
    mov rsi,[rip+rt_text]
    mov rdx,r14
    sub rdx,rsi
    jmp .Lrt_write
