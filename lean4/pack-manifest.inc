# SPDX-License-Identifier: Apache-2.0
# Read the fixed, canonical NATIVE.json markers and MODULES.tsv columns.
# No manifest string can supply a destination file name. Source paths are
# built from bounded ASCII module components below the source directory.
.Lpk_find:
    lea r8,[rip+pk_meta]
    mov r9,[rip+pk_meta_end]
.Lpk_find_bounds:
1:  cmp r8,r9
    jae .Lpk_meta
    mov rdi,r8
    mov rdx,rsi
2:  mov al,[rdx]
    test al,al
    jz 3f
    cmp rdi,r9
    jae .Lpk_meta
    cmp al,[rdi]
    jne 4f
    inc rdi
    inc rdx
    jmp 2b
3:  mov rax,rdi
    ret
4:  inc r8
    jmp 1b

.Lpk_digest_field:
    call .Lpk_find
    lea rdi,[rax+64]
    cmp rdi,[rip+pk_meta_end]
    jae .Lpk_meta
    cmp byte ptr [rdi],34
    jne .Lpk_meta
    ret

# RDI bytes, RSI length, RDX expected lowercase digest of exactly 64 bytes.
# Reuse the existing scalar hash implementation from Mathlib.
.Lpk_hash:
    push rdx
    lea rdx,[rip+pk_sha]
    call mathlib_sha256
    pop rdi
    lea rsi,[rip+pk_sha]
    lea r8,[rip+pk_digits]
    mov ecx,32
1:  movzx eax,byte ptr [rsi]
    mov edx,eax
    shr eax,4
    and edx,15
    mov al,[r8+rax]
    mov dl,[r8+rdx]
    cmp al,[rdi]
    jne 2f
    cmp dl,[rdi+1]
    jne 2f
    inc rsi
    add rdi,2
    dec ecx
    jnz 1b
2:  ret

.Lpk_uint:
    mov rdi,r12
    xor eax,eax
1:  cmp r12,r13
    jae 2f
    movzx edx,byte ptr [r12]
    sub edx,48
    cmp edx,9
    ja 2f
    cmp eax,1000000
    ja .Lpk_row
    imul eax,eax,10
    add eax,edx
    inc r12
    jmp 1b
2:  cmp r12,rdi
    je .Lpk_row
    ret

.Lpk_parse:
    mov qword ptr [rip+pk_file],0
    lea r8,[rip+pk_col]
    lea r9,[rip+pk_length]
    xor ebx,ebx
    mov rdi,r12
.Lpk_column:
    mov [r8+rbx*8],rdi
    mov rdx,rdi
    mov al,9
    cmp ebx,6
    jb 1f
    mov al,10
1:  mov rcx,r13
    sub rcx,rdi
    jbe .Lpk_row
    repne scasb
    jne .Lpk_row
    lea rcx,[rdi-1]
    sub rcx,rdx
    mov [r9+rbx*4],ecx
    cmp ebx,6
    je 2f
    test ecx,ecx
    jz .Lpk_row
    cmp ecx,1024
    ja .Lpk_row
    # Fields before the final imports column may not extend to another row.
    mov r10,rdi
    mov rdi,rdx
    mov al,10
    repne scasb
    je .Lpk_row
    mov rdi,r10
    inc ebx
    jmp .Lpk_column
2:  mov [rip+pk_next],rdi
    cmp dword ptr [r9+5*4],64
    jne .Lpk_row
    mov ecx,[r9]
    cmp ecx,PK_MAX_MODULE
    ja .Lpk_row
    mov rsi,[r8]
    lea rdi,[rip+pk_module]
    mov dword ptr [rdi],0x2f637273     # src/
    add rdi,4
    xor edx,edx
.Lpk_component:
    lodsb
    cmp al,46
    je .Lpk_dot
    cmp al,95
    je .Lpk_alpha
    cmp al,39
    je .Lpk_alpha
    cmp al,48
    jb .Lpk_row
    cmp al,57
    jbe .Lpk_alpha
    mov bl,al
    or bl,32
    cmp bl,97
    jb .Lpk_row
    cmp bl,122
    ja .Lpk_row
.Lpk_alpha:
    inc edx
    jmp 1f
.Lpk_dot:
    test edx,edx
    jz .Lpk_row
    xor edx,edx
    .ifndef PACK_FIXED
    mov al,47
    .endif
1:  stosb
    dec ecx
    jnz .Lpk_component
    test edx,edx
    jz .Lpk_row
    mov dword ptr [rdi],0x732e          # .s
    mov dword ptr [rip+pk_program],-1
    mov r12,[r8+3*8]
    mov r13d,[r9+3*4]
    cmp r13d,9
    jne .Lpk_program_row
    cmp byte ptr [r12],109
    jne .Lpk_row
    cmp word ptr [r12+7],0x6f2e
    jne .Lpk_row
    inc r12
    lea r13,[r12+6]
    call .Lpk_uint
    cmp r12,r13
    jne .Lpk_row
    cmp eax,[rip+pk_members]
    jne .Lpk_row
    ret
.Lpk_program_row:
    # Accept only the five entry points under programs/ and only once each.
    lea r10,[rip+pk_paths]
    xor ebx,ebx
1:  cmp ebx,5
    jae .Lpk_row
    mov rdi,r10
    xor eax,eax
    mov ecx,64
    repne scasb
    mov r11,rdi
    lea rdx,[rdi-1]
    sub rdx,r10
    cmp edx,r13d
    jne 2f
    mov rsi,r12
    mov rdi,r10
    mov ecx,edx
    repe cmpsb
    jne 2f
    sub edx,11
    cmp edx,[r9]
    jne .Lpk_row
    mov rsi,[r8]
    lea rdi,[r10+9]
    mov ecx,edx
    repe cmpsb
    jne .Lpk_row
    bts dword ptr [rip+pk_driver_mask],ebx
    jc .Lpk_row
    mov [rip+pk_program],ebx
    mov rsi,r10
    call .Lpk_take
    mov rsi,rax
    mov rdi,[rip+pk_col+5*8]
    mov ecx,64
    repe cmpsb
    jne .Lpk_meta
    ret
2:  mov r10,r11
    inc ebx
    jmp 1b
