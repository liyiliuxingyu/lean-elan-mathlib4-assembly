# SPDX-License-Identifier: Apache-2.0
# Read-only v5 metadata shared by theorem checks within one import graph.
# The bucket is a shortlist only. Never trust serialized Name hashes.
# A record stores { next, module, one-based ordinal, hash } as four u32.
# Zero means no link. All nodes are constructed here, not mapped from disk.
.ifndef CACHE_NAME_BITS
.equ CACHE_NAME_BITS,32
.endif
.if CACHE_NAME_BITS < 0 || CACHE_NAME_BITS > 32
    .error "invalid name index width"
.endif
.bss
.balign 8
.Lcx_heads: .skip 8
.Lcx_nodes: .skip 8
.Lcx_mask: .skip 8
.text
.Lcx_hash:
    sub rsp,8
    call mathlib_olean_leaf_hash
    add rsp,8
.if CACHE_NAME_BITS < 32
    and eax,(1<<CACHE_NAME_BITS)-1
.endif
    ret

# At most one graph per process. --batch has no dependencies and never
# takes this path. A failed allocation or invalid name leaves the original
# lookup path active. Only publish the head table after a complete build.
.Lcx_prepare:
.ifdef CACHE_LINEAR
    ret
.endif
    cmp qword ptr [rip+.Lnmodules],2
    jb .Lcx_none
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp,24
    lea r12,[rip+.Lmodules+MODULE_VIEW]
    xor ebx,ebx
    xor esi,esi
.Lcx_count:
    add rsi,[r12+VIEW_COUNT]
    jc .Lcx_done
    cmp rsi,0x1000000
    ja .Lcx_done
    add r12,MODULE_BYTES
    inc ebx
    cmp rbx,[rip+.Lnmodules]
    jb .Lcx_count
    test rsi,rsi
    jz .Lcx_done
    bsr rcx,rsi
    mov r14d,1
    shl r14,cl
    shl rsi,4
    lea rsi,[rsi+r14*8]              # two buckets per power-of-two floor
    mov [rsp],rsi
    mov eax,9
    xor edi,edi
    mov edx,3
    mov r10d,0x22
    mov r8,-1
    xor r9d,r9d
    syscall
    cmp rax,-4095
    jae .Lcx_done
    mov r15,rax
    lea r13,[rax+r14*8]
    mov [rip+.Lcx_nodes],r13
    lea r14,[r14*2-1]
    mov [rip+.Lcx_mask],r14
    xor ebx,ebx
    lea r12,[rip+.Lmodules+MODULE_VIEW]
    mov dword ptr [rsp+8],0
.Lcx_module:
    xor ebp,ebp
.Lcx_add:
    cmp rbp,[r12+VIEW_COUNT]
    jae .Lcx_next
    mov rax,[r12+VIEW_NAMES]
    mov rsi,[rax+rbp*8]
    cmp rsi,1
    je .Lcx_discard
    mov rdi,r12
    lea rdx,[rip+.Lvp_name]
    mov ecx,VP_NAME_MAX
    call mathlib_olean_name_format
    test eax,eax
    jle .Lcx_discard
    mov esi,eax
    lea rdi,[rip+.Lvp_name]
    call .Lcx_hash
    mov [r13+12],eax
    and eax,r14d
    mov edx,[r15+rax*4]
    mov [r13],edx
    mov [r13+4],ebx
    inc ebp
    mov [r13+8],ebp
    mov ecx,[rsp+8]
    inc ecx
    mov [rsp+8],ecx
    mov [r15+rax*4],ecx
    add r13,16
    jmp .Lcx_add
.Lcx_next:
    add r12,MODULE_BYTES
    inc ebx
    cmp rbx,[rip+.Lnmodules]
    jb .Lcx_module
    mov [rip+.Lcx_heads],r15
    jmp .Lcx_done
.Lcx_discard:
    mov rdi,r15
    mov rsi,[rsp]
    mov eax,11
    syscall
    mov qword ptr [rip+.Lcx_nodes],0
