# SPDX-License-Identifier: Apache-2.0
# Elan's x86-64 ELF objects use LOCK as part of one instruction and
# a 66 48 prefix pair on some indirect TLS resolver calls. The underlying
# codec already proves the unprefixed operation by decoding and encoding
# it. Both paths below validate the exact opcode and memory form.
.ifdef LEANASM_COFF
.section .rdata,"dr"
.else
.section .rodata
.endif
xe_lock: .ascii "\tlock"
xe_tls:  .ascii "\tdata16 rex64"

.text
# RDI points to a fully decoded instruction, EAX is its length, and
# EBX is 1 for LOCK or 2 for a padded CALL. Preserve EAX on success.
.Lxe_allow:
    cmp ebx,2
    jne .Lxe_atomic
    cmp eax,6
    jne .Lxe_fail
    cmp word ptr [rdi],0x15ff         # call qword ptr [rip+disp32]
    jne .Lxe_fail
    ret
.Lxe_atomic:
    lea ecx,[rax-2]
    cmp ecx,12                        # 2..14 bytes before adding F0
    ja .Lxe_fail
    mov edx,eax
    mov cl,[rdi]
    and cl,0xf0
    cmp cl,0x40
    jne 1f
    inc rdi
    dec edx
    cmp edx,2
    jb .Lxe_fail
1:  mov cl,[rdi]
    inc rdi
    cmp cl,0xff                       # INC and DEC
    je .Lxe_group
    cmp cl,0x83                       # ADD or OR with sign-extended imm8
    je .Lxe_group
    cmp cl,0x09                       # OR memory, register
    je .Lxe_memory
    cmp cl,0x0f
    jne .Lxe_fail
    cmp edx,3
    jb .Lxe_fail
    mov cl,[rdi]
    inc rdi
    cmp cl,0xb0                       # CMPXCHG
    je .Lxe_memory
    cmp cl,0xb1
    je .Lxe_memory
    cmp cl,0xc1                       # XADD
    je .Lxe_memory
    cmp cl,0xba
    jne .Lxe_fail
    mov cl,[rdi]
    and cl,0x38
    cmp cl,0x28                       # BTS /5
    jne .Lxe_fail
    jmp .Lxe_memory
.Lxe_group:
    test byte ptr [rdi],0x30          # only /0 and /1
    jnz .Lxe_fail
.Lxe_memory:
    cmp byte ptr [rdi],0xc0
    jae .Lxe_fail
    ret
.Lxe_fail:
    xor eax,eax
    ret

# Same private ABI as lean_asm_render_x64. Leave the leading tab on the
# body so it also serves as the mandatory separator after the prefix.
.Lxe_render:
    test rsi,rsi
    jz .Lxe_fail
    cmp rcx,224
    jb .Lxe_fail
    cmp byte ptr [rdi],0xf0
    je 1f
    cmp rsi,8
    jb lean_asm_render_x64
    cmp dword ptr [rdi],0x15ff4866
    jne lean_asm_render_x64
1:  push rbx
    push r12
    push r13
    sub rsp,224
    mov r12,rdx
    mov ebx,1
    cmp byte ptr [rdi],0xf0
    je 2f
    inc ebx
2:  add rdi,rbx
    mov r13,rdi
    sub rsi,rbx
    jz .Lxe_render_error
    mov rdx,rsp
    mov ecx,224
    call lean_asm_render_x64
    mov rdi,r13
    call .Lxe_allow
    test eax,eax
    jz .Lxe_render_error
    lea r13,[rbx+rax]
    mov rdi,r12
    lea rsi,[rip+xe_lock]
    mov ecx,5
    cmp ebx,1
    je 3f
    lea rsi,[rip+xe_tls]
    mov ecx,13
3:  mov edx,224
    sub edx,ecx
    rep movsb
    mov rsi,rsp
4:  lodsb
    stosb
    test al,al
    jz 5f
    dec edx
    jnz 4b
.Lxe_render_error:
    mov byte ptr [r12],0
    xor r13d,r13d
5:  mov eax,r13d
    add rsp,224
    pop r13
    pop r12
    pop rbx
    ret

# Called on an image source instruction, without the initial tab. No
# unresolved symbol is legal here. Relocations have their own records.
.Lxe_encode:
    cmp rsi,4
    jb lean_asm_encode_x64
    cmp dword ptr [rdi],0x6b636f6c    # lock
    jne 1f
    cmp rsi,5
    jbe .Lxe_fail
    cmp byte ptr [rdi+4],9
    jne .Lxe_fail
    mov eax,1
    add rdi,5
    sub rsi,5
    jmp 2f
1:  cmp rsi,13
    jbe lean_asm_encode_x64
    mov rax,0x7220363161746164        # data16 r
    cmp [rdi],rax
    jne lean_asm_encode_x64
    cmp dword ptr [rdi+8],0x34367865  # ex64
    jne lean_asm_encode_x64
    cmp byte ptr [rdi+12],9
    jne lean_asm_encode_x64
    mov eax,2
    add rdi,13
    sub rsi,13
2:  push rbx
    push r12
    push r13
    sub rsp,48
    mov ebx,eax
    mov r12,rdx
    mov r13,rcx
    mov rdx,rsp
    lea rcx,[rsp+16]
    call lean_asm_encode_x64
    cmp dword ptr [rsp+24],0
    jne .Lxe_encode_error
    mov rdi,rsp
    call .Lxe_allow
    test eax,eax
    jz .Lxe_encode_error
    mov ecx,eax
    add eax,ebx
    mov rdi,r12
    cmp ebx,1
    jne 3f
    mov byte ptr [rdi],0xf0
    jmp 4f
3:  mov word ptr [rdi],0x4866
4:  add rdi,rbx
    mov rsi,rsp
    rep movsb
    mov qword ptr [r13],0
    mov qword ptr [r13+8],0
    mov qword ptr [r13+16],0
    mov qword ptr [r13+24],0
    jmp 5f
.Lxe_encode_error:
    xor eax,eax
5:  add rsp,48
    pop r13
    pop r12
    pop rbx
    ret
