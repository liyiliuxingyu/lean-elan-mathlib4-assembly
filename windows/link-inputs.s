# SPDX-License-Identifier: Apache-2.0
# Assemble one complete, pinned Windows link input. The caller verifies both
# source and result SHA-256. No file or process operations in this module.
# Private SysV ABI: RDI source, RSI length, RDX output, RCX exact output length.
# Returns the exact size or zero. Single-threaded, like the image assembler.
.intel_syntax noprefix
.ifndef RELOC_LIBRARY
.equ LEANASM_COFF,1
.include "lean4/amd64-encode.inc"
.include "lean4/image-build.inc"
.endif

.equ DI_MS,1
.equ DI_GNU,2
.equ DI_UNIT,3
.equ DI_MEMBERS,4096
.equ DI_SYMS,16384
.equ DI_STRINGS,2097152
.equ DI_LONG,65536
.equ DI_BUCKETS,32768

.ifdef LEANASM_COFF
.section .rdata,"dr"
.else
.section .rodata
.endif
di_ar:       .ascii "!<arch>\n"
di_member:   .ascii "                0           0     0     644               \140\n"
di_index:    .ascii "/               0           0     0     0                 \140\n"
di_longhdr:  .ascii "//                                                        \140\n"
.if (di_index-di_member)!=60 || (di_longhdr-di_index)!=60 || (.-di_longhdr)!=60
    .error "archive headers must occupy 60 bytes"
.endif
di_imp:      .ascii "__imp_"
di_digits:
.set _di_i,0
.rept 256
    .if (_di_i>=48) && (_di_i<=57)
        .byte _di_i-48
    .elseif (_di_i>=97) && (_di_i<=102)
        .byte _di_i-87
    .else
        .byte 255
    .endif
    .set _di_i,_di_i+1
.endr

.bss
.balign 16
.ifdef RELOC_LIBRARY
di_review: .skip 96*1024*1024
.else
lean_asm_error_line: .skip 8
.endif
di_frame:     .skip 8
di_base:      .skip 8
di_body:      .skip 8
di_raw:       .skip 8
di_limit:     .skip 8
di_names:     .skip 4
di_count:     .skip 4
di_nsyms:     .skip 4
di_longs:     .skip 4
di_format:    .skip 4
di_is_data:   .skip 4
di_last_length:.skip 4
di_members:   .skip DI_MEMBERS*4
di_lengths:   .skip DI_MEMBERS*4
di_offsets:   .skip DI_MEMBERS*4
di_sym:       .skip DI_SYMS*16       # name pointer, length, 1-based member
di_table:     .skip DI_BUCKETS*4
di_strings:   .skip DI_STRINGS
di_long:      .skip DI_LONG
di_order:     .skip DI_SYMS*8
di_temp:      .skip DI_SYMS*8
di_import:    .skip 1024

.text
.globl lean_build_dependency
lean_build_dependency:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp,8
    mov [rip+di_frame],rsp
    test rdi,rdi
    jz .Ldi_bad
    test rdx,rdx
    jz .Ldi_bad
    cmp rsi,128*1024*1024
    ja .Ldi_bad
    cmp rsi,28
    jb .Ldi_bad
    cmp rcx,64*1024*1024
    ja .Ldi_bad
    cmp ecx,20
    jb .Ldi_bad
    mov r12,rdi
    lea r13,[rdi+rsi]
    mov [rip+di_base],rdx
    lea r15,[rdx+rcx]
    xor eax,eax
    mov [rip+di_names],rax
    mov [rip+di_nsyms],rax
    lea rdi,[rip+di_table]
    mov ecx,DI_BUCKETS/2
    rep stosq
    movabs rax,0x7972617262696c2e    # .library TYPE first-header-offset
    cmp [r12],rax
    jne .Ldi_bad
    cmp byte ptr [r12+8],32
    jne .Ldi_bad
    cmp byte ptr [r12+13],32
    jne .Ldi_bad
    mov eax,[r12+9]
    mov ecx,DI_MS
    cmp eax,0x46464f43                # COFF with two linker members
    je 1f
    inc ecx
    cmp eax,0x20554e47                # GNU with a single linker member
    je 1f
    inc ecx
    cmp eax,0x54494e55                # UNIT, a standalone object
    jne .Ldi_bad