.Lcx_done:
.ifdef CACHE_INDEX_REQUIRED
    # Test builds must really use the index on a nonempty multi-module graph.
    cmp qword ptr [rip+.Lcx_heads],0
    je .Lbad
.endif
    add rsp,24
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
.Lcx_none:
    ret

# R14 = originating view, RSI = checked serialized Name, EAX = rendered
# length, RDX = result slot, ECX = allow external references. Return the
# one-based provider module or zero. A backlink can only match locally.
.Lcx_find:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp,72
    mov [rsp+32],rdx
    mov [rsp+40],rsi
    mov [rsp+48],ecx
    mov [rsp+52],eax
    mov esi,eax
    lea rdi,[rip+.Lname_space]
    call .Lcx_hash
    mov ebp,eax
    and eax,[rip+.Lcx_mask]
    mov rcx,[rip+.Lcx_heads]
    mov ebx,[rcx+rax*4]
    mov [rsp+56],ebx
    lea rax,[rip+.Lmodules+MODULE_VIEW]
    mov r12,r14
    sub r12,rax
    shr r12,9
    mov r15,[rip+.Lcx_nodes]
    xor r13d,r13d
.Lcx_local:
    test ebx,ebx
    jz .Lcx_local_end
    mov ecx,1
    charge_scan .Lcx_bad
    dec ebx
    shl rbx,4
    lea rcx,[r15+rbx]
    mov ebx,[rcx]
    cmp [rcx+12],ebp
    jne .Lcx_local
    cmp [rcx+4],r12d
    jne .Lcx_local
    mov eax,[rcx+8]
    mov rdx,[r14+VIEW_NAMES]
    mov rdx,[rdx+rax*8-8]
    cmp rdx,[rsp+40]
    jne .Lcx_local
    test r13d,r13d
    jnz .Lcx_bad
    mov r13d,eax
    jmp .Lcx_local
.Lcx_local_end:
    test r13d,r13d
    jz .Lcx_imports
    mov rdi,r14
    lea rsi,[r13-1]
    mov rdx,[rsp+32]
    call mathlib_olean_record
    cmp eax,1
    jne .Lcx_bad
    lea eax,[r12+1]
    jmp .Lcx_return

.Lcx_imports:
    cmp dword ptr [rsp+48],0
    je .Lcx_bad
    external_name [rsp+52],.Lcx_bad
    mov ebx,[rsp+56]
    lea r14,[rip+.Lgraph]
    shl r12,ROW_SHIFT
    add r14,r12
.Lcx_cross:
    test ebx,ebx
    jz .Lcx_found
    mov ecx,1
    charge_scan .Lcx_bad
    dec ebx
    shl rbx,4
    lea rdx,[r15+rbx]
    mov ebx,[rdx]
    cmp [rdx+12],ebp
    jne .Lcx_cross
    mov r12d,[rdx+4]
    bt qword ptr [r14],r12
    jnc .Lcx_cross
    mov rax,r12
    shl rax,9
    lea rdi,[rip+.Lmodules+MODULE_VIEW]
    add rdi,rax
    mov ecx,[rdx+8]
    lea rsi,[rip+.Lname_space]
    mov rdx,rsp
    call mathlib_olean_lookup_ordinal
    test eax,eax
    js .Lcx_bad
    jz .Lcx_cross
    test r13d,r13d                     # reject ambiguous providers
    jnz .Lcx_ambiguous
    lea r13d,[r12+1]
    mov rdx,[rsp+32]
    resolution_copy rdx,rsp
    jmp .Lcx_cross
.Lcx_found:
    lea r11,[rip+.Lwhy_unresolved]     # used only on a zero return value
    mov eax,r13d
    jmp .Lcx_return
.Lcx_ambiguous:
    lea r11,[rip+.Lwhy_ambiguous]
    xor eax,eax
    jmp .Lcx_return
.Lcx_bad:
    lea r11,[rip+.Lwhy_resolution]
    xor eax,eax
.Lcx_return:
    add rsp,72
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret
