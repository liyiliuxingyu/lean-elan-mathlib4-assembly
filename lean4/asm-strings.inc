# SPDX-License-Identifier: Apache-2.0
# Unsigned decimal with a signed bound for difference expressions.
.Lca_number:
    xor r8d,r8d
    jmp .Lca_decimal
.Lca_delta:
    xor eax,eax
    cmp r12,r13
    jae .Lca_ret
    xor r8d,r8d
    cmp byte ptr [r12],43
    je 1f
    cmp byte ptr [r12],45
    jne .Lca_ret
    inc r8d
1:  inc r12
.Lca_decimal:
    xor eax,eax
    mov r9d,10
    mov r10,r12
1:  cmp r12,r13
    jae 2f
    movzx ecx,byte ptr [r12]
    sub ecx,48
    cmp ecx,9
    ja 2f
    mul r9
    test rdx,rdx
    jnz .Lca_bad
    add rax,rcx
    jc .Lca_bad
    inc r12
    jmp 1b
2:  cmp r12,r10
    je .Lca_bad
    movabs rdx,0x7fffffffffffffff
    add rdx,r8
    cmp rax,rdx
    ja .Lca_bad
    test r8d,r8d
    jz .Lca_ret
    neg rax
    ret

# Stable descending order by reversed bytes permits LLVM-style suffix
# sharing. Neither pointer is decremented beyond the start of the name.
# Returns CF set if R8 sorts after R9, comparing a common suffix first.
.Lca_compare:
    mov eax,[r8+CN_LEN]
    mov edx,[r9+CN_LEN]
    mov ecx,eax
    cmp ecx,edx
    cmova ecx,edx
    mov rsi,[r8+CN_PTR]
    mov rdi,[r9+CN_PTR]
    lea rsi,[rsi+rax-1]
    lea rdi,[rdi+rdx-1]
    std
    repe cmpsb
    cld
    jne .Lca_ret
    cmp eax,edx
    ret

# Iterative merge sort. R14 returns the base of the final pointer array.
.Lca_sort:
    lea r14,[rip+ca_order]
    lea r15,[rip+ca_merge]
    mov ebp,1
.Lca_merge_pass:
    cmp ebp,[rip+ca_long]
    jae .Lca_ret
    xor ebx,ebx
.Lca_merge_block:
    mov r10d,ebx
    lea r11d,[rbx+rbp]
    cmp r11d,[rip+ca_long]
    cmova r11d,[rip+ca_long]
    mov r12d,r11d
    lea r13d,[r11+rbp]
    cmp r13d,[rip+ca_long]
    cmova r13d,[rip+ca_long]
.Lca_merge_next:
    cmp r10d,r12d
    jae .Lca_only_right
    mov r8,[r14+r10*8]
    cmp r11d,r13d
    jae .Lca_from_left
    mov r9,[r14+r11*8]
    call .Lca_compare
    jb .Lca_from_right
.Lca_from_left:
    inc r10d
    mov [r15+rbx*8],r8
    inc ebx
    jmp .Lca_merge_next
.Lca_only_right:
    cmp r11d,r13d
    jae .Lca_merged
    mov r9,[r14+r11*8]
.Lca_from_right:
    inc r11d
    mov [r15+rbx*8],r9
    inc ebx
    jmp .Lca_merge_next
.Lca_merged:
    cmp ebx,[rip+ca_long]
    jb .Lca_merge_block
    xchg r14,r15
    add ebp,ebp
    jmp .Lca_merge_pass

# The table begins with a size (COFF) or NUL (ELF). Reuse suffixes in the last
# string so section and symbol names share the same storage.
.Lca_write_strings:
    call .Lca_sort
    mov r12,[rip+ca_strings]
    mov r13,[rip+ca_dest]
    add r13,[rip+ca_capacity]
.ifdef CA_ELF
    lea r15,[r12+1]
.else
    lea r15,[r12+4]
.endif
    xor ebx,ebx
    xor ebp,ebp
1:  cmp ebx,[rip+ca_long]
    jae 4f
    mov r8,[r14+rbx*8]
    mov ecx,[r8+CN_LEN]
    cmp ebp,ecx
    jb 2f
    mov rsi,[r8+CN_PTR]
    lea rdi,[r15-1]
    sub rdi,rcx
    repe cmpsb
    je 3f
2:  mov ebp,[r8+CN_LEN]
    lea rax,[r15+rbp+1]
    cmp rax,r13
    ja .Lca_full
    mov rsi,[r8+CN_PTR]
    mov rdi,r15
    mov ecx,ebp
    rep movsb
    mov byte ptr [rdi],0
    mov r15,rax
3:  mov rax,r15
    sub rax,r12
    dec eax
    sub eax,[r8+CN_LEN]
    mov [r8+CN_STR],eax
    inc ebx
    jmp 1b
4:  mov rax,r15
    sub rax,r12
.ifndef CA_ELF
    mov [r12],eax
.endif
    ret