1:  mov [rip+di_format],ecx
    lea rsi,[r12+14]
    call .Ldi_u32
    cmp byte ptr [rsi],10
    jne .Ldi_bad
    lea r12,[rsi+1]
    mov r14,[rip+di_base]
    cmp dword ptr [rip+di_format],DI_UNIT
    jne 2f
    test eax,eax
    jnz .Ldi_bad
    jmp 3f
2:  cmp eax,72
    jb .Ldi_bad
    add r14,rax
    cmp r14,r15
    jae .Ldi_bad
3:  mov [rip+di_body],r14

.Ldi_next:
    mov rax,r13
    sub rax,r12
    jb .Ldi_bad
    cmp rax,5
    je .Ldi_end
    cmp rax,36
    jb .Ldi_bad
    movabs rax,0x207265626d656d2e    # .member raw-size source-size name
    cmp [r12],rax
    jne .Ldi_bad
    cmp byte ptr [r12+16],32
    jne .Ldi_bad
    cmp byte ptr [r12+25],32
    jne .Ldi_bad
    lea rsi,[r12+8]
    call .Ldi_u32
    cmp eax,20
    jb .Ldi_bad
    mov ebx,eax
    inc rsi
    call .Ldi_u32
    cmp eax,13
    jb .Ldi_bad
    mov ebp,eax
    lea rsi,[r12+26]
    mov r12,rsi
1:  cmp r12,r13
    jae .Ldi_bad
    mov al,[r12]
    inc r12
    cmp al,10
    je 2f
    sub al,33
    cmp al,93
    ja .Ldi_bad
    jmp 1b
2:  mov rcx,r12
    sub rcx,rsi
    dec ecx
    jz .Ldi_bad
    cmp ecx,63
    ja .Ldi_bad
    add rbp,r12
    cmp rbp,r13
    ja .Ldi_bad
    mov eax,[rip+di_count]
    cmp eax,DI_MEMBERS
    jae .Ldi_bad
    cmp dword ptr [rip+di_format],DI_UNIT
    je 3f
    lea rdx,[r14+60]
    cmp rdx,r15
    ja .Ldi_bad
    call .Ldi_member
    add r14,60
    jmp 4f
3:  test eax,eax
    jnz .Ldi_bad
4:  inc dword ptr [rip+di_count]
    lea rax,[r14+rbx]
    cmp rax,r15
    ja .Ldi_bad
    mov [rip+di_raw],r14
    mov [rip+di_limit],rax
    .ifdef RELOC_LIBRARY
    .ifdef PAYLOAD_TEXT
    movabs rax,0x3436646c6569662e    # .field64 COFF
    .else
    movabs rax,0x3436636f6c65722e    # .reloc64 COFF
    .endif
    cmp [r12],rax
    jne .Ldi_import
    cmp ebx,IM_MAX
    ja .Ldi_bad
    .else
    movabs rax,0x34366567616d692e    # .image64 COFF
    cmp [r12],rax
    jne .Ldi_noncode
    .endif
    mov rdi,r12
    mov rsi,rbp
    sub rsi,rdi
    mov rdx,r14
    mov ecx,ebx
    call lean_asm_image_build
    cmp rax,rbx
    jne .Ldi_bad
    cmp dword ptr [rip+im_type],IM_COFF
    jne .Ldi_bad
    .ifdef RELOC_LIBRARY
    # A second pass verifies the exact source, including the relocation
    # owner, original symbol, the width of each field and code boundaries.
    mov rdi,r14
    mov esi,ebx
    lea rdx,[rip+di_review]
    mov ecx,96*1024*1024
    call lean_asm_image_dump
    mov rcx,rbp
    sub rcx,r12
    cmp rax,rcx
    jne .Ldi_bad
    mov rsi,r12
    lea rdi,[rip+di_review]
    repe cmpsb
    jne .Ldi_bad
    .else
    mov dword ptr [rip+di_is_data],0
    jmp .Ldi_coff
