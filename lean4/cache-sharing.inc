# SPDX-License-Identifier: Apache-2.0
# Reuse a successfully decoded node only in the same .Lverify invocation.
# Key: exact view, serialized address, remaining syntax depth. A result owns
# one extra reference until the frame returns. Never memoize inference,
# conversion, failures, record field exploration or an incomplete node.
.equ XC_BASE,WHY_VIEW+8
.if XC_BASE+8 > FRAME_SIZE
.error "sharing scope exceeds verification frame"
.endif
.ifndef XC_MAX
.equ XC_MAX,16384
.endif
.ifndef XC_BUCKETS
.equ XC_BUCKETS,4096
.endif
.if (XC_MAX < 1) || (XC_MAX > 16384)
.error "invalid expression cache capacity"
.endif
.if (XC_BUCKETS < 1) || (XC_BUCKETS > 4096) || (XC_BUCKETS & (XC_BUCKETS-1))
.error "expected a power of two for the expression cache"
.endif
.bss
.balign 8
.Lxc_count: .skip 8
.Lxc_heads: .skip 4*XC_BUCKETS
.Lxc_items: .skip 32*XC_MAX
.text

.macro xc_bucket index
    mov \index,rdi
    shr \index,3
    imul \index,\index,0x45d9f3b
    shr \index,12
    and \index,XC_BUCKETS-1
.endm

# Heads are one-based indices. Unwind in reverse, including on failure, so a
# nested declaration restores every bucket exactly as its parent left it.
.Lxc_release:
    mov rax,[rip+.Lxc_count]
    cmp rax,[rbp+XC_BASE]
    je .Lxc_empty
    dec rax
    mov [rip+.Lxc_count],rax
    shl rax,5
    lea r8,[rip+.Lxc_items]
    add r8,rax
    mov rdi,[r8]
    xc_bucket r10
    lea r9,[rip+.Lxc_heads]
    mov eax,[r8+20]
    mov [r9+r10*4],eax
    mov rdi,[r8+24]
    push rbp
    call lean_dec
    pop rbp
    jmp .Lxc_release
.Lxc_empty:
    ret

.Lexpression:
    test esi,esi
    jz .Llimit
    test r15d,r15d
    jz .Llimit
    cmp rbp,[rip+.Llc_active]
    jne .Ldecode_node
    cmp qword ptr [rip+.Lchecking_field],0
    jne .Ldecode_node
    xc_bucket r10
    lea r9,[rip+.Lxc_heads]
    mov eax,[r9+r10*4]
    mov ecx,6
.Lxc_find:
    cmp rax,[rbp+XC_BASE]
    jbe .Lxc_miss
    dec eax
    shl eax,5
    lea r8,[rip+.Lxc_items]
    add r8,rax
    cmp rdi,[r8]
    jne .Lxc_other
    cmp r14,[r8+8]
    jne .Lxc_other
    cmp esi,[r8+16]
    jne .Lxc_other
    dec r15d
    mov rdi,[r8+24]
    push rdi
    call lean_inc
    pop rax
    ret
.Lxc_other:
    mov eax,[r8+20]
    dec ecx
    jnz .Lxc_find
.Lxc_miss:
    cmp qword ptr [rip+.Lxc_count],XC_MAX
    jae .Ldecode_node
    push rdi
    push rsi
    push r10
    call .Ldecode_node
    pop r10
    pop rsi
    pop rdi
    test rax,rax
    jz .Lxc_done
    mov rcx,[rip+.Lxc_count]
    cmp rcx,XC_MAX
    jae .Lxc_done
    lea r9,[rip+.Lxc_heads]
    mov r11d,[r9+r10*4]
    lea r8,[rip+.Lxc_items]
    mov rdx,rcx
    shl rdx,5
    add r8,rdx
    mov [r8],rdi
    mov [r8+8],r14
    mov [r8+16],esi
    mov [r8+20],r11d
    mov [r8+24],rax
    inc rcx
    mov [rip+.Lxc_count],rcx
    mov [r9+r10*4],ecx
    mov rdi,rax
    push rax
    call lean_inc
    pop rax
.Lxc_done:
    ret
