# SPDX-License-Identifier: Apache-2.0
# R12 = file, R13 = end, R14 = saved SP, R15 = buffered output.
# EBX is the zero-based table index including any COFF auxiliaries.
# RBP points to the current entry. The caller has checked each span.
.Lemit:
    inc dword ptr [rip+func_count]
    cmp dword ptr [rip+func_count], FUNC_MAX
    ja .Llarge
    lea rdx, [rip+used]
    mov eax, [rip+sect_id]
    cmp byte ptr [rdx+rax], 0
    jne .Lbad
    mov byte ptr [rdx+rax], 1
    mov eax, [rip+func_size]
    test eax, eax
    jz .Lbad
    add [rip+total_size], eax
    jc .Lbad
    mov eax, [rip+total_size]
    lea rax, [r12+rax]
    cmp rax, r13
    ja .Lbad
    mov rsi, [rip+name_base]
    mov rdi, [rip+name_limit]
    xor ecx, ecx
    mov r8d, 5381
.Lspan_name:
    cmp rsi, rdi
    jb 1f
    # A COFF short name can fill all eight bytes without a terminator.
    cmp [rip+name_base], rbp
    jne .Lbad
    jmp .Lspan_end
1:  movzx eax, byte ptr [rsi]
    test eax, eax
    jz .Lspan_end
    cmp al, 95
    je .Lspan_ok
    mov edx, eax
    or edx, 32
    sub edx, 97
    cmp edx, 25
    jbe .Lspan_ok
    test ecx, ecx
    jz .Lbad
    lea edx, [rax-48]
    cmp edx, 9
    ja .Lbad
.Lspan_ok:
    imul r8d, r8d, 33
    add r8d, eax
    inc ecx
    cmp ecx, NAME_MAX
    ja .Llarge
    inc rsi
    jmp .Lspan_name
.Lspan_end:
    test ecx, ecx
    jz .Lbad
    mov [rip+name_size], ecx

    # The object must have its own .text$NAME or .text.NAME section.
    mov rsi, [rip+text_name]
    lea rax, [rsi+rcx+6]
    cmp rax, [rip+sect_end]
    jae .Lbad
    cmp byte ptr [rax], 0
    jne .Lbad
    mov rdi, [rip+sect_prefix]
    mov ecx, 6
    repe cmpsb
    jne .Lbad
    mov r10, rsi
    mov rdi, [rip+name_base]
    mov ecx, [rip+name_size]
    repe cmpsb
    jne .Lbad

    # Only store the checked NUL-terminated section suffix. The table
    # has two slots per permitted entry. Reject duplicate public names.
    lea r9, [rip+hash_names]
.Lspan_hash:
    and r8d, 8191
    mov rdi, [r9+r8*8]
    test rdi, rdi
    jz .Lspan_new
    mov rsi, r10
    mov ecx, [rip+name_size]
    inc ecx
    repe cmpsb
    je .Lbad
    inc r8d
    jmp .Lspan_hash
.Lspan_new:
    mov [r9+r8*8], r10
    cmp dword ptr [rip+mode], 0
    je .Lspan_hit
    mov eax, [rip+name_size]
    sub eax, [rip+query_size]
    jb .Lspan_skip
    cmp dword ptr [rip+mode], 1
    jne .Lspan_find
    test eax, eax
    jnz .Lspan_skip
.Lspan_find:
    mov rsi, r10
    lea rdi, [rip+query]
    mov ecx, [rip+query_size]
    repe cmpsb
    je .Lspan_hit
    inc r10
    dec eax
    jns .Lspan_find
.Lspan_skip:
    ret
.Lspan_hit:
    inc dword ptr [rip+matched]
    lea rdx, [rip+output+OUT_MAX-192]
    mov eax, [rip+name_size]
    add rax, r15
    cmp rax, rdx
    ja .Llarge
    mov rsi, [rip+format]
    call .Lcopy
    mov rsi, [rip+name_base]
    mov ecx, [rip+name_size]
    mov rdi, r15
    rep movsb
    mov r15, rdi
    byteout 9
    field sect_id
    byteout 9
    mov eax, ebx
    call .Lnumber
    byteout 9
    field file_offset
    byteout 9
    field func_size
    byteout 9
    field nreloc
    byteout 9

    # Reuse the project's System V SHA-256 routine on both hosts.
    mov edi, [rip+file_offset]
    add rdi, r12
    mov esi, [rip+func_size]
    lea rdx, [rip+scratch]
    push rbp
    mov rbp, rsp
    and rsp, -16
    call mathlib_sha256
    mov rsp, rbp
    pop rbp
    lea rsi, [rip+scratch]
    lea r8, [rip+hex_table]
    mov ecx, 32
1:  lodsb
    call .Lspan_hex
    dec ecx
    jnz 1b
    byteout 10
    cmp dword ptr [rip+mode], 1
    jne .Lspan_skip

    mov r9d, [rip+file_offset]
    mov r10d, [rip+func_size]
.Lspan_row:
    lea rdx, [rip+output+OUT_MAX-64]
    cmp r15, rdx
    ja .Llarge
    mov eax, r9d
    mov ecx, 8
1:  rol eax, 4
    mov edx, eax
    and edx, 15
    mov dl, [r8+rdx]
    byteout dl
    dec ecx
    jnz 1b
    mov ecx, 16
2:  byteout 32
    mov al, [r12+r9]
    call .Lspan_hex
    inc r9d
    dec r10d
    jz 3f
    dec ecx
    jnz 2b
    byteout 10
    jmp .Lspan_row
3:  byteout 10
    ret
.Lspan_hex:
    movzx eax, al
    mov edx, eax
    shr eax, 4
    and edx, 15
    mov al, [r8+rax]
    byteout al
    mov al, [r8+rdx]
    byteout al
    ret