.Ldi_noncode:
    movabs rax,0x203436617461642e    # .data64 COFF
    cmp [r12],rax
    jne .Ldi_import
    call .Ldi_data
    mov dword ptr [rip+di_is_data],1
    .endif
.Ldi_coff:
    call .Ldi_exports
.Ldi_finish_member:
    mov r12,rbp
    mov r14,[rip+di_limit]
    cmp dword ptr [rip+di_format],DI_UNIT
    je .Ldi_next
    test bl,1
    jz .Ldi_next
    cmp r14,r15
    jae .Ldi_bad
    mov byte ptr [r14],10
    inc r14
    jmp .Ldi_next
.Ldi_end:
    cmp dword ptr [r12],0x646e652e
    jne .Ldi_bad
    cmp byte ptr [r12+4],10
    jne .Ldi_bad
    cmp dword ptr [rip+di_count],0
    je .Ldi_bad
    cmp r14,r15
    jne .Ldi_bad
    cmp dword ptr [rip+di_format],DI_UNIT
    je 1f
    call .Ldi_directories
1:  mov rax,r15
    sub rax,[rip+di_base]
    jmp .Ldi_leave
.Ldi_bad:
    xor eax,eax
.Ldi_leave:
    mov rsp,[rip+di_frame]
    add rsp,8
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret

# RSI points at a pre-bounded field. Read exactly ECX lowercase hex digits.
.Ldi_u32:
    mov ecx,8
.Ldi_uint:
    lea r8,[rip+di_digits]
    xor eax,eax
1:  movzx edx,byte ptr [rsi]
    inc rsi
    movzx edx,byte ptr [r8+rdx]
    cmp edx,15
    ja .Ldi_bad
    shl eax,4
    or eax,edx
    dec ecx
    jnz 1b
    ret

# EAX member ordinal, RSI name, ECX length. Write only a freshly made
# header. Store its absolute offset and intern the long names in file order.
.Ldi_member:
    mov r10d,eax
    mov r11d,ecx
    mov r9,rsi
    mov rdx,r14
    sub rdx,[rip+di_base]
    lea rax,[rip+di_members]
    mov [rax+r10*4],edx
    lea rax,[rip+di_lengths]
    mov [rax+r10*4],r11d
    lea rsi,[rip+di_member]
    mov rdi,r14
    mov ecx,60
    rep movsb
    cmp r11d,15
    ja .Ldi_long
    mov rsi,r9
    mov rdi,r14
    mov ecx,r11d
    rep movsb
    mov byte ptr [rdi],47
    jmp .Ldi_length
.Ldi_long:
    lea r8,[rip+di_offsets]
    xor edx,edx
1:  cmp edx,r10d
    je .Ldi_add_long
    cmp r11d,[rax+rdx*4]
    jne 2f
    mov edi,[r8+rdx*4]
    lea rcx,[rip+di_long]
    add rdi,rcx
    mov rsi,r9
    mov ecx,r11d
    repe cmpsb
    je 3f
2:  inc edx
    jmp 1b
3:  mov eax,[r8+rdx*4]
    jmp .Ldi_long_ref
.Ldi_add_long:
    mov eax,[rip+di_longs]
    lea ecx,[rax+r11+2]
    cmp ecx,DI_LONG
    ja .Ldi_bad
    lea rdi,[rip+di_long]
    add rdi,rax
    mov rsi,r9
    mov ecx,r11d
    rep movsb
    cmp dword ptr [rip+di_format],DI_GNU
    jne 1f
    mov word ptr [rdi],0x0a2f
    lea edx,[rax+r11+2]
    jmp 2f
