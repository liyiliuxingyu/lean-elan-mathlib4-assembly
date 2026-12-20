/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* RFC 1952 framing for Elan's local Lean release installer. */
.intel_syntax noprefix
.equ OUT_BASE, 0
.equ OUT_USED, 8
.equ OUT_CAP, 16
.equ MEMBER_START, 24

.text
.globl elan_gzip_decode
.type elan_gzip_decode,@function
/* (input, input length, &output, &length) -> 0 or -errno. Success returns
 * an anonymous mapping that the caller can release with max(1, length). */
elan_gzip_decode:
    push rbp
    push rbx
    push r12
    push r13
    push r14
    push r15
    sub rsp, 40
    mov rbp, rsp
    mov r12, rdi
    mov r13, rdi
    mov r14, rdx
    mov r15, rcx
    xor eax, eax
    mov [r14], rax
    mov [r15], rax
    mov [rbp+OUT_BASE], rax
    mov [rbp+OUT_USED], rax
    mov [rbp+OUT_CAP], rax
    add r13, rsi
    jc .Linvalid
    mov rdi, rbp
    mov esi, 1
    call elan_inflate_reserve
    test rax, rax
    js .Lreturn
.Lmember:
    mov rax, r13
    sub rax, r12
    cmp rax, 18
    jb .Linvalid
    cmp word ptr [r12], 0x8b1f
    jne .Linvalid
    cmp byte ptr [r12+2], 8           /* DEFLATE */
    jne .Linvalid
    movzx ebx, byte ptr [r12+3]
    test bl, 0xe0
    jnz .Linvalid
    lea rdi, [r12+10]
    test bl, 4                        /* FEXTRA */
    jz .Lfile_name
    mov rcx, r13
    sub rcx, rdi
    cmp rcx, 2
    jb .Linvalid
    movzx eax, word ptr [rdi]
    sub rcx, 2
    cmp rax, rcx
    ja .Linvalid
    lea rdi, [rdi+rax+2]
.Lfile_name:
    test bl, 8
    jz .Lcomment
    call .Lskip_string
    jne .Linvalid
.Lcomment:
    test bl, 16
    jz .Lheader_crc
    call .Lskip_string
    jne .Linvalid
.Lheader_crc:
    test bl, 2
    jz .Linflate
    mov rcx, r13
    sub rcx, rdi
    cmp rcx, 2
    jb .Linvalid
    mov rsi, rdi
    mov rdi, r12
    call .Lcrc32                      /* rdi advanced to first CRC byte */
    cmp ax, [rdi]
    jne .Linvalid
    add rdi, 2
.Linflate:
    mov rax, [rbp+OUT_USED]
    mov [rbp+MEMBER_START], rax
    mov rsi, r13
    mov rdx, rbp
    call elan_inflate
    test rax, rax
    js .Lerror
    mov r12, rax
    mov rcx, r13
    sub rcx, r12
    cmp rcx, 8
    jb .Linvalid
    mov rdi, [rbp+MEMBER_START]
    mov rsi, [rbp+OUT_USED]
    mov rax, rsi
    sub rax, rdi
    cmp eax, [r12+4]                  /* ISIZE is modulo 2^32 */
    jne .Linvalid
    add rdi, [rbp+OUT_BASE]
    add rsi, [rbp+OUT_BASE]
    call .Lcrc32
    cmp eax, [r12]
    jne .Linvalid
    add r12, 8
    cmp r12, r13
    jne .Lmember

    mov rbx, [rbp+OUT_USED]
.ifndef WIN64
    /* Linux can release only the tail. The Win32 bridge releases the
       whole allocation from OUT_BASE, independently of the byte count. */
    mov edx, 1
    test rbx, rbx
    cmovnz rdx, rbx
    add rdx, 4095
    and rdx, -4096
    mov rsi, [rbp+OUT_CAP]
    sub rsi, rdx
    jz .Lpublish
    mov rdi, [rbp+OUT_BASE]
    add rdi, rdx
    mov eax, 11                        /* munmap */
    syscall
    test rax, rax
    js .Lerror
