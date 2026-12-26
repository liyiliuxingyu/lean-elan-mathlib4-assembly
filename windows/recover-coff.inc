# SPDX-License-Identifier: Apache-2.0
# Standard COFF, section creation order, COMDATs, symbol and relocation tables.
# R12D = one-based section, R13 = header, R14..R15 = data, RBP = next relocation.
.section .rdata,"dr"
rc_def:      .asciz "\t.def "
rc_local:    .asciz "; .scl 3; .type 32; .endef\n"
rc_external: .asciz "; .scl 2; .type 32; .endef\n"
rc_section:  .asciz "\t.section "
rc_textf:    .asciz ",\"xr\""
rc_readf:    .asciz ",\"dr\""
rc_writef:   .asciz ",\"dw\""
rc_bssf:     .asciz ",\"bw\""
rc_only:     .asciz ",one_only,"
rc_any:      .asciz ",discard,"
rc_anon:     .asciz "\n\t.linkonce discard"
rc_assoc:    .asciz ",associative,"
rc_global:   .asciz "\t.globl "
rc_align:    .asciz "\t.p2align "
rc_sig:      .asciz "\t.addrsig\n"
rc_sig_sym:  .asciz "\t.addrsig_sym "

.text
.Lrc_header:
    mov rsi,[rip+rc_data]
    cmp word ptr [rsi],0x8664
    jne .Lrc_bad
    cmp dword ptr [rsi+16],0
    jne .Lrc_bad
    movzx eax,word ptr [rsi+2]
    cmp eax,4
    jb .Lrc_bad
    cmp eax,32767
    ja .Lrc_bad
    mov [rip+rc_nsec],eax
    imul eax,eax,40
    add eax,20
    mov edx,[rsi+8]
    cmp edx,eax
    jb .Lrc_bad
    lea rax,[rsi+rdx]
    mov [rip+rc_symbols],rax
    mov eax,[rsi+12]
    mov [rip+rc_nsymbol],eax
    imul rax,rax,18
    add rax,rdx
    lea rcx,[rax+4]
    cmp rcx,[rip+rc_size]
    ja .Lrc_bad
    add rsi,rax
    mov [rip+rc_table],rsi
    mov edx,[rsi]
    cmp edx,4
    jb .Lrc_bad
    add rax,rdx
    cmp rax,[rip+rc_size]
    jne .Lrc_bad
    ret

# Validate a symbol's name once. Values are zero, so an inline eight-byte
# name is terminated by the value field. String-table offsets include its size.
.Lrc_sym_name:
    mov rsi,rax
    cmp dword ptr [rsi],0
    jne .Lrc_ret
    mov eax,[rsi+4]
.Lrc_lookup:
    cmp eax,4
    jb .Lrc_bad
    mov rsi,[rip+rc_table]
    cmp eax,[rsi]
    jae .Lrc_bad
    add rsi,rax
    ret
.Lrc_id:
    cmp byte ptr [rsi],0
    je .Lrc_bad
    xor ecx,ecx
1:  movzx eax,byte ptr [rsi+rcx]
    test al,al
    jz .Lrc_ret
    cmp al,45
    jne 2f
    lea rdx,[rip+rc_file]
    cmp rsi,rdx
    jne .Lrc_bad
    jmp 3f
2:  cmp al,46
    je 3f
    cmp al,36
    je 3f
    cmp al,95
    je 3f
    cmp al,48
    jb .Lrc_bad
    cmp al,57
    jbe 3f
    or al,32
    cmp al,97
    jb .Lrc_bad
    cmp al,122
    ja .Lrc_bad
3:  inc ecx
    cmp ecx,65536
    ja .Lrc_bad
    jmp 1b

.Lrc_symbols:
    xor ebx,ebx
    xor r15d,r15d
    mov r13,[rip+rc_symbols]
.Lrc_each_symbol:
    cmp ebx,[rip+rc_nsymbol]
    jae .Lrc_symbols_end
    movzx r14d,byte ptr [r13+17]
    inc r14d
    lea eax,[rbx+r14]
    cmp eax,[rip+rc_nsymbol]
    ja .Lrc_bad
    cmp dword ptr [r13+8],0
    jne .Lrc_bad
    movzx r12d,word ptr [r13+12]
    cmp r12d,65534
    je .Lrc_filename
    cmp r12d,65535
    je .Lrc_absolute
    cmp r12d,[rip+rc_nsec]
    ja .Lrc_bad
    mov rax,r13
    call .Lrc_sym_name
    call .Lrc_id
    mov rdx,[rip+rc_names]
    mov byte ptr [rdx+rbx],1
    cmp r14d,1
    je .Lrc_defined
    cmp r14d,2
    jne .Lrc_bad
    test r12d,r12d
    jz .Lrc_bad
    cmp byte ptr [r13+16],3
    jne .Lrc_bad
    lea rax,[rip+rc_aux]
    cmp qword ptr [rax+r12*8],0
    jne .Lrc_bad
    lea rdx,[r13+18]
    mov [rax+r12*8],rdx
    lea rax,[rip+rc_order]
    mov [rax+r15*4],r12d
    inc r15d
    jmp .Lrc_advance
.Lrc_defined:
    movzx eax,byte ptr [r13+16]
    sub eax,2
    cmp eax,1
    ja .Lrc_bad
    test word ptr [r13+14],0xffdf
    jnz .Lrc_bad
    test r12d,r12d
    jz .Lrc_advance
    lea rax,[rip+rc_key]
    cmp qword ptr [rax+r12*8],0
    jne .Lrc_bad
    mov [rax+r12*8],r13
    jmp .Lrc_advance
.Lrc_filename:
    cmp byte ptr [r13+16],103
    jne .Lrc_bad
    cmp r14d,1
    je .Lrc_bad
    cmp byte ptr [rip+rc_file],0
    jne .Lrc_bad
    lea rsi,[r13+18]
    lea rdi,[rip+rc_file]
    lea eax,[r14-1]
    imul ecx,eax,18
    rep movsb
    lea rsi,[rip+rc_file]
    call .Lrc_id
    jmp .Lrc_advance
.Lrc_absolute:
    movabs rax,0x30302e7461656640       # @feat.00
    cmp [r13],rax
    jne .Lrc_bad
    cmp r14d,1
    jne .Lrc_bad
    inc dword ptr [rip+rc_feat]
.Lrc_advance:
    add ebx,r14d
    imul eax,r14d,18
    add r13,rax
    jmp .Lrc_each_symbol
.Lrc_symbols_end:
    cmp r15d,[rip+rc_nsec]
    jne .Lrc_bad
    cmp dword ptr [rip+rc_feat],1
    jne .Lrc_bad
    cmp byte ptr [rip+rc_file],0
    je .Lrc_bad
    ret

# EAX = symbol index. Section symbols are referenced by local aliases, never
# by the raw section name, since associative sections can have identical names.
.Lrc_ref:
    cmp eax,[rip+rc_nsymbol]
    jae .Lrc_bad
    mov rdx,[rip+rc_names]
    cmp byte ptr [rdx+rax],1
    jne .Lrc_bad
    imul rax,rax,18
    add rax,[rip+rc_symbols]
    cmp byte ptr [rax+17],0
    je .Lrc_name_out
    movzx ecx,word ptr [rax+12]
    rcput rc_sec
    mov eax,ecx
    jmp .Lrc_number
.Lrc_key_out:
    mov eax,r12d
.Lrc_key_by_id:
    cmp eax,[rip+rc_nsec]
    ja .Lrc_bad
    lea rdx,[rip+rc_key]
    mov rax,[rdx+rax*8]
    test rax,rax
    jz .Lrc_bad
.Lrc_name_out:
    call .Lrc_sym_name
    jmp .Lrc_text

