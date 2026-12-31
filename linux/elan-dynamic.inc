# SPDX-License-Identifier: Apache-2.0
# Synthesize all PLT stubs, GOT entries, .rela.plt and .rela.dyn.
# The dynamic symbol indices are supplied by the pinned layout.
.Lel_dynamic:
    mov r8d,[r13+56]                 # PLT virtual address
    mov r9d,[r13+60]                 # GOT virtual address
    lea rdi,[r14+r8]
    mov esi,r9d
    sub esi,[r13+84]
    add rsi,r14
    mov eax,[r13+64]
    mov [rsi],rax                    # _DYNAMIC
    mov word ptr [rdi],0x35ff
    mov eax,r9d
    sub eax,r8d
    add eax,2
    mov [rdi+2],eax
    mov word ptr [rdi+6],0x25ff
    add eax,2
    mov [rdi+8],eax
    mov dword ptr [rdi+12],0x00401f0f
    mov r10d,[r13+72]                # .rela.plt
    add r10,r14
    xor ebx,ebx
    add rsi,24
    add r9d,24
    mov ebp,r8d
    add rdi,16
    add r8d,16
.Lel_plt:
    mov word ptr [rdi],0x25ff
    mov eax,r9d
    sub eax,r8d
    sub eax,6
    mov [rdi+2],eax
    mov byte ptr [rdi+6],0x68
    mov [rdi+7],ebx
    mov byte ptr [rdi+11],0xe9
    mov eax,ebp
    sub eax,r8d
    sub eax,16
    mov [rdi+12],eax
    lea eax,[r8+6]
    mov [rsi],rax
    mov [r10],r9
    mov dword ptr [r10+8],7          # R_X86_64_JUMP_SLOT
    mov eax,[r12]
    mov [r10+12],eax
    add r12,4
    add r10,24
    add rsi,8
    add r9d,8
    add rdi,16
    add r8d,16
    inc ebx
    cmp ebx,[r13+40]
    jb .Lel_plt

    mov rdi,rsi
    mov esi,r9d
    mov r10d,[r13+68]
    imul eax,[r13+44],24
    add r10,rax
    add r10,r14
    mov ebx,[r13+36]
    xor ebp,ebp
.Lel_slot:
    mov eax,[r12]
    add r12,4
    test eax,eax
    js 1f
    mov [rdi],rax
    call .Lel_mark
    jmp 2f
1:  and eax,0x7fffffff
    mov [r10],rsi
    mov dword ptr [r10+8],6          # R_X86_64_GLOB_DAT
    mov [r10+12],eax
    add r10,24
    inc ebp
2:  add rsi,8
    add rdi,8
    dec ebx
    jnz .Lel_slot
    cmp ebp,[r13+48]
    jne .Lel_rela
    ret

# ESI = virtual address of one local absolute pointer. Mark exactly once.
.Lel_mark:
    mov eax,esi
    sub eax,[r13+76]
    test eax,7
    jnz .Lel_rela
    shr eax,3
    cmp eax,65536
    jae .Lel_rela
    lea rdx,[rip+el_marks]
    cmp byte ptr [rdx+rax],0
    jne .Lel_rela
    mov byte ptr [rdx+rax],1
    ret

.Lel_relative:
    mov edi,[r13+68]
    add rdi,r14
    mov esi,[r13+76]
    mov ecx,esi
    sub ecx,[r13+84]
    add rcx,r14
    lea rdx,[rip+el_marks]
    xor ebx,ebx
1:  cmp byte ptr [rdx],0
    je 2f
    mov [rdi],rsi
    mov qword ptr [rdi+8],8          # R_X86_64_RELATIVE
    mov rax,[rcx]
    mov [rdi+16],rax
    add rdi,24
    inc ebx
2:  inc rdx
    add rcx,8
    add rsi,8
    cmp esi,[r13+80]
    jb 1b
    cmp ebx,[r13+44]
    jne .Lel_rela
    ret
