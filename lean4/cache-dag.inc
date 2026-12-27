# SPDX-License-Identifier: Apache-2.0
# Compute the exact transitive import set without repeated all-pairs row
# merges. Entries are 0 (unseen), 1 (on DFS path), or 2 (in postorder).
# Use explicit frames so even the longest legal chain fits the host stack.
.bss
.balign 8
.Ldag_state: .skip MAX_MODULES
.Ldag_path: .skip 8*MAX_MODULES       # { vertex, next outgoing bit }
.Ldag_order: .skip 4*MAX_MODULES
.Ldag_direct: .skip ROW_BYTES
.text
.Ldag_close:
    mov r11,[rip+.Lnmodules]
    lea r12,[rip+.Lgraph]
    lea r13,[rip+.Ldag_state]
    lea r14,[rip+.Ldag_path]
    lea r15,[rip+.Ldag_order]
    mov rdi,r13
    mov rcx,r11
    xor eax,eax
    rep stosb
    xor ebp,ebp                       # next forest root
    xor ebx,ebx                       # current path length
    xor r8d,r8d                       # finished vertices
.Ldag_root:
    cmp rbp,r11
    jae .Ldag_expand
    mov eax,ebp
    inc ebp
    cmp byte ptr [r13+rax],0
    jne .Ldag_root
.Ldag_push:
    cmp rbx,r11
    jae .Lgraph_bad
    mov byte ptr [r13+rax],1
    mov [r14+rbx*8],rax               # next bit starts at zero
    inc ebx
.Ldag_top:
    mov edi,[r14+rbx*8-8]
    mov ecx,[r14+rbx*8-4]
    mov rdx,rdi
    shl rdx,ROW_SHIFT
    add rdx,r12
.Ldag_next:
    cmp rcx,r11
    jae .Ldag_finish
    bt qword ptr [rdx],rcx
    lea ecx,[rcx+1]
    jnc .Ldag_next
    movzx eax,byte ptr [r13+rcx-1]
    cmp eax,2
    je .Ldag_next
    test eax,eax
    jnz .Lgraph_bad                   # back edge, including a self loop
    mov [r14+rbx*8-4],ecx
    lea eax,[rcx-1]
    jmp .Ldag_push
.Ldag_finish:
    mov byte ptr [r13+rdi],2
    mov [r15+r8*4],edi
    inc r8d
    dec ebx
    jnz .Ldag_top
    jmp .Ldag_root

# Every child now precedes its parent. Snapshot just the direct bits
# before OR-ing child rows into the parent. Merged descendants are never
# revisited in the same row.
.Ldag_expand:
    cmp r8,r11
    jne .Lgraph_bad
    lea r13,[rip+.Ldag_direct]
    lea r14,[r11+63]
    shr r14,6
    xor ebp,ebp
.Ldag_row:
    mov ebx,[r15+rbp*4]
    shl rbx,ROW_SHIFT
    add rbx,r12
    mov rdi,r13
    mov rsi,rbx
    mov rcx,r14
    rep movsq
    xor r8d,r8d
.Ldag_word:
    mov r9,[r13+r8*8]
.Ldag_bit:
    test r9,r9
    jz .Ldag_advance
    bsf rax,r9
    mov rdx,r8
    shl rdx,6
    add rdx,rax
    cmp rdx,r11
    jae .Lgraph_bad
    shl rdx,ROW_SHIFT
    add rdx,r12
    lea rax,[r9-1]
    and r9,rax
    xor ecx,ecx
.Ldag_merge:
    mov rax,[rdx+rcx*8]
    or [rbx+rcx*8],rax
    inc ecx
    cmp rcx,r14
    jb .Ldag_merge
    jmp .Ldag_bit
.Ldag_advance:
    inc r8d
    cmp r8,r14
    jb .Ldag_word
    inc ebp
    cmp rbp,r11
    jb .Ldag_row
    xor eax,eax
    jmp .Lgraph_return