1:  mov byte ptr [rdi],0
    lea edx,[rax+r11+1]
2:  mov [rip+di_longs],edx
.Ldi_long_ref:
    mov [r8+r10*4],eax
    mov byte ptr [r14],47
    lea rdi,[r14+1]
    call .Ldi_decimal
.Ldi_length:
    mov eax,ebx
    lea rdi,[r14+48]
.Ldi_decimal:
    # Unsigned decimal, left justified. The field already contains spaces.
    xor r8d,r8d
    mov ecx,10
1:  xor edx,edx
    div ecx
    add edx,48
    push rdx
    inc r8d
    test eax,eax
    jnz 1b
2:  pop rax
    stosb
    dec r8d
    jnz 2b
    ret

# Data-only COFF. Check exact lengths, LF and nibble case on every row.
# The resulting object must pass the non-executable section check below.
.ifndef RELOC_LIBRARY
.Ldi_data:
    cmp dword ptr [r12+8],0x46464f43
    jne .Ldi_bad
    cmp byte ptr [r12+12],10
    jne .Ldi_bad
    lea rsi,[r12+13]
    mov rdi,r14
    lea r8,[rip+di_digits]
1:  mov rcx,[rip+di_limit]
    sub rcx,rdi
    jz 5f
    cmp ecx,32
    jbe 2f
    mov ecx,32
2:  lea rax,[rsi+rcx*2+7]
    cmp rax,rbp
    ja .Ldi_bad
    cmp dword ptr [rsi],0x65682e09    # TAB .hex SPACE
    jne .Ldi_bad
    cmp word ptr [rsi+4],0x2078
    jne .Ldi_bad
    add rsi,6
3:  movzx eax,byte ptr [rsi]
    movzx edx,byte ptr [rsi+1]
    movzx eax,byte ptr [r8+rax]
    movzx edx,byte ptr [r8+rdx]
    shl eax,4
    add eax,edx
    cmp eax,255
    ja .Ldi_bad
    cmp edx,15
    ja .Ldi_bad
    stosb
    add rsi,2
    dec ecx
    jnz 3b
    cmp byte ptr [rsi],10
    jne .Ldi_bad
    inc rsi
    jmp 1b
5:  lea rax,[rsi+6]
    cmp rax,rbp
    jne .Ldi_bad
    cmp dword ptr [rsi],0x6e652e09
    jne .Ldi_bad
    cmp word ptr [rsi+4],0x0a64
    jne .Ldi_bad
    ret

# .import hhhh ffff name TAB dll [TAB export] LF. Build an actual
# IMPORT_OBJECT_HEADER and NUL-terminated names including EXPORTAS aliases.
.endif
.Ldi_import:
    movabs rax,0x2074726f706d692e
    cmp [r12],rax
    jne .Ldi_bad
    cmp dword ptr [rip+di_format],DI_MS
    jne .Ldi_bad
    lea rax,[r12+rbx-2]
    cmp rax,rbp
    jne .Ldi_bad
    cmp ebx,24
    jb .Ldi_bad
    cmp byte ptr [r12+12],32
    jne .Ldi_bad
    cmp byte ptr [r12+17],32
    jne .Ldi_bad
    movabs rax,0x86640000ffff0000
    mov [r14],rax
    mov dword ptr [r14+8],0
    lea eax,[rbx-20]
    mov [r14+12],eax
    lea rsi,[r12+8]
    mov ecx,4
    call .Ldi_uint
    mov [r14+16],ax
    inc rsi
    mov ecx,4
    call .Ldi_uint
    mov [r14+18],ax
    mov r10d,2
    cmp eax,4
    je 1f
    cmp eax,5
    je 1f
    cmp eax,17
    jne .Ldi_bad
    inc r10d
1:  inc rsi
    lea rdi,[r14+20]
    xor r9d,r9d