.Lrc_section:
    imul eax,r12d,40
    mov r13,[rip+rc_data]
    lea r13,[r13+rax-20]
    cmp qword ptr [r13+8],0
    jne .Lrc_bad
    cmp dword ptr [r13+28],0
    jne .Lrc_bad
    cmp word ptr [r13+34],0
    jne .Lrc_bad
    mov eax,[r13+16]
    cmp eax,RC_LIMIT
    ja .Lrc_bad
    mov edx,[r13+20]
    test edx,edx
    jnz 1f
    test eax,eax
    jz 1f
    test dword ptr [r13+36],0x80
    jz .Lrc_bad
1:  mov r14,[rip+rc_data]
    add r14,rdx
    lea r15,[r14+rax]
    cmp r15,[rip+rc_symbols]
    ja .Lrc_bad
    mov ebp,[r13+24]
    add rbp,[rip+rc_data]
    movzx eax,word ptr [r13+32]
    imul eax,eax,10
    add rax,rbp
    cmp rax,[rip+rc_symbols]
    ja .Lrc_bad
    mov [rip+rc_endrel],rax
    cmp r12d,3
    ja .Lrc_nondflt
    cmp r14,r15
    jne .Lrc_bad
    cmp rax,rbp
    jne .Lrc_bad
    ret
.Lrc_nondflt:
    cmp dword ptr [r13+36],0x100800
    je .Lrc_addrsig
    rcput rc_newline
    lea rax,[rip+rc_key]
    mov rbx,[rax+r12*8]
    test rbx,rbx
    jz .Lrc_make_section
    cmp word ptr [rbx+14],32
    jne .Lrc_make_section
    rcput rc_def
    call .Lrc_key_out
    lea rsi,[rip+rc_local]
    cmp byte ptr [rbx+16],3
    je 1f
    lea rsi,[rip+rc_external]
1:  call .Lrc_text
.Lrc_make_section:
    rcput rc_section
    mov rsi,r13
    cmp byte ptr [rsi],47
    jne .Lrc_short_section
    xor eax,eax
    mov ecx,1
1:  movzx edx,byte ptr [r13+rcx]
    test edx,edx
    jz 2f
    sub edx,48
    cmp edx,9
    ja .Lrc_bad
    imul eax,eax,10
    add eax,edx
    inc ecx
    jmp 1b
2:  call .Lrc_lookup
.Lrc_short_section:
    call .Lrc_id
    call .Lrc_text
    mov eax,[r13+36]
    lea rsi,[rip+rc_textf]
    test eax,0x20
    jnz 1f
    lea rsi,[rip+rc_bssf]
    test eax,0x80
    jnz 1f
    lea rsi,[rip+rc_writef]
    test eax,eax
    js 1f
    lea rsi,[rip+rc_readf]
1:  call .Lrc_text
    lea rax,[rip+rc_aux]
    mov rdx,[rax+r12*8]
    movzx eax,byte ptr [rdx+14]
    test eax,eax
    jz .Lrc_decorate
    cmp eax,5
    je .Lrc_associate
    cmp eax,2
    je .Lrc_discard
    cmp eax,1
    jne .Lrc_bad
    rcput rc_only
    call .Lrc_key_out
    jmp .Lrc_decorate
.Lrc_discard:
    test rbx,rbx
    jz 1f
    rcput rc_any
    call .Lrc_key_out
    jmp .Lrc_decorate
1:  rcput rc_anon
    jmp .Lrc_decorate
.Lrc_associate:
    rcput rc_assoc
    movzx eax,word ptr [rdx+12]
    call .Lrc_key_by_id
.Lrc_decorate:
    rcput rc_newline
    test rbx,rbx
    jz 1f
    cmp byte ptr [rbx+16],2
    jne 1f
    rcput rc_global
    call .Lrc_key_out
    rcput rc_newline
1:  rcput rc_align
    mov eax,[r13+36]
    shr eax,20
    and eax,15
    dec eax
    cmp eax,4
    ja .Lrc_bad
    call .Lrc_number
    rcput rc_newline
    rcput rc_sec
    mov eax,r12d
    call .Lrc_number
    rcput rc_colon
    test rbx,rbx
    jz 2f
    call .Lrc_key_out
    rcput rc_colon