.endif
.Lpublish:
    mov rax, [rbp+OUT_BASE]
    mov [r14], rax
    mov [r15], rbx
    xor eax, eax
    jmp .Lreturn
.Linvalid:
    mov rax, -22
.Lerror:
    mov rbx, rax
    mov rsi, [rbp+OUT_CAP]
    test rsi, rsi
    jz .Lerror_status
    mov rdi, [rbp+OUT_BASE]
    mov eax, 11
    syscall
.Lerror_status:
    mov rax, rbx
.Lreturn:
    add rsp, 40
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    pop rbp
    ret

/* Advance past a NUL-terminated optional header field, ZF=1 on success. */
.Lskip_string:
    mov rcx, r13
    sub rcx, rdi
    jz .Lno_string
    xor eax, eax
    repne scasb
    ret
.Lno_string:
    or al, 1
    ret

/* CRC-32/ISO-HDLC of [rdi,rsi), preserves end pointer and advances rdi. */
.Lcrc32:
    mov eax, -1
    lea r8, [rip+.Lcrc_table]
.Lcrc_byte:
    cmp rdi, rsi
    je .Lcrc_done
    movzx edx, byte ptr [rdi]
    xor dl, al
    shr eax, 8
    xor eax, [r8+rdx*4]
    inc rdi
    jmp .Lcrc_byte
.Lcrc_done:
    not eax
    ret
.size elan_gzip_decode,.-elan_gzip_decode

.globl elan_inflate_reserve
.hidden elan_inflate_reserve
.type elan_inflate_reserve,@function
/* (context, additional byte count) -> 0 or -errno. Capacity is a multiple
 * of the Linux x86-64 page size. Preserve the prior mapping on failure. */
elan_inflate_reserve:
    add rsi, [rdi+OUT_USED]
    jc .Ltoo_big
    cmp rsi, [rdi+OUT_CAP]
    jbe .Lreserved
    mov r9, rdi
    mov rdx, [rdi+OUT_CAP]
    test rdx, rdx
    jnz .Lgrow
    mov edx, 4096
.Lgrow:
    cmp rdx, rsi
    jae .Lallocate
    add rdx, rdx
    js .Ltoo_big
    jmp .Lgrow
.Lallocate:
    mov r8, rdx                       /* proposed capacity */
    mov rsi, [r9+OUT_CAP]
    test rsi, rsi
    jz .Lnew_mapping
    mov rdi, [r9+OUT_BASE]
    mov r10d, 1                       /* MREMAP_MAYMOVE */
    mov eax, 25
    syscall
    jmp .Lallocated
.Lnew_mapping:
    push r9
    push r8
    xor edi, edi
    mov rsi, rdx
    mov edx, 3
    mov r10d, 0x22
    mov r8, -1
    xor r9d, r9d
    mov eax, 9
    syscall
    pop r8
    pop r9
.Lallocated:
    test rax, rax
    js .Lreserve_return
    mov [r9+OUT_BASE], rax
    mov [r9+OUT_CAP], r8
.Lreserved:
    xor eax, eax
.Lreserve_return:
    ret
.Ltoo_big:
    mov rax, -12                      /* ENOMEM */
    ret
.size elan_inflate_reserve,.-elan_inflate_reserve

.section .rodata
.balign 16
.Lcrc_table:
.set crc_index,0
.rept 256
    .set crc_entry,crc_index
    .rept 8
        .if crc_entry & 1
            .set crc_entry,(crc_entry >> 1) ^ 0xedb88320
        .else
            .set crc_entry,crc_entry >> 1
        .endif
    .endr
    .long crc_entry
    .set crc_index,crc_index+1
.endr
.section .note.GNU-stack,"",@progbits
