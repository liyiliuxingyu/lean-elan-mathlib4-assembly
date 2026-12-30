# SPDX-License-Identifier: Apache-2.0
# Deterministic, regular System V archive. A fresh library each time.
# Build a big-endian 32-bit symbol directory and optional name table
# from the original input files, never from a host directory listing.
.equ LW_LEN, 4
.equ LW_NAME, 8
.equ LW_LONG, 16
.bss
.Lle_ar_words: .long 0
.Lle_ar_names: .long 0
.Lle_ar_bytes: .long 0
.section .rodata
.Lle_lib_ok: .asciz "Created indexed GNU archive.\n"
.Lle_lib_bad: .asciz "Expected distinct portable .o file names and defined global symbols.\n"
.Lle_header:
    .ascii "                0           0     0     644               \x60\n"
.if (.-.Lle_header) != 60
.error "bad archive header size"
.endif

.text
.Lle_lib_error:
    lea rsi, [rip+.Lle_lib_bad]
    jmp .Lle_fail

# EAX -> unsigned decimal, left justified at RDI. Up to ten digits.
.Lle_decimal:
    mov ecx, 10
    xor r8d, r8d
1:  xor edx, edx
    div ecx
    add edx, '0'
    push rdx
    inc r8d
    test eax, eax
    jnz 1b
2:  pop rax
    stosb
    dec r8d
    jnz 2b
    ret

# EAX body length, RDI header. Preserve RDI.
.Lle_ar_header:
    push rdi
    lea rsi, [rip+.Lle_header]
    mov ecx, 60
    rep movsb
    sub rdi, 12
    call .Lle_decimal
    pop rdi
    ret

# R12 input, R15 member data. Separators can differ across hosts.
.Lle_basename:
    mov rsi, [r12+F_PATH]
    mov rdi, rsi
1:  lodsb
    cmp al, '/'
    je 2f
    cmp al, 92
    jne 3f
2:  mov rdi, rsi
3:  test al, al
    jnz 1b
    dec rsi
    mov rcx, rsi
    sub rcx, rdi
    cmp rcx, 3
    jb .Lle_lib_error
    cmp rcx, 255
    ja .Lle_lib_error
    cmp word ptr [rsi-2], 0x6f2e
    jne .Lle_lib_error
    mov [r15+LW_NAME], rdi
    mov [r15+LW_LEN], ecx
    mov rsi, rdi
4:  lodsb
    cmp al, '-'
    je 5f
    cmp al, '_'
    je 5f
    cmp al, '.'
    je 5f
    cmp al, '+'
    je 5f
    mov dl, al
    sub dl, '0'
    cmp dl, 9
    jbe 5f
    or al, 32
    sub al, 'a'
    cmp al, 25
    ja .Lle_lib_error
5:  dec ecx
    jnz 4b
    lea rbx, [rip+.Lle_members]
6:  cmp rbx, r15
    je 7f
    mov rsi, [rbx+LW_NAME]
    mov rdi, [r15+LW_NAME]
    call .Lle_equal
    je .Lle_lib_error
    add rbx, LA_BYTES
    jmp 6b
7:  mov ecx, [r15+LW_LEN]
    cmp ecx, 15
    jbe 8f
    mov edx, [rip+.Lle_ar_names]
    mov [r15+LW_LONG], edx
    lea edx, [rdx+rcx+2]
    mov [rip+.Lle_ar_names], edx
8:  ret

.Lle_make_archive:
    lea r12, [rip+.Lle_files]
    lea r15, [rip+.Lle_members]
    lea rbx, [rip+.Lle_keys_ar]
.Lle_ar_record:
    push rbx
    call .Lle_basename
    pop rbx
    mov r13d, [r12+F_LIMIT]
    imul r14d, r13d, 24
    add r14, [r12+F_SYMS]
.Lle_ar_collect:
    cmp r13d, [r12+F_NSYM]
    jae .Lle_ar_recorded
    movzx eax, byte ptr [r14+4]
    sub eax, 16                        # global NOTYPE, OBJECT or FUNC
    cmp eax, 2
    ja .Lle_bad
    movzx eax, word ptr [r14+6]
    test eax, eax
    jz .Lle_ar_skip
    cmp eax, 0xfff1
    je 1f
    cmp eax, [r12+F_COUNT]
    jae .Lle_bad
1:  cmp dword ptr [rip+.Lle_ar_nkeys], LA_KEYS
    jae .Lle_limit
    call .Lle_sym_name
    sub rdi, rsi                       # includes the trailing zero
    cmp edi, 2
    jb .Lle_bad
    mov [rbx], rsi
    mov [rbx+8], edi
    mov eax, [rip+.Lle_ar_used]
    mov [rbx+12], eax
    add [rip+.Lle_ar_words], edi
    inc dword ptr [rip+.Lle_ar_nkeys]
    add rbx, 16