2:  xor ecx,ecx
3:  cmp rsi,rbp
    jae .Ldi_bad
    lodsb
    cmp al,9
    je 4f
    cmp al,10
    je 4f
    cmp al,33
    jb .Ldi_bad
    cmp al,126
    ja .Ldi_bad
    stosb
    inc ecx
    jmp 3b
4:  test ecx,ecx
    jz .Ldi_bad
    test r9d,r9d
    cmovz r9d,ecx
    mov byte ptr [rdi],0
    inc rdi
    dec r10d
    jz 5f
    cmp al,9
    jne .Ldi_bad
    jmp 2b
5:  cmp al,10
    jne .Ldi_bad
    cmp rsi,rbp
    jne .Ldi_bad
    cmp r9d,1017
    ja .Ldi_bad
    lea rdi,[rip+di_import]
    lea rsi,[rip+di_imp]
    mov ecx,6
    rep movsb
    lea rsi,[r14+20]
    mov ecx,r9d
    rep movsb
    lea rsi,[rip+di_import]
    lea ecx,[r9+6]
    mov [rip+di_last_length],ecx
    call .Ldi_export
    cmp word ptr [r14+18],4
    jne .Ldi_finish_member
    lea rsi,[r14+20]
    mov ecx,[rip+di_last_length]
    sub ecx,6
    call .Ldi_export
    jmp .Ldi_finish_member

# Derive the index from each member in COFF symbol-table order. Regular
# definitions, absolute and common symbols, and weak externals are visible.
.Ldi_exports:
    push r12
    push r13
    push r15
    cmp word ptr [r14],0x8664
    jne .Ldi_bad
    cmp word ptr [r14+16],0
    jne .Ldi_bad
    movzx ecx,word ptr [r14+2]
    test ecx,ecx
    jz .Ldi_bad
    imul eax,ecx,40
    add eax,20
    cmp eax,ebx
    ja .Ldi_bad
    .ifndef RELOC_LIBRARY
    cmp dword ptr [rip+di_is_data],0
    je .Ldi_symbol_table
    lea rsi,[r14+20]
1:  mov edx,[rsi+16]
    test edx,edx
    jz 2f
    test dword ptr [rsi+36],0x20000020
    jnz .Ldi_bad
    cmp dword ptr [rsi+20],0
    je 2f
    add edx,[rsi+20]
    jc .Ldi_bad
    cmp edx,ebx
    ja .Ldi_bad
2:  add rsi,40
    dec ecx
    jnz 1b
.Ldi_symbol_table:
    .endif
    mov r12d,[r14+8]
    cmp r12d,eax
    jb .Ldi_bad
    mov r13d,[r14+12]
    imul r13,r13,18
    add r13,r12
    lea rax,[r13+4]
    cmp rax,rbx
    ja .Ldi_bad
    add r12,r14
    add r13,r14
    mov eax,[r13]
    cmp eax,4
    jb .Ldi_bad
    lea r15,[r13+rax]
    cmp r15,[rip+di_limit]
    jne .Ldi_bad
.Ldi_symbol_loop:
    cmp r12,r13
    je .Ldi_exported
    ja .Ldi_bad
    cmp byte ptr [r12+16],105
    je .Ldi_symbol_name
    cmp byte ptr [r12+16],2
    jne .Ldi_skip_symbol
    movsx edx,word ptr [r12+12]
    cmp edx,-1
    je .Ldi_symbol_name
    movzx ecx,word ptr [r14+2]
    cmp edx,ecx
    ja .Ldi_bad
    test edx,edx
    jnz .Ldi_symbol_name
    cmp dword ptr [r12+8],0
    je .Ldi_skip_symbol
.Ldi_symbol_name:
    mov rsi,r12
    mov ecx,8
    cmp dword ptr [r12],0
    jne 1f
    mov esi,[r12+4]
    cmp esi,4
    jb .Ldi_bad
    add rsi,r13
    mov rcx,r15
    sub rcx,rsi
    jbe .Ldi_bad
1:  xor eax,eax
2:  cmp eax,ecx
    je 3f
    cmp byte ptr [rsi+rax],0
    je 4f
    inc eax
    jmp 2b
