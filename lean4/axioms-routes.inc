# SPDX-License-Identifier: Apache-2.0
# All shortest paths to a single axiom, one next-hop ID per record.
# The graph has no incoming edges to theorem rows. Only canonical vertices
# need inverse adjacency. The existing DFS arrays now hold head/temp pairs,
# a queue, a result stream, and distances. The extra array uses 4*E bytes.
.Lroutes:
    mov [rip+wanted], r10d               # axiom slot
    mov ebx, edx                         # destination
    mov esi, [r12-8]                     # stored edge count in the header
    lea esi, [rsi*4+4]
    call .Lallocate
    mov r15, rax                         # predecessors
    mov r8, [rip+dfs_data]               # u32 start, u32 end
    mov r9, [rip+frames]                 # queue
    mov r10, [rip+active]                # distances
    mov edx, [rip+total]
    lea r11, [r9+rdx*4]                  # result
    mov r13, [rip+refs]
    mov rdi, r8
    mov ecx, [rip+nodes]
    xor eax, eax
    rep stosq
    mov rdi, r10
    mov ecx, [rip+total]
    mov eax, -1
    rep stosd

    # Count incoming edges and take prefix sums. Canonical ranges form
    # one contiguous prefix. Filling backwards leaves the starts in place.
    mov eax, [rip+nodes]
    shl eax, 4
    mov ecx, [r12+rax-12]
    xor esi, esi
1:  cmp esi, ecx
    jae 2f
    mov eax, [r13+rsi*4]
    inc dword ptr [r8+rax*8]
    inc esi
    jmp 1b
2:  xor esi, esi
    xor eax, eax
3:  add eax, [r8+rsi*8]
    mov [r8+rsi*8], eax
    mov [r8+rsi*8+4], eax
    inc esi
    cmp esi, [rip+nodes]
    jb 3b
    xor ebp, ebp
.Linvert:
    mov eax, ebp
    shl eax, 4
    mov edi, [r12+rax]
    mov ecx, [r12+rax+4]
1:  cmp edi, ecx
    jae 2f
    mov eax, [r13+rdi*4]
    dec dword ptr [r8+rax*8]
    mov edx, [r8+rax*8]
    mov [r15+rdx*4], ebp
    inc edi
    jmp 1b
2:  inc ebp
    cmp ebp, [rip+nodes]
    jb .Linvert

    # BFS over reversed references produces exact distances, even if
    # several inductive declarations form one cycle.
    mov dword ptr [r10+rbx*4], 0
    mov [r9], ebx
    mov ebp, 1
    xor esi, esi
.Lbfs:
    cmp esi, ebp
    jae .Lchoose
    mov eax, [r9+rsi*4]
    inc esi
    mov ecx, [r8+rax*8]
    mov edx, [r8+rax*8+4]
    mov edi, [r10+rax*4]
    inc edi
1:  cmp ecx, edx
    jae .Lbfs
    mov eax, [r15+rcx*4]
    inc ecx
    cmp dword ptr [r10+rax*4], -1
    jne 1b
    mov [r10+rax*4], edi
    mov [r9+rbp*4], eax
    inc ebp
    jmp 1b

    # Choose the first shortest hop in the original direct-reference
    # order. This agrees with a forward BFS, including equal-length ties.
.Lchoose:
    xor ebp, ebp
    mov r8d, [rip+wanted]
.Lvertex:
    mov eax, ebp
    shl eax, 4
    mov edx, ebx
    cmp ebp, ebx
    je .Lreachable
    mov edi, [r12+rax]
    mov ecx, [r12+rax+4]
    mov edx, -1
    mov esi, -1
1:  cmp edi, ecx
    jae 2f
    mov r9d, [r13+rdi*4]
    inc edi
    cmp [r10+r9*4], esi
    jae 1b
    mov esi, [r10+r9*4]
    mov edx, r9d
    test esi, esi
    jnz 1b
2:  cmp ebp, [rip+nodes]
    jae 3f
    cmp esi, -1
    je 3f
    inc esi
    cmp esi, [r10+rbp*4]
    jne .Lbad
3:  cmp edx, -1
    jne .Lreachable
    bt qword ptr [r14+rax], r8
    jc .Lbad
    jmp .Lsave_hop
.Lreachable:
    bt qword ptr [r14+rax], r8
    jnc .Lbad
.Lsave_hop:
    mov [r11+rbp*4], edx
    inc ebp
    cmp ebp, [rip+total]
    jb .Lvertex
    mov edi, 1
    mov rsi, r11
    lea edx, [rbp*4]
    call .Lsend
    jmp .Lsuccess
