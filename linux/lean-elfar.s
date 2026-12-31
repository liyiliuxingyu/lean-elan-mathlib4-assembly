# SPDX-License-Identifier: Apache-2.0
# Deterministic GNU archives for x86-64 Rust and compiler runtime objects.
# All input/output paths come from argv. The assembly plan has only member
# names and zero-based symbol owners. Publish only a complete matching image.
.intel_syntax noprefix
.equ PIE_TEXT_OUTPUT,1
.equ AR_MAX,134217728
.equ AR_OBJECT,67108864
.equ AR_MEMBERS,1024
.equ AR_SYMBOLS,65536
.equ AR_TEXT,8388608
.bss
.balign 16
ar_args:     .skip 8
ar_expected: .skip 8
ar_count:    .skip 4
ar_syms:     .skip 4
ar_index:    .skip 4
ar_strings:  .skip 4
ar_start:    .skip 4
ar_size:     .skip 4
ar_base:     .skip 8
ar_hash:     .skip 32
# name, length, header offset within the member area, data, size
ar_items:    .skip 32*AR_MEMBERS
# name, member number, length
ar_keys:     .skip 16*AR_SYMBOLS

.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
ar_usage:  .asciz "Usage: lean-elfar PLAN.s NEW.a MEMBER.o ...\n"
ar_input:  .asciz "Cannot read input or limit exceeded.\n"
ar_output: .asciz "Cannot create a new output file.\n"
ar_bad:    .asciz "Invalid .elfar64 plan, object or member count.\n"
ar_mem:    .asciz "Archive exceeds limits or available memory.\n"
ar_diff:   .asciz "Output SHA-256 differs. Check object order, symbols and member names.\n"
ar_ok:     .asciz "PASS - rebuilt and verified GNU archive.\n"
ar_digits: .ascii "0123456789abcdef"
ar_magic:  .ascii "!<arch>\n"
.text
.include "linux/pie-io.inc"

.Lpie_main:
    cld
    cmp edi,4
    jb .Lpie_usage
    sub edi,3
    cmp edi,AR_MEMBERS
    ja .Lpie_usage
    mov [rip+ar_count],edi
    mov [rip+ar_args],rsi
    mov rdi,[rsi+8]
    mov esi,AR_TEXT
    call .Lpie_load
    cmp rdx,78
    jb .Lar_invalid
    lea r13,[rax+rdx]
    mov rdx,0x34367261666c652e        # .elfar64
    cmp [rax],rdx
    jne .Lar_invalid
    cmp byte ptr [rax+8],32
    jne .Lar_invalid
    cmp byte ptr [rax+73],10
    jne .Lar_invalid
    lea r12,[rax+9]
    mov [rip+ar_expected],r12
    add r12,65
    lea r14,[rip+ar_items]
    mov r15d,[rip+ar_count]

# One printable, leaf-only member name per input. Names of 16 or more
# characters are represented by the // table in order of appearance.
.Lar_member:
    lea rax,[r12+4]
    cmp rax,r13
    ja .Lar_invalid
    cmp word ptr [r12],0x206d          # m SP
    jne .Lar_invalid
    add r12,2
    mov [r14],r12
    xor ecx,ecx
.Lar_char:
    cmp r12,r13
    jae .Lar_invalid
    movzx eax,byte ptr [r12]
    inc r12
    cmp al,10
    je .Lar_name_end
    cmp al,46
    je 1f
    cmp al,45
    je 1f
    cmp al,43
    je 1f
    cmp al,95
    je 1f
    lea edx,[rax-48]
    cmp edx,9
    jbe 1f
    or al,32
    sub al,97
    cmp al,25
    ja .Lar_invalid
1:  inc ecx
    cmp ecx,255
    ja .Lar_invalid
    jmp .Lar_char
.Lar_name_end:
    test ecx,ecx
    jz .Lar_invalid
    mov rsi,[r14]
    cmp word ptr [rsi],0x0a2e
    je .Lar_invalid
    cmp ecx,2
    jne 1f
    cmp word ptr [rsi],0x2e2e
    je .Lar_invalid
1:  mov [r14+8],ecx
    cmp ecx,16
    jb 2f
    add ecx,2
    add [rip+ar_strings],ecx
2:  add r14,32
    dec r15d
    jnz .Lar_member

# Explicit index order. No deduplication of common symbol names.
    lea r14,[rip+ar_keys]
    mov dword ptr [rip+ar_index],4
.Lar_symbol:
    mov rax,r13
    sub rax,r12
    cmp rax,4
    je .Lar_last
    cmp rax,13
    jb .Lar_invalid
    cmp word ptr [r12],0x2073          # s SP
    jne .Lar_invalid
    cmp byte ptr [r12+10],32
    jne .Lar_invalid
    cmp dword ptr [rip+ar_syms],AR_SYMBOLS
    jae .Lar_invalid
    add r12,2
    xor edx,edx
    mov ecx,8
1:  movzx eax,byte ptr [r12]
    inc r12
    sub eax,48
    cmp eax,9
    jbe 2f
    sub eax,49
    cmp eax,5
    ja .Lar_invalid
    add eax,10
2:  shl edx,4
    or edx,eax
    dec ecx
    jnz 1b
    cmp edx,[rip+ar_count]
    jae .Lar_invalid
    mov [r14+8],edx
    inc r12
    mov [r14],r12
3:  cmp r12,r13
    jae .Lar_invalid
    movzx eax,byte ptr [r12]
    inc r12
    cmp al,10
    je 4f
    sub al,33
    cmp al,93
    ja .Lar_invalid
    inc ecx
    cmp ecx,4096
    ja .Lar_invalid
    jmp 3b
4:  test ecx,ecx
    jz .Lar_invalid
    mov [r14+12],ecx
    add ecx,5                         # offset and terminating NUL
    add [rip+ar_index],ecx
    inc dword ptr [rip+ar_syms]
    add r14,16
    jmp .Lar_symbol
.Lar_last:
    cmp dword ptr [r12],0x0a646e65    # end LF
    jne .Lar_invalid
    mov eax,[rip+ar_index]
    cmp eax,4
    jne 1f
    mov eax,8                         # LLVM's empty symbol index
1:  inc eax
    and eax,-2
    mov [rip+ar_index],eax
    add eax,68
    mov edx,[rip+ar_strings]
    test edx,edx
    jz 2f
    inc edx
    and edx,-2
    mov [rip+ar_strings],edx
    lea eax,[rax+rdx+60]
2:  mov [rip+ar_start],eax
    mov r15d,eax
    mov r12,[rip+ar_args]
    add r12,24
    mov r13d,[rip+ar_count]
    lea r14,[rip+ar_items]
.Lar_load:
    mov rdi,[r12]
    mov esi,AR_OBJECT
    call .Lpie_load
    cmp rdx,64
    jb .Lar_invalid
    cmp dword ptr [rax],0x464c457f
    jne .Lar_invalid
    cmp word ptr [rax+4],0x0102
    jne .Lar_invalid
    cmp dword ptr [rax+16],0x003e0001
    jne .Lar_invalid
    mov ecx,r15d
    sub ecx,[rip+ar_start]
    mov [r14+12],ecx
    mov [r14+16],rax
    mov [r14+24],edx
    lea r15,[r15+rdx+61]
    and r15,-2
    cmp r15,AR_MAX
    ja .Lpie_mem_bad
    add r12,8
    add r14,32
    dec r13d
    jnz .Lar_load
    mov [rip+ar_size],r15d
    mov edi,r15d
    call .Lpie_reserve
    mov [rip+ar_base],rax
    mov rdi,rax
    mov rax,[rip+ar_magic]
    stosq

# Big-endian index count and file offsets, then NUL-terminated names.
    mov eax,[rip+ar_index]
    mov edx,1
    call .Lar_header
    mov byte ptr [rdi-60],47
    mov eax,[rip+ar_syms]
    bswap eax
    stosd
    lea r13,[rip+ar_items]
    lea r14,[rip+ar_keys]
    mov ecx,[rip+ar_syms]
    test ecx,ecx
    jz .Lar_index_pad
1:  mov eax,[r14+8]
    shl eax,5
    mov eax,[r13+rax+12]
    add eax,[rip+ar_start]
    bswap eax
    stosd
    add r14,16
    dec ecx
    jnz 1b
    lea r14,[rip+ar_keys]
    mov r15d,[rip+ar_syms]
2:  mov ecx,[r14+12]
    mov rsi,[r14]
    rep movsb
    xor eax,eax
    stosb
    add r14,16
    dec r15d
    jnz 2b
.Lar_index_pad:
    mov ecx,[rip+ar_index]
    add ecx,68
    add rcx,[rip+ar_base]
    sub rcx,rdi
    cmp rcx,4
    ja .Lar_invalid
    xor eax,eax
    rep stosb
    mov eax,[rip+ar_strings]
    test eax,eax
    jz .Lar_write_members
    mov edx,2
    call .Lar_header
    mov word ptr [rdi-60],0x2f2f
    lea r14,[rip+ar_items]
    mov r15d,[rip+ar_count]