3:  cmp rsi,r12
    jne .Ldi_bad
4:  mov ecx,eax
    call .Ldi_export
.Ldi_skip_symbol:
    movzx eax,byte ptr [r12+17]
    inc eax
    imul eax,eax,18
    add r12,rax
    jmp .Ldi_symbol_loop
.Ldi_exported:
    pop r15
    pop r13
    pop r12
    ret

# RSI name, ECX length excluding the terminator. The MS directories take
# the first definition; GNU ar retains repeated symbols. Hash hits are
# confirmed with the full length and bytes before discarding a duplicate.
.Ldi_export:
    test ecx,ecx
    jz .Ldi_bad
    cmp ecx,DI_STRINGS
    jae .Ldi_bad
    cmp dword ptr [rip+di_format],DI_UNIT
    je .Ldi_export_done
    lea r10,[rip+di_sym]
    mov r8d,ecx
    mov r9,rsi
    cmp dword ptr [rip+di_format],DI_MS
    jne .Ldi_insert
    mov eax,0x811c9dc5
1:  xor al,[rsi]
    imul eax,eax,0x01000193
    inc rsi
    dec ecx
    jnz 1b
    lea r11,[rip+di_table]
2:  and eax,DI_BUCKETS-1
    mov edx,[r11+rax*4]
    test edx,edx
    jz 4f
    dec edx
    shl edx,4
    cmp [r10+rdx+8],r8d
    jne 3f
    mov rdi,[r10+rdx]
    mov rsi,r9
    mov ecx,r8d
    repe cmpsb
    je .Ldi_export_done
3:  inc eax
    jmp 2b
4:  mov edx,[rip+di_nsyms]
    inc edx
    mov [r11+rax*4],edx
.Ldi_insert:
    mov edx,[rip+di_nsyms]
    cmp edx,DI_SYMS
    jae .Ldi_bad
    mov eax,[rip+di_names]
    lea ecx,[rax+r8+1]
    cmp ecx,DI_STRINGS
    ja .Ldi_bad
    mov [rip+di_names],ecx
    lea rdi,[rip+di_strings]
    add rdi,rax
    lea r11,[rip+di_order]
    mov ecx,edx
    shl ecx,4
    add r10,rcx
    mov [r11+rdx*8],r10
    mov [r10],rdi
    mov [r10+8],r8d
    mov eax,[rip+di_count]
    mov [r10+12],eax
    mov rsi,r9
    mov ecx,r8d
    rep movsb
    mov byte ptr [rdi],0
    inc dword ptr [rip+di_nsyms]
.Ldi_export_done:
    ret

# Stable bottom-up merge sort of descriptor pointers for the second COFF
# linker member. Compare unsigned bytes, with shorter prefixes first.
.Ldi_sort:
    lea r14,[rip+di_order]
    lea r13,[rip+di_temp]
    mov r12d,[rip+di_nsyms]
    mov ebx,1
.Ldi_pass:
    cmp ebx,r12d
    jae .Ldi_sorted
    mov rdi,r13
    xor r8d,r8d
.Ldi_pair:
    lea r10d,[r8+rbx]
    cmp r10d,r12d
    cmova r10d,r12d
    mov r9d,r10d
    lea r11d,[r10+rbx]
    cmp r11d,r12d
    cmova r11d,r12d
.Ldi_merge:
    cmp r8d,r10d
    jae .Ldi_right_tail
    cmp r9d,r11d
    jae .Ldi_left
    mov rsi,[r14+r8*8]
    mov rdx,[r14+r9*8]
    mov rsi,[rsi]
    mov rdx,[rdx]
    xor eax,eax
1:  mov cl,[rsi+rax]
    cmp cl,[rdx+rax]
    jb .Ldi_left
    ja .Ldi_right
    inc eax
    test cl,cl
    jnz 1b
.Ldi_left:
    mov rax,[r14+r8*8]
    stosq
    inc r8d
    jmp .Ldi_merge
