# SPDX-License-Identifier: Apache-2.0
# Apply the actual Elf64_Rela entries of an input section in place.
# R15 RELA, R12 (symbol ordinal, VA or slot) records, EBX count.
# R11 output, R10 bounds, EBP VA. All addresses in this PIE fit in 31 bits.
.Lel_apply:
    mov rax,[r15]
    lea rdx,[rax+4]
    cmp rdx,r10
    ja .Lel_rela
    lea rdi,[r11+rax]
    lea esi,[rbp+rax]               # P
    mov edx,[r15+12]
    cmp edx,[r12]
    jne .Lel_rela
    mov edx,[r15+8]                 # R_X86_64_*
    mov ecx,[r12+4]                 # S, offset in TLS, or GOT slot
    cmp edx,1
    je .Lel_abs
    cmp edx,2
    je .Lel_pc
    cmp edx,4
    je .Lel_pc
    cmp edx,9
    je .Lel_got
    cmp edx,41
    je .Lel_got
    cmp edx,42
    je .Lel_got
    cmp edx,19
    je .Lel_gd
    cmp edx,20
    je .Lel_ld
    cmp edx,21
    je .Lel_dtp
    cmp edx,22
    je .Lel_gottp
    jmp .Lel_rela

.Lel_abs:
    add rax,8
    cmp rax,r10
    ja .Lel_rela
    add rcx,[r15+16]
    mov [rdi],rcx
    call .Lel_mark
    jmp .Lel_advance

.Lel_got:
    test ecx,ecx
    jns .Lel_pc
    cmp eax,2
    jb .Lel_rela
    cmp byte ptr [rdi-2],0x8b
    jne .Lel_rela
    mov byte ptr [rdi-2],0x8d      # local MOV -> LEA
    and ecx,0x7fffffff
.Lel_pc:
    sub rcx,rsi
    add rcx,[r15+16]
    movsxd rax,ecx
    cmp rax,rcx
    jne .Lel_rela
    mov [rdi],ecx
    jmp .Lel_advance

.Lel_gottp:
    cmp eax,3
    jb .Lel_rela
    cmp qword ptr [r15+16],-4
    jne .Lel_rela
    movzx eax,byte ptr [rdi-3]
    mov edx,eax
    and edx,0xfb
    cmp edx,0x48
    jne .Lel_rela
    shr eax,2
    and eax,1
    or eax,0x48                    # REX.R becomes REX.B
    mov [rdi-3],al
    cmp byte ptr [rdi-2],0x8b
    jne .Lel_rela
    mov byte ptr [rdi-2],0xc7
    mov al,[rdi-1]
    shr al,3
    and al,7
    or al,0xc0
    mov [rdi-1],al
    jmp 1f
.Lel_dtp:
    add ecx,[r15+16]
1:  sub ecx,[r13+52]
    mov [rdi],ecx
    jmp .Lel_advance

# TLSGD and TLSLD have paired __tls_get_addr calls. Consume the PLT32
# partner exactly once, with unchanged sequence length.
.Lel_gd:
    cmp eax,4
    jb .Lel_rela
    cmp dword ptr [rdi-4],0x3d8d4866
    jne .Lel_rela
    mov edx,8
    call .Lel_tls_pair
    cmp dword ptr [rdi+4],0xe8486666
    jne .Lel_rela
    mov rax,0x25048b4864
    mov [rdi-4],rax
    mov dword ptr [rdi+4],0x808d4800
    sub ecx,[r13+52]
    mov [rdi+8],ecx
    jmp .Lel_pair_done
.Lel_ld:
    cmp eax,3
    jb .Lel_rela
    cmp word ptr [rdi-3],0x8d48
    jne .Lel_rela
    cmp byte ptr [rdi-1],0x3d
    jne .Lel_rela
    mov edx,5
    call .Lel_tls_pair
    cmp byte ptr [rdi+4],0xe8
    jne .Lel_rela
    mov rax,0x25048b4864666666
    mov [rdi-3],rax
    mov dword ptr [rdi+5],0
.Lel_pair_done:
    add r15,24
    add r12,8
    dec ebx
.Lel_advance:
    add r15,24
    add r12,8
    dec ebx
    jnz .Lel_apply
    ret

.Lel_tls_pair:
    cmp ebx,2
    jb .Lel_rela
    add rax,rdx
    cmp rax,[r15+24]
    jne .Lel_rela
    add rax,4
    cmp rax,r10
    ja .Lel_rela
    cmp qword ptr [r15+16],-4
    jne .Lel_rela
    cmp qword ptr [r15+40],-4
    jne .Lel_rela
    cmp dword ptr [r15+32],4
    jne .Lel_rela
    mov eax,[r15+36]
    cmp eax,[r12+8]
    jne .Lel_rela
    mov eax,[r13+56]
    add eax,32                      # __tls_get_addr@plt
    cmp eax,[r12+12]
    jne .Lel_rela
    ret