1:  mov ecx,[r14+8]
    cmp ecx,16
    jb 2f
    mov rsi,[r14]
    rep movsb
    mov ax,0x0a2f
    stosw
2:  add r14,32
    dec r15d
    jnz 1b
    test dil,1
    jz .Lar_write_members
    mov al,10
    stosb
.Lar_write_members:
    mov eax,[rip+ar_start]
    add rax,[rip+ar_base]
    cmp rax,rdi
    jne .Lar_invalid
    xor r12d,r12d                    # offset in the GNU long-name table
    lea r14,[rip+ar_items]
    mov r15d,[rip+ar_count]
.Lar_copy:
    mov eax,[r14+24]
    xor edx,edx
    call .Lar_header
    mov r13,rdi
    sub rdi,60
    mov ecx,[r14+8]
    cmp ecx,16
    jae 1f
    mov rsi,[r14]
    rep movsb
    mov byte ptr [rdi],47
    jmp 2f
1:  mov al,47
    stosb
    mov eax,r12d
    lea r12d,[r12+rcx+2]
    call .Lar_decimal
2:  mov rdi,r13
    mov rsi,[r14+16]
    mov ecx,[r14+24]
    rep movsb
    test dil,1
    jz 3f
    mov al,10
    stosb
3:  add r14,32
    dec r15d
    jnz .Lar_copy
    mov rsi,rdi
    mov rdi,[rip+ar_base]
    sub rsi,rdi
    mov eax,[rip+ar_size]
    cmp rax,rsi
    jne .Lar_invalid
    lea rdx,[rip+ar_hash]
    call mathlib_sha256
    lea rsi,[rip+ar_hash]
    mov rdi,[rip+ar_expected]
    lea r8,[rip+ar_digits]
    mov ecx,32
1:  movzx eax,byte ptr [rsi]
    mov edx,eax
    shr eax,4
    and edx,15
    mov al,[r8+rax]
    cmp al,[rdi]
    jne .Lar_mismatch
    mov al,[r8+rdx]
    cmp al,[rdi+1]
    jne .Lar_mismatch
    add rdi,2
    inc rsi
    dec ecx
    jnz 1b
    mov rdi,[rip+ar_args]
    mov rdi,[rdi+16]
    mov rsi,[rip+ar_base]
    mov edx,[rip+ar_size]
    call .Lpie_write
    xor ebx,ebx
    lea rsi,[rip+ar_ok]
    jmp .Lpie_exit

# RDI header destination. EAX payload bytes. EDX = normal, /, //.
.Lar_header:
    mov r9d,eax
    mov r10d,edx
    mov r11,rdi
    mov ecx,58
    mov al,32
    rep stosb
    mov ax,0x0a60
    stosw
    cmp r10d,2
    je 1f
    mov byte ptr [r11+16],48
    mov byte ptr [r11+28],48
    mov byte ptr [r11+34],48
    mov byte ptr [r11+40],48
    test r10d,r10d
    jnz 1f
    mov dword ptr [r11+40],0x20343436
1:  lea rdi,[r11+48]
    mov eax,r9d
    call .Lar_decimal
    lea rdi,[r11+60]
    ret

.Lar_decimal:
    xor ecx,ecx
    mov r8d,10
1:  xor edx,edx
    div r8d
    add edx,48
    push rdx
    inc ecx
    test eax,eax
    jnz 1b
2:  pop rax
    stosb
    dec ecx
    jnz 2b
    ret

.Lpie_usage:
    mov ebx,2
    lea rsi,[rip+ar_usage]
    jmp .Lpie_exit
.Lpie_open_bad:
    lea rsi,[rip+ar_input]
    jmp .Lar_error
.Lpie_out_bad:
    lea rsi,[rip+ar_output]
    jmp .Lar_error
.Lpie_mem_bad:
    lea rsi,[rip+ar_mem]
    jmp .Lar_error
.Lar_mismatch:
    lea rsi,[rip+ar_diff]
    jmp .Lar_error
.Lar_invalid:
    lea rsi,[rip+ar_bad]
.Lar_error:
    mov ebx,1
    jmp .Lpie_exit
.ifndef WIN64
.section .note.GNU-stack,"",@progbits
.endif