.Ldi_right_tail:
    cmp r9d,r11d
    jae .Ldi_pair_done
.Ldi_right:
    mov rax,[r14+r9*8]
    stosq
    inc r9d
    jmp .Ldi_merge
.Ldi_pair_done:
    mov r8d,r11d
    cmp r8d,r12d
    jb .Ldi_pair
    xchg r14,r13
    add ebx,ebx
    jmp .Ldi_pass
.Ldi_sorted:
    ret

# Compute the entire directory size before writing anything. The prologue
# must end exactly at the first actual member. R15 is the file limit.
.Ldi_directories:
    mov ebx,[rip+di_nsyms]
    mov ecx,[rip+di_names]
    lea r12d,[rcx+rbx*4+4]
    xor r13d,r13d
    lea eax,[r12+69]                  # magic + first header + aligned payload
    and eax,-2
    cmp dword ptr [rip+di_format],DI_MS
    jne 1f
    inc r12d
    and r12d,-2
    mov edx,[rip+di_count]
    lea r13d,[rcx+rbx*2+9]
    lea r13d,[r13+rdx*4]
    and r13d,-2
    lea eax,[rax+r13+60]
1:  mov edx,[rip+di_longs]
    test edx,edx
    jz 2f
    lea eax,[rax+rdx+61]
    and eax,-2
2:  mov rdi,[rip+di_base]
    add rax,rdi
    cmp rax,[rip+di_body]
    jne .Ldi_bad
    mov rax,[rip+di_ar]
    stosq
    mov eax,r12d
    call .Ldi_index_header
    mov eax,ebx
    bswap eax
    stosd
    lea r8,[rip+di_members]
    lea r9,[rip+di_sym]
    mov ecx,ebx
    test ecx,ecx
    jz 4f
3:  mov eax,[r9+12]
    mov eax,[r8+rax*4-4]
    bswap eax
    stosd
    add r9,16
    dec ecx
    jnz 3b
4:  lea rsi,[rip+di_strings]
    mov ecx,[rip+di_names]
    rep movsb
    mov rdx,rdi
    sub rdx,[rip+di_base]
    mov al,10
    test r13d,r13d
    jz 5f
    xor eax,eax
5:  test dl,1
    jz 6f
    stosb
6:  test r13d,r13d
    jz .Ldi_long_table
    mov eax,r13d
    call .Ldi_index_header
    mov eax,[rip+di_count]
    stosd
    mov ecx,eax
    lea rsi,[rip+di_members]
    rep movsd
    mov eax,ebx
    stosd
    push rdi
    call .Ldi_sort
    pop rdi
    xor edx,edx
1:  cmp edx,r12d
    jae 2f
    mov rax,[r14+rdx*8]
    mov ax,[rax+12]
    stosw
    inc edx
    jmp 1b
2:  xor edx,edx
3:  cmp edx,r12d
    jae 4f
    mov rax,[r14+rdx*8]
    mov rsi,[rax]
    mov ecx,[rax+8]
    inc ecx
    rep movsb
    inc edx
    jmp 3b
4:  mov rax,rdi
    sub rax,[rip+di_base]
    test al,1
    jz .Ldi_long_table
    xor eax,eax
    stosb
.Ldi_long_table:
    mov ebx,[rip+di_longs]
    test ebx,ebx
    jz 2f
    lea eax,[rbx+1]
    and eax,-2
    lea rsi,[rip+di_longhdr]
    call .Ldi_header
    lea rsi,[rip+di_long]
    mov ecx,ebx
    rep movsb
    test bl,1
    jz 2f
    mov al,10
    stosb
2:  cmp rdi,[rip+di_body]
    jne .Ldi_bad
    ret
.Ldi_index_header:
    lea rsi,[rip+di_index]
.Ldi_header:
    mov ecx,60
    rep movsb
    push rdi
    sub rdi,12
    call .Ldi_decimal
    pop rdi
    ret
