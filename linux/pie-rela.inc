# SPDX-License-Identifier: Apache-2.0
# Relocations in executable sections. R8 contains one {target, GOT} pair
# per symbol. Each pair can serve many relocations at different places.
# RSI..R10 is the RELA table and RDI..RDI+R11 the current output section.
.Lpie_relocate:
    push rbx
.Lpie_again:
    cmp rsi,r10
    je .Lpie_return
    lea rax,[rsi+24]
    cmp rax,r10
    ja .Lpie_badrel
    mov rax,[rsi]
    lea rdx,[rax+4]
    cmp rdx,4
    jb .Lpie_badrel
    cmp rdx,r11
    ja .Lpie_badrel
    mov ecx,[rsi+12]
    cmp ecx,r9d
    jae .Lpie_badrel
    mov edx,[rsi+8]
    movsxd rbx,dword ptr [r8+rcx*8]
    cmp edx,2                            # PC32
    je .Lpie_pc
    cmp edx,4                            # PLT32
    je .Lpie_pc
    cmp edx,42                           # REX_GOTPCRELX
    je .Lpie_got
    cmp edx,21                           # DTPOFF32 in local-exec model
    je .Lpie_add
    cmp edx,19                           # TLSGD
    je .Lpie_gd
    cmp edx,20                           # TLSLD
    je .Lpie_ld
    jmp .Lpie_badrel
.Lpie_got:
    # The same symbol can be used by both a MOV and arithmetic through
    # the GOT. Relax only the MOV when a direct target is also bound.
    cmp rax,3
    jb .Lpie_badrel
    cmp byte ptr [rdi+rax-2],0x8b
    jne .Lpie_indirect
    cmp ebx,0x80000000
    jne .Lpie_relax
.Lpie_indirect:
    mov ebx,[r8+rcx*8+4]
    jmp .Lpie_pc
.Lpie_relax:
    mov byte ptr [rdi+rax-2],0x8d
    inc dword ptr [rip+pie_relaxed]
.Lpie_pc:
    cmp ebx,0x80000000
    je .Lpie_badrel
    sub rbx,[rip+pie_vaddr]
    sub rbx,rax
    jmp .Lpie_disp
.Lpie_add:
    cmp ebx,0x80000000
    je .Lpie_badrel
.Lpie_disp:
    add rbx,[rsi+16]
    jo .Lpie_badrel
    movsxd rdx,ebx
    cmp rdx,rbx
    jne .Lpie_badrel
    mov [rdi+rax],ebx
    add rsi,24
    inc dword ptr [rip+pie_relocs]
    jmp .Lpie_again

# TLS relaxation consumes the following __tls_get_addr PLT32 relocation.
.Lpie_tls_pair:
    lea rcx,[rsi+48]
    cmp rcx,r10
    ja .Lpie_badrel
    cmp [rsi+24],rdx
    jne .Lpie_badrel
    add rdx,4
    cmp rdx,r11
    ja .Lpie_badrel
    cmp qword ptr [rsi+16],-4
    jne .Lpie_badrel
    cmp qword ptr [rsi+40],-4
    jne .Lpie_badrel
    cmp dword ptr [rsi+32],4
    jne .Lpie_badrel
    cmp [rsi+36],r9d
    jae .Lpie_badrel
    ret
.Lpie_gd:
    cmp rax,4
    jb .Lpie_badrel
    cmp ebx,0x80000000
    je .Lpie_badrel
    lea rdx,[rax+8]
    call .Lpie_tls_pair
    mov ecx,0x3d8d4866
    cmp [rdi+rax-4],rcx
    jne .Lpie_badrel
    mov ecx,0xe8486666
    cmp [rdi+rax+4],rcx
    jne .Lpie_badrel
    # mov rax,fs:[0] followed by lea rax,[rax+tpoff].
    movabs rcx,0x00000025048b4864
    mov [rdi+rax-4],rcx
    mov dword ptr [rdi+rax+4],0x808d4800
    mov [rdi+rax+8],ebx
    jmp .Lpie_paired
.Lpie_ld:
    cmp rax,3
    jb .Lpie_badrel
    lea rdx,[rax+5]
    call .Lpie_tls_pair
    movabs rcx,0xe8000000003d8d48
    cmp [rdi+rax-3],rcx
    jne .Lpie_badrel
    cmp dword ptr [rdi+rax+5],0
    jne .Lpie_badrel
    # The fixed TLSLD slot has three data-size prefixes before the load.
    movabs rcx,0x25048b4864666666
    mov [rdi+rax-3],rcx
.Lpie_paired:
    add rsi,48
    add dword ptr [rip+pie_relocs],2
    jmp .Lpie_again
.Lpie_return:
    pop rbx
    ret

# Synthesize the resolver header and per-import trampolines, 16 bytes each.
.Lpie_plt:
    mov edi,[r15+44]
    mov edx,[r15+52]
    sub edx,[rip+pie_delta]
    sub edx,edi
    add rdi,[rip+pie_output]
    mov ecx,[r15+48]
    cmp ecx,32
    jb .Lpie_bad
    test ecx,15
    jnz .Lpie_bad
    shr ecx,4
    dec ecx
    mov word ptr [rdi],0x35ff
    add edx,2
    mov [rdi+2],edx
    mov word ptr [rdi+6],0x25ff
    lea eax,[rdx+2]
    mov [rdi+8],eax
    mov dword ptr [rdi+12],0x00401f0f
    add rdi,16
    xor eax,eax
    mov r8d,-32
1:  mov word ptr [rdi],0x25ff
    mov [rdi+2],edx
    mov byte ptr [rdi+6],0x68
    mov [rdi+7],eax
    mov byte ptr [rdi+11],0xe9
    mov [rdi+12],r8d
    add rdi,16
    sub edx,8
    sub r8d,16
    inc eax
    dec ecx
    jnz 1b
    ret