.Lle_ar_skip:
    add r14, 24
    inc r13d
    jmp .Lle_ar_collect
.Lle_ar_recorded:
    add r15, LA_BYTES
    add r12, F_BYTES
    inc dword ptr [rip+.Lle_ar_used]
    mov eax, [rip+.Lle_ar_used]
    cmp eax, [rip+.Lle_count]
    jb .Lle_ar_record

    mov ecx, [rip+.Lle_ar_nkeys]
    test ecx, ecx
    jz .Lle_lib_error
    mov eax, [rip+.Lle_ar_words]
    lea eax, [rax+rcx*4+5]
    and eax, -2
    mov [rip+.Lle_ar_bytes], eax
    add eax, 68
    mov edx, [rip+.Lle_ar_names]
    test edx, edx
    jz 1f
    lea eax, [rax+rdx+61]
    and eax, -2
1:  lea r12, [rip+.Lle_files]
    lea r15, [rip+.Lle_members]
    mov ecx, [rip+.Lle_count]
2:  mov [r15+LA_OFF], eax
    add eax, [r12+F_SIZE]
    add eax, 61
    and eax, -2
    cmp eax, LE_OUTPUT
    ja .Lle_limit
    add r15, LA_BYTES
    add r12, F_BYTES
    dec ecx
    jnz 2b
    mov [rip+.Lle_size], eax

    lea rdi, [rip+.Lle_image]
    mov rax, 0x0a3e686372613c21
    stosq
    mov eax, [rip+.Lle_ar_bytes]
    call .Lle_ar_header
    mov byte ptr [rdi], '/'
    mov dword ptr [rdi+40], 0x20202030
    add rdi, 60
    mov eax, [rip+.Lle_ar_nkeys]
    mov ecx, eax
    bswap eax
    stosd
    lea r14, [rip+.Lle_keys_ar]
    lea r15, [rip+.Lle_members]
3:  imul eax, dword ptr [r14+12], LA_BYTES
    mov eax, [r15+rax+LA_OFF]
    bswap eax
    stosd
    add r14, 16
    dec ecx
    jnz 3b
    lea r14, [rip+.Lle_keys_ar]
    mov edx, [rip+.Lle_ar_nkeys]
4:  mov rsi, [r14]
    mov ecx, [r14+8]
    rep movsb
    add r14, 16
    dec edx
    jnz 4b
    test dil, 1
    jz 5f
    xor eax, eax
    stosb
5:  mov eax, [rip+.Lle_ar_names]
    test eax, eax
    jz .Lle_ar_body
    inc eax
    and eax, -2
    call .Lle_ar_header
    mov word ptr [rdi], 0x2f2f
    add rdi, 16
    mov al, ' '
    mov ecx, 32
    rep stosb
    add rdi, 12
    mov edx, [rip+.Lle_count]
6:  mov ecx, [r15+LW_LEN]
    cmp ecx, 15
    jbe 7f
    mov rsi, [r15+LW_NAME]
    rep movsb
    mov ax, 0x0a2f
    stosw
7:  add r15, LA_BYTES
    dec edx
    jnz 6b
    test dil, 1
    jz .Lle_ar_body
    mov al, 10
    stosb

.Lle_ar_body:
    lea r12, [rip+.Lle_files]
    lea r13, [rip+.Lle_image]
    mov r14d, [rip+.Lle_count]
    lea r15, [rip+.Lle_members]
1:  mov eax, [r15+LA_OFF]
    add rax, r13
    cmp rdi, rax
    jne .Lle_bad_ar
    mov eax, [r12+F_SIZE]
    call .Lle_ar_header
    push rdi
    mov ecx, [r15+LW_LEN]
    cmp ecx, 15
    ja 2f
    mov rsi, [r15+LW_NAME]
    rep movsb
    mov al, '/'
    stosb
    jmp 3f
2:  mov al, '/'
    stosb
    mov eax, [r15+LW_LONG]
    call .Lle_decimal
3:  pop rdi
    add rdi, 60
    mov rsi, [r12+F_BUF]
    mov rcx, [r12+F_SIZE]
    rep movsb
    test dil, 1
    jz 4f
    mov al, 10
    stosb
4:  add r12, F_BYTES
    add r15, LA_BYTES
    dec r14d
    jnz 1b
    sub rdi, r13
    cmp edi, [rip+.Lle_size]
    jne .Lle_bad_ar
    jmp .Lle_ready
