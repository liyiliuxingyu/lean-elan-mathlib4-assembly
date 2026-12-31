# SPDX-License-Identifier: Apache-2.0
# SHF_COMPRESSED on non-allocated ELF64 PROGBITS. A relocation's offset
# is measured in expanded bytes. The original stream remains lossless.
# All compressed sections share a bounded second half of rt_fields.
.bss
.balign 16
rz_sections: .skip (IM_NSEC+1)*8       # virtual start and decoded size
rz_output:   .skip 32                  # Elan raw inflate context
rz_trailer:  .skip 8
rz_used:     .skip 8

.text
.globl elan_inflate_reserve
elan_inflate_reserve:
    # The context capacity is the declared size. Never grow on demand.
    mov rax,-12
    ret

.Lrz_prepare:
    push rbp
    mov rbp,rsp
    and rsp,-16
    mov qword ptr [rip+rz_used],IM_MAX
    mov r13,[rip+im_table]
    mov r14d,1
.Lrz_next:
    cmp r14d,[rip+im_nsec]
    jae .Lrz_done
    add r13,64
    lea r15,[rip+rz_sections]
    lea r15,[r15+r14*8]
    inc r14d
    mov qword ptr [r15],0
    test dword ptr [r13+8],0x800
    jz .Lrz_next
    cmp dword ptr [r13+4],1           # SHT_PROGBITS
    jne .Lim_bad
    test qword ptr [r13+8],-2097      # only COMPRESSED, STRINGS and MERGE
    jnz .Lim_bad
    # The layout pass already claimed the complete on-disk interval.
    mov rcx,[r13+32]
    cmp rcx,32                         # 24-byte header plus zlib framing and block
    jb .Lim_bad
    mov rbx,[r13+24]
    add rbx,r12
    cmp qword ptr [rbx],1              # ZLIB, reserved == 0
    jne .Lim_bad
    mov rax,[rbx+16]                   # ch_addralign
    lea rdx,[rax-1]
    test rax,rdx
    jnz .Lim_bad
    mov rdx,[rbx+8]
    test rdx,rdx
    jz .Lim_bad
    cmp rdx,IM_MAX
    ja .Lim_bad
    mov rax,[rip+rz_used]
    mov [r15],eax
    mov [r15+4],edx
    add rax,rdx
    .ifdef SYMBOL_TEXT
    cmp rax,IM_MAX+16777216
    .else
    cmp rax,2*IM_MAX
    .endif
    ja .Lim_bad
    mov [rip+rz_used],rax
    lea rdi,[rip+rt_fields]
    mov eax,[r15]
    add rdi,rax
    mov [rip+rz_output],rdi
    mov qword ptr [rip+rz_output+8],0
    mov [rip+rz_output+16],rdx
    mov qword ptr [rip+rz_output+24],0
    cmp byte ptr [rbx+24],0x78         # DEFLATE, 32 KiB window
    jne .Lim_bad
    test byte ptr [rbx+25],32          # no external preset dictionary
    jnz .Lim_bad
    movzx eax,word ptr [rbx+24]
    xchg al,ah
    xor edx,edx
    mov esi,31
    div esi
    test edx,edx
    jnz .Lim_bad
    lea rdi,[rbx+26]
    lea rsi,[rbx+rcx-4]
    mov [rip+rz_trailer],rsi
    lea rdx,[rip+rz_output]
    call elan_inflate
    cmp rax,[rip+rz_trailer]
    jne .Lim_bad
    mov rcx,[rip+rz_output+8]
    cmp rcx,[rip+rz_output+16]
    jne .Lim_bad
    # Adler-32 over the exact expanded section. Clear the same bytes to
    # reuse this interval for detecting overlapping relocation sites.
    mov rdi,[rip+rz_output]
    mov edx,1
    xor esi,esi
.Lrz_adler:
    movzx r8d,byte ptr [rdi]
    mov byte ptr [rdi],0
    inc rdi
    add edx,r8d
    cmp edx,65521
    jb 1f
    sub edx,65521
1:  add esi,edx
    cmp esi,65521
    jb 2f
    sub esi,65521
2:  dec rcx
    jnz .Lrz_adler
    shl esi,16
    or esi,edx
    bswap esi
    cmp esi,[rax]
    jne .Lim_bad
    jmp .Lrz_next
.Lrz_done:
    mov rsp,rbp
    pop rbp
    ret
