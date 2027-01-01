# SPDX-License-Identifier: Apache-2.0
# With at most 17 unique runtime externals and 48 fixups both objects
# fit in the 16 KiB output area. External indices begin at 2 on each ABI.
.text
.Lext_name:
    lea rax, [rip+link_names]
    movzx eax, byte ptr [rax+r11]
    call .Lname_at
    xor ecx, ecx
1:  cmp byte ptr [rsi+rcx], 0
    je 2f
    inc ecx
    jmp 1b
2:  ret
.Lwrite_object:
    lea rbx, [rip+object]
    mov rdi, rbx
    mov edx, [rip+code_size]
    mov ebp, [rip+nfix]
    lea r12, [rip+fixups]
    lea r10, [rip+link_refs]
    cmp dword ptr [rip+target], 0
    jne .Lapply_elf
    lea rsi, [rip+.Lcoff]
    mov ecx, 140
    rep movsb
    mov eax, [rip+nextern]
    add eax, 2
    mov [rbx+12], eax
    mov [rbx+36], edx
    lea eax, [rdx+140]
    mov [rbx+80], eax
    add eax, 8
    mov [rbx+120], eax
    add eax, 12
    mov [rbx+44], eax
    mov [rbx+52], bp
    imul ecx, ebp, 10
    add eax, ecx
    mov [rbx+124], eax
    add eax, 30
    mov [rbx+8], eax
    lea rsi, [rip+code]
    mov ecx, edx
    rep movsb
    mov [rdi+12], edx
    lea rsi, [rip+.Lwin_tables]
    mov ecx, 12
    rep movsb
    add rdi, 8
    xor ecx, ecx
1:  mov eax, [r12+rcx*4]
    stosd
    movzx eax, byte ptr [r10+rcx]
    stosd
    mov ax, 4
    stosw
    inc ecx
    cmp ecx, ebp
    jb 1b
    lea rsi, [rip+.Lpdata_relocations]
    mov ecx, 30
    rep movsb
    mov dword ptr [rdi-6], 1             # .xdata
    mov dword ptr [rip+str_size], 4
    mov word ptr [rdi+12], 1
    lea rsi, [rip+symbol]
    mov ecx, [rip+symbol_size]
    call .Lcoff_name
    lea rsi, [rip+.Lxdata_symbol]
    mov ecx, 18
    rep movsb
    xor r11d, r11d
2:  call .Lext_name
    call .Lcoff_name
    inc r11d
    cmp r11d, [rip+nextern]
    jb 2b
    mov ecx, [rip+str_size]
    mov [rip+string_pool], ecx
    jmp .Lapply_end
.Lapply_elf:
    lea rsi, [rip+.Lelf]
    mov ecx, EBASE
    rep movsb
    mov [rbx+160], edx
    mov [rbx+552], edx
    lea rsi, [rip+code]
    mov ecx, edx
    rep movsb
    lea eax, [rdx+EBASE+7]
    and eax, -8
    mov [rbx+216], eax
    lea rdi, [rbx+rax]
    imul ecx, ebp, 24
    mov [rbx+224], ecx
    add eax, ecx
    mov [rbx+344], eax
    xor ecx, ecx
1:  mov eax, [r12+rcx*4]
    stosq
    mov eax, 4
    stosd
    movzx eax, byte ptr [r10+rcx]
    stosd
    mov rax, -4
    stosq
    inc ecx
    cmp ecx, ebp
    jb 1b
    mov dword ptr [rip+str_size], 1
    lea rsi, [rip+symbol]
    mov ecx, [rip+symbol_size]
    call .Lpool
    xor r11d, r11d
2:  call .Lext_name
    call .Lpool
    imul edx, r11d, 24
    mov [rbx+rdx+560], eax
    mov byte ptr [rbx+rdx+564], 0x12
    inc r11d
    cmp r11d, [rip+nextern]
    jb 2b
    imul eax, r11d, 24
    add eax, 48
    mov [rbx+288], eax
    mov ecx, [rip+str_size]
    mov [rbx+352], ecx
.Lapply_end:
    lea rsi, [rip+string_pool]
    rep movsb
    sub rdi, rbx
    mov [rip+object_size], edi
    ret

# Read the function name and exact text range. The decoded application
# arities and drops must reproduce all other bytes and all relocations.
.Lread_object:
    mov rbx, rsi
    cmp dword ptr [rip+item_size], 16384
    ja .Linvalid
    cmp dword ptr [rip+item_size], 220
    jb .Linvalid
    cmp word ptr [rbx], 0x8664
    jne .Lread_elf
    mov eax, [rbx+8]
    lea rsi, [rbx+rax]
    mov eax, [rbx+12]
    cmp eax, 3
    jb .Linvalid
    cmp eax, 19
    ja .Linvalid
    imul eax, eax, 18
    lea r12, [rsi+rax]
    cmp r12, r13
    jae .Linvalid
    cmp dword ptr [rsi], 0
    jne 1f
    mov eax, [rsi+4]
    lea rsi, [r12+rax]
    cmp rsi, r13
    jae .Linvalid
1:  call .Lsymbol
    lea rsi, [rbx+140]
    mov ecx, [rbx+36]
    jmp .Lextent
.Lread_elf:
    cmp dword ptr [rip+item_size], EBASE+24
    jb .Linvalid
    cmp dword ptr [rbx], 0x464c457f
    jne .Linvalid
    mov dword ptr [rip+target], 1
    mov eax, [rbx+344]
    lea rsi, [rbx+rax+1]
    cmp rsi, r13
    jae .Linvalid
    call .Lsymbol
    lea rsi, [rbx+EBASE]
    mov ecx, [rbx+160]
.Lextent:
    cmp ecx, 4096
    ja .Linvalid
    lea rax, [rsi+rcx]
    cmp rax, r13
    ja .Linvalid
    mov r13, rax
    ret
