# SPDX-License-Identifier: Apache-2.0
# Lossless rendering of one instruction for fixed-layout object sources.
# SysV ABI: RDI bytes, RSI available, RDX line, RCX capacity >= 224.
# Returns instruction size (1..15) or 0. The line has a leading tab and
# trailing NUL. Numeric branch operands are relative to the instruction end.
# Prove each spelling by re-encoding it, including any padding or prefixes.
.intel_syntax noprefix
.ifdef LEANASM_COFF
.section .rdata,"dr"
.else
.section .rodata
.endif
.Lxr_wide:  .asciz "{noimm8s} "
.Lxr_short: .asciz "{disp8} "
.Lxr_disp: .asciz "{disp32} "
.Lxr_rex:  .asciz "rex64 "
.Lxr_lea:  .asciz "data16 "
.Lxr_call: .asciz "data16 data16 rex64 "
.Lxr_pad:  .asciz ".nops "
.Lxr_none: .asciz ""

.text
.globl lean_asm_render_x64
lean_asm_render_x64:
    xor eax,eax
    test rdx,rdx
    jz .Lxr_out
    cmp rcx,224
    jb .Lxr_out
    push rbx
    push r12
    push r13
    push r14
    push r15
    sub rsp,240                      # decoded[192], code[16], fixup[32]
    mov r12,rdi
    mov r13,rdx
    mov rdx,rsp
    mov ecx,192
    call lean_asm_decode_x64
    test eax,eax
    jz .Lxr_bad
    mov r14d,eax
    lea r15,[rip+.Lxr_none]
    cmp dword ptr [rsp+1],0x706f6e   # nop
    je .Lxr_nops
    movzx eax,byte ptr [r12]
    cmp al,0xe9
    je .Lxr_long
    cmp al,0x0f
    jne 1f
    mov al,[r12+1]                   # 0F is never a one-byte instruction
    and al,0xf0
    cmp al,0x80
    je .Lxr_long
    jmp .Lxr_line
1:  cmp al,0x66
    jne 2f
    cmp r14d,8
    jne .Lxr_line
    cmp dword ptr [r12],0xe8486666
    jne 3f
    lea r15,[rip+.Lxr_call]
    jmp .Lxr_line
3:  cmp dword ptr [r12],0x3d8d4866
    jne .Lxr_line
    lea r15,[rip+.Lxr_lea]
    jmp .Lxr_line
2:  and al,0xf8
    cmp al,0x48
    jne .Lxr_line
    cmp dword ptr [rsp+1],0x09706d6a # jmp
    jne .Lxr_line
    lea r15,[rip+.Lxr_rex]
    jmp .Lxr_line
.Lxr_long:
    lea r15,[rip+.Lxr_disp]
    jmp .Lxr_line
.Lxr_nops:
    lea r15,[rip+.Lxr_pad]
.Lxr_line:
    mov rdi,r13
    mov al,9
    stosb
    mov rsi,r15
1:  lodsb
    test al,al
    jz 2f
    stosb
    jmp 1b
2:  lea rax,[rip+.Lxr_pad]
    cmp r15,rax
    jne 4f
    mov eax,r14d
    cmp al,10
    jb 3f
    mov byte ptr [rdi],49
    inc rdi
    sub al,10
3:  add al,48
    stosb
    mov byte ptr [rdi],0
    jmp .Lxr_verify
4:  lea rsi,[rsp+1]
5:  lodsb
    mov [rdi],al
    test al,al
    jz .Lxr_verify
    inc rdi
    jmp 5b
.Lxr_verify:
    mov rsi,rdi
    sub rsi,r13
    mov rdi,r13
    lea rdx,[rsp+192]
    lea rcx,[rsp+208]
    call lean_asm_encode_x64
    cmp eax,r14d
    jne .Lxr_retry
    cmp dword ptr [rsp+216],0
    jne .Lxr_bad
    mov rsi,r12
    lea rdi,[rsp+192]
    mov ecx,eax
    repe cmpsb
    je .Lxr_leave
.Lxr_retry:
    # A COFF SECREL fixup can require a full four-byte displacement even
    # when all placeholder bytes are zero. Only retry a plain spelling.
    cmp byte ptr [r15],0
    jne .Lxr_retry_disp
    # 81 /digit can carry a full immediate even for a small value.
    # Skip a 16-bit operand override and a possible register extension.
    cmp r14d,5
    jb .Lxr_long
    mov rax,r12
    cmp byte ptr [rax],0x66
    jne 1f
    inc rax
1:  movzx ecx,byte ptr [rax]
    and cl,0xf0
    cmp cl,0x40
    jne 2f
    inc rax
2:  cmp byte ptr [rax],0x81
    jne .Lxr_long
    cmp byte ptr [rax+1],0xc0
    jb .Lxr_long
    lea r15,[rip+.Lxr_wide]
    jmp .Lxr_line
.Lxr_retry_disp:
    lea rax,[rip+.Lxr_disp]
    cmp r15,rax
    jne .Lxr_bad
    lea r15,[rip+.Lxr_short]
    jmp .Lxr_line
.Lxr_bad:
    mov byte ptr [r13],0
    xor eax,eax
.Lxr_leave:
    add rsp,240
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
.Lxr_out:
    ret
.ifndef LEANASM_COFF
.section .note.GNU-stack,"",@progbits
.endif
