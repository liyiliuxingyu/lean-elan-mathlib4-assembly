/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* Raw RFC 1951 stream decoder for gzip release archives. */
.intel_syntax noprefix

/* Each Huffman table stores the count at each bit length, followed by
 * symbols in canonical order. All entries are 16 bits. */
.equ LITERAL_TABLE, 0
.equ DISTANCE_TABLE, 608
.equ LENGTH_TABLE, 704
.equ CODE_LENGTHS, 776
.equ SORT_OFFSETS, 1096
.equ LAST_BLOCK, 1128
.equ LITERAL_COUNT, 1132
.equ DISTANCE_COUNT, 1136
.equ CODE_COUNT, 1140
.equ LENGTH_INDEX, 1144
.equ COPY_LENGTH, 1148
.equ COPY_DISTANCE, 1152
.equ FRAME_SIZE, 1160

.text
.globl elan_inflate
.type elan_inflate,@function
/* (input, end, output context) -> first byte after stream, or -errno.
 * The context holds base, used, capacity and this member's output start.
 * r12 is the next unread byte; r15 holds ebx pending low-order bits.
 * Reading only when needed means that r12 never advances into a trailer. */
elan_inflate:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp, FRAME_SIZE
    mov rbp, rsp
    mov r12, rdi
    mov r13, rsi
    mov r14, rdx
    xor ebx, ebx
    xor r15d, r15d
.Lblock:
    mov edi, 1
    call .Lbits
    mov [rbp+LAST_BLOCK], eax
    mov edi, 2
    call .Lbits
    test eax, eax
    jz .Lstored
    cmp eax, 1
    je .Lfixed
    cmp eax, 2
    jne .Linvalid

    mov edi, 5
    call .Lbits
    add eax, 257
    cmp eax, 286
    ja .Linvalid
    mov [rbp+LITERAL_COUNT], eax
    call .Lbits
    inc eax
    mov [rbp+DISTANCE_COUNT], eax
    mov edi, 4
    call .Lbits
    add eax, 4
    mov [rbp+CODE_COUNT], eax

    lea rsi, [rbp+CODE_LENGTHS]
    mov qword ptr [rsi], 0
    mov qword ptr [rsi+8], 0
    mov dword ptr [rsi+16], 0
    lea r9, [rip+.Lorder]
    xor r8d, r8d
    mov edi, 3
.Lalphabet:
    call .Lbits
    movzx edx, byte ptr [r9+r8]
    mov [rsi+rdx], al
    inc r8d
    cmp r8d, [rbp+CODE_COUNT]
    jb .Lalphabet
    lea rdi, [rbp+LENGTH_TABLE]
    mov ecx, 19
    xor edx, edx                       /* complete alphabet required */
    call .Lbuild

    mov dword ptr [rbp+LENGTH_INDEX], 0
.Lread_lengths:
    lea rsi, [rbp+LENGTH_TABLE]
    call .Lsymbol
    mov r8d, [rbp+LENGTH_INDEX]
    lea rsi, [rbp+CODE_LENGTHS]
    cmp eax, 16
    jb .Lsingle_length
    jne .Lzero_run
    test r8d, r8d
    jz .Linvalid
    movzx r10d, byte ptr [rsi+r8-1]
    mov edi, 2
    call .Lbits
    add eax, 3
    jmp .Lrepeat
.Lzero_run:
    xor r10d, r10d
    cmp eax, 17
    jne .Llong_zero
    mov edi, 3
    call .Lbits
    add eax, 3
    jmp .Lrepeat
.Llong_zero:
    mov edi, 7
    call .Lbits
    add eax, 11
.Lrepeat:
    mov ecx, eax
    mov eax, r10d
    jmp .Lput_lengths
.Lsingle_length:
    mov ecx, 1
.Lput_lengths:
    lea rdi, [rsi+r8]
    add r8d, ecx
    mov edx, [rbp+LITERAL_COUNT]
    add edx, [rbp+DISTANCE_COUNT]
    cmp r8d, edx
    ja .Linvalid
    rep stosb
    mov [rbp+LENGTH_INDEX], r8d
    cmp r8d, edx
    jb .Lread_lengths
    cmp byte ptr [rbp+CODE_LENGTHS+256], 0
    je .Linvalid                       /* a block must have an end code */
    jmp .Lmake_tables