2:  xor ebx,ebx
    test dword ptr [r13+36],0x20
    jnz .Lrc_code
    test dword ptr [r13+36],0x80
    jz .Lrc_data
    cmp rbp,[rip+rc_endrel]
    jne .Lrc_bad
    rcput rc_zero
    mov eax,[r13+16]
    call .Lrc_number
    rcput rc_newline
    ret

# Unsigned LEB128 indices in .llvm_addrsig.
.Lrc_addrsig:
    cmp rbp,[rip+rc_endrel]
    jne .Lrc_bad
    rcput rc_sig
1:  cmp r14,r15
    jae .Lrc_ret
    xor ebx,ebx
    xor ecx,ecx
2:  cmp r14,r15
    jae .Lrc_bad
    cmp ecx,28
    ja .Lrc_bad
    movzx eax,byte ptr [r14]
    inc r14
    mov edx,eax
    and eax,127
    cmp ecx,28
    jne 3f
    cmp eax,15
    ja .Lrc_bad
3:  shl eax,cl
    or ebx,eax
    add ecx,7
    test edx,128
    jnz 2b
    rcput rc_sig_sym
    mov eax,ebx
    call .Lrc_ref
    rcput rc_newline
    jmp 1b

# Literal bytes belong only to data sections, including Windows unwind records.
# Restore pointer, RVA and relative expressions using the COFF relocation table.
.Lrc_data:
    cmp ebx,[r13+16]
    jae .Lrc_end_data
    mov r10d,[r13+16]
    cmp rbp,[rip+rc_endrel]
    jae .Lrc_literals
    mov r10d,[rbp]
    cmp r10d,[r13+16]
    jae .Lrc_bad
    cmp ebx,r10d
    ja .Lrc_bad
    jb .Lrc_literals
    mov eax,[r13+16]
    sub eax,ebx
    cmp eax,4
    jb .Lrc_bad
    cmp word ptr [rbp+8],1
    je .Lrc_addr64
    cmp word ptr [rbp+8],3
    je .Lrc_addr32nb
    cmp word ptr [rbp+8],4
    jne .Lrc_bad
    rcput rc_long
    mov eax,[rbp+4]
    call .Lrc_ref
    movsxd rax,dword ptr [r14+rbx]
    sub rax,4
    call .Lrc_delta
    rcput rc_minus
    add ebx,4
    jmp .Lrc_advance_data
.Lrc_addr64:
    cmp eax,8
    jb .Lrc_bad
    rcput rc_quad
    mov eax,[rbp+4]
    call .Lrc_ref
    mov rax,[r14+rbx]
    call .Lrc_delta
    add ebx,8
    jmp .Lrc_advance_data
.Lrc_addr32nb:
    rcput rc_rva
    mov eax,[rbp+4]
    call .Lrc_ref
    movsxd rax,dword ptr [r14+rbx]
    call .Lrc_delta
    add ebx,4
.Lrc_advance_data:
    add rbp,10
    rcput rc_newline
    jmp .Lrc_data
.Lrc_literals:
    lea eax,[rbx+16]
    cmp r10d,eax
    cmova r10d,eax
    rcput rc_byte
    lea rdx,[rip+rc_chars]
1:  movzx eax,byte ptr [r14+rbx]
    mov ecx,eax
    shr eax,4
    and ecx,15
    lea r8,[rdi+6]
    cmp r8,[rip+rc_limit]
    ja .Lrc_full
    mov word ptr [rdi],0x7830
    mov al,[rdx+rax]
    mov ah,[rdx+rcx]
    mov [rdi+2],ax
    add rdi,4
    inc ebx
    cmp ebx,r10d
    jae 2f
    mov word ptr [rdi],0x202c
    add rdi,2
    jmp 1b
2:  rcput rc_newline
    jmp .Lrc_data
.Lrc_end_data:
    cmp rbp,[rip+rc_endrel]
    jne .Lrc_bad
    ret