.Lfixed:
    lea rdi, [rbp+CODE_LENGTHS]
    mov ecx, 144
    mov al, 8
    rep stosb
    mov ecx, 112
    mov al, 9
    rep stosb
    mov ecx, 24
    mov al, 7
    rep stosb
    mov ecx, 8
    mov al, 8
    rep stosb
    mov ecx, 32
    mov al, 5
    rep stosb
    mov dword ptr [rbp+LITERAL_COUNT], 288
    mov dword ptr [rbp+DISTANCE_COUNT], 32
.Lmake_tables:
    lea rsi, [rbp+CODE_LENGTHS]
    lea rdi, [rbp+LITERAL_TABLE]
    mov ecx, [rbp+LITERAL_COUNT]
    mov edx, 1
    call .Lbuild
    mov esi, [rbp+LITERAL_COUNT]
    lea rsi, [rbp+CODE_LENGTHS+rsi]
    lea rdi, [rbp+DISTANCE_TABLE]
    mov ecx, [rbp+DISTANCE_COUNT]
    mov edx, 2
    call .Lbuild
.Ldata:
    lea rsi, [rbp+LITERAL_TABLE]
    call .Lsymbol
    cmp eax, 256
    jb .Lliteral
    je .Lblock_done
    sub eax, 257
    cmp eax, 28
    ja .Linvalid
    lea rdx, [rip+.Llength_base]
    movzx r8d, word ptr [rdx+rax*2]
    lea rdx, [rip+.Llength_extra]
    movzx edi, byte ptr [rdx+rax]
    call .Lbits
    add eax, r8d
    mov [rbp+COPY_LENGTH], eax

    lea rsi, [rbp+DISTANCE_TABLE]
    call .Lsymbol
    cmp eax, 29
    ja .Linvalid
    lea rdx, [rip+.Ldistance_base]
    movzx r8d, word ptr [rdx+rax*2]
    lea rdx, [rip+.Ldistance_extra]
    movzx edi, byte ptr [rdx+rax]
    call .Lbits
    add eax, r8d
    mov [rbp+COPY_DISTANCE], eax
    mov rdx, [r14+8]
    sub rdx, [r14+24]
    jc .Linvalid
    cmp rax, rdx
    ja .Linvalid                       /* references stay within this member */
    mov esi, [rbp+COPY_LENGTH]
    call .Lspace
    mov ecx, [rbp+COPY_LENGTH]
    mov esi, [rbp+COPY_DISTANCE]
    mov rdi, [r14]
    add rdi, [r14+8]
    neg rsi
    add rsi, rdi
    add [r14+8], rcx
    rep movsb                          /* forward copies expand overlaps */
    jmp .Ldata

.Lliteral:
    mov [rbp+COPY_LENGTH], eax
    mov esi, 1
    call .Lspace
    mov rdi, [r14]
    mov rcx, [r14+8]
    mov eax, [rbp+COPY_LENGTH]
    mov [rdi+rcx], al
    inc qword ptr [r14+8]
    jmp .Ldata

.Lstored:
    xor ebx, ebx                       /* skip the rest of the header byte */
    xor r15d, r15d
    mov rdx, r13
    sub rdx, r12
    cmp rdx, 4
    jb .Linvalid
    movzx esi, word ptr [r12]
    movzx eax, word ptr [r12+2]
    xor eax, esi
    cmp eax, 65535
    jne .Linvalid
    sub rdx, 4
    cmp rsi, rdx
    ja .Linvalid
    mov [rbp+COPY_LENGTH], esi
    call .Lspace
    mov ecx, [rbp+COPY_LENGTH]
    lea rsi, [r12+4]
    lea r12, [rsi+rcx]
    mov rdi, [r14]
    add rdi, [r14+8]
    add [r14+8], rcx
    rep movsb
.Lblock_done:
    cmp dword ptr [rbp+LAST_BLOCK], 0
    je .Lblock
    mov rax, r12
    jmp .Lreturn
.Linvalid:
    mov rax, -22
.Lreturn:
    lea rsp, [rbp+FRAME_SIZE]
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret

/* Require esi bytes of additional capacity. Most writes already fit. */
.Lspace:
    mov rax, [r14+16]
    sub rax, [r14+8]
    cmp rax, rsi
    jae .Lfits
    mov rdi, r14
    sub rsp, 8
    call elan_inflate_reserve
    add rsp, 8
    test rax, rax
    js .Lreturn
.Lfits:
    ret

/* Low edi bits, 0..13, into eax. Preserve rdi, rsi and r8..r11. */
.Lbits:
    cmp ebx, edi
    jae .Lbits_ready
    cmp r12, r13
    jae .Linvalid
    movzx edx, byte ptr [r12]
    inc r12
    mov ecx, ebx
    shl edx, cl
    or r15d, edx
    add ebx, 8
    jmp .Lbits
.Lbits_ready:
    mov ecx, edi
    mov edx, 1
    shl edx, cl
    dec edx
    mov eax, r15d
    and eax, edx
    shr r15d, cl
    sub ebx, edi
    ret

/* Resolve a symbol by its canonical rank. For each bit, r10 is the
 * prefix minus the first code at this depth; r9 counts shorter codes. */
.Lsymbol:
    mov r8d, 1
    xor r9d, r9d
    xor r10d, r10d
.Lsymbol_bit:
    test ebx, ebx
    jnz .Lsymbol_ready
    cmp r12, r13
    jae .Linvalid
    movzx r15d, byte ptr [r12]
    inc r12
    mov ebx, 8
.Lsymbol_ready:
    shr r15d, 1
    adc r10d, r10d
    dec ebx
    movzx edx, word ptr [rsi+r8*2]
    cmp r10d, edx
    jb .Lsymbol_found
    sub r10d, edx
    add r9d, edx
    inc r8d
    cmp r8d, 15
    jbe .Lsymbol_bit
    jmp .Linvalid
.Lsymbol_found:
    add r9d, r10d
    movzx eax, word ptr [rsi+32+r9*2]
    ret

/* Build a canonical table (rdi) from ecx byte lengths (rsi). edx selects
 * the allowed degenerate case: 0 complete only, 1 single one-bit code,
 * 2 also allow a distance alphabet with no usable symbol. */
.Lbuild:
    pxor xmm0, xmm0
    movdqu [rdi], xmm0
    movdqu [rdi+16], xmm0
    xor r8d, r8d
.Lcount:
    movzx eax, byte ptr [rsi+r8]
    inc word ptr [rdi+rax*2]
    inc r8d
    cmp r8d, ecx
    jb .Lcount
    xor r9d, r9d                       /* first sorted index for this length */
    mov r10d, 1                        /* free branches before next split */
    mov r8d, 1
.Lvalidate:
    mov [rbp+SORT_OFFSETS+r8*2], r9w
    movzx eax, word ptr [rdi+r8*2]
    add r9d, eax
    add r10d, r10d
    sub r10d, eax
    js .Linvalid
    inc r8d
    cmp r8d, 15
    jbe .Lvalidate
    test r10d, r10d
    jz .Lsort
    test edx, edx
    jz .Linvalid
    cmp r9d, 1
    jne .Lempty_table
    cmp word ptr [rdi+2], 1
    jne .Linvalid
    jmp .Lsort
.Lempty_table:
    test r9d, r9d
    jnz .Linvalid
    cmp edx, 2
    jne .Linvalid
    ret
.Lsort:
    xor r8d, r8d
.Lsort_symbol:
    movzx eax, byte ptr [rsi+r8]
    test eax, eax
    jz .Lsort_next
    movzx r9d, word ptr [rbp+SORT_OFFSETS+rax*2]
    inc word ptr [rbp+SORT_OFFSETS+rax*2]
    mov [rdi+32+r9*2], r8w
.Lsort_next:
    inc r8d
    cmp r8d, ecx
    jb .Lsort_symbol
    ret
.size elan_inflate,.-elan_inflate

.section .rodata
.Lorder: .byte 16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15
.p2align 1
.Llength_base: .word 3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258
.Llength_extra: .byte 0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0
.p2align 1
.Ldistance_base: .word 1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577
.Ldistance_extra: .byte 0,0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13
.section .note.GNU-stack,"",@progbits
