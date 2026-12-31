# SPDX-License-Identifier: Apache-2.0
# Per-root table of completed, closed reference checks. The old local
# table still handles identical serialized lists in one parent scope.
# Here the provider, record identity and structural equality of every
# actual native level are checked. There is no reuse of a rigid-only
# pass or across top-level requests. Checked theorem types still receive
# fresh numbered constants through .Lpublish_checked.
.ifndef DC_MAX
.equ DC_MAX,1024
.endif
.ifndef DC_BUCKETS
.equ DC_BUCKETS,256
.endif
.if (DC_MAX < 0) || (DC_MAX > 4096)
.error "invalid declaration capacity"
.endif
.if (DC_BUCKETS < 1) || (DC_BUCKETS > 1024) || (DC_BUCKETS & (DC_BUCKETS-1))
.error "invalid declaration index"
.endif
.equ DC_PREV,0
.equ DC_VIEW,8
.equ DC_RECORD,16
.equ DC_EXPR,24
.equ DC_DEPTH,32
.equ DC_N,40
.equ DC_ARG,48
.equ DC_BYTES,DC_ARG+8*ST_MAX_U
.bss
.balign 8
.Ldc_local: .skip 8
.Ldc_count: .skip 8
.Ldc_head: .skip 8*DC_BUCKETS
.Ldc_items:
.if DC_MAX
    .skip DC_BYTES*DC_MAX
.endif
.text
.macro dc_slot
    mov rax,[rbp+RESULT_RECORD]
    xor rax,r14
    shr rax,3
    imul rax,rax,0x45d9f3b
    shr rax,12
    and eax,DC_BUCKETS-1
    lea rcx,[rip+.Ldc_head]
    lea rcx,[rcx+rax*8]
.endm

# The ordinary name resolution, reachability, ancestor check and level
# decoding have run. Never take an entry from a less constrained context
# if the caller is already deeper in the declaration chain.
.Ldc_probe:
    cmp byte ptr [rip+.Ldc_local],0
    jne .Ldc_miss
    cmp qword ptr [rbp+NARGS],ST_MAX_U
    ja .Ldc_miss
    push rbx
    push r12
    sub rsp,8
    dc_slot
    mov rbx,[rcx]
.Ldc_more:
    test rbx,rbx
    jz .Ldc_none
    cmp [rbx+DC_VIEW],r14
    jne .Ldc_next
    mov rax,[rbp+RESULT_RECORD]
    cmp [rbx+DC_RECORD],rax
    jne .Ldc_next
    mov eax,[rbp+CANDIDATE]
    cmp eax,[rbx+DC_DEPTH]
    jb .Ldc_next
    mov r12,[rbp+NARGS]
    cmp [rbx+DC_N],r12
    jne .Ldc_next
.Ldc_level:
    test r12,r12
    jz .Ldc_hit
    dec r12
    mov rdi,[rbx+DC_ARG+r12*8]
    mov rsi,[rbp+ARGS+r12*8]
    cmp rdi,rsi
    je .Ldc_level
    call lean_level_eq
    test al,al
    jnz .Ldc_level
.Ldc_next:
    mov rbx,[rbx+DC_PREV]
    jmp .Ldc_more
.Ldc_hit:
    mov rdi,[rbx+DC_EXPR]
    call lean_inc
    mov rax,[rbx+DC_EXPR]
    jmp .Ldc_return
.Ldc_none:
    xor eax,eax
.Ldc_return:
    add rsp,8
    pop r12
    pop rbx
    ret
.Ldc_miss:
    xor eax,eax
    ret

.Ldc_save:
    cmp byte ptr [rip+.Ldc_local],0
    jne .Ldc_full
    cmp qword ptr [rbp+NARGS],ST_MAX_U
    ja .Ldc_full
    cmp qword ptr [rip+.Ldc_count],DC_MAX
    jae .Ldc_full
    push rax
    push rbx
    push r12
    imul rbx,qword ptr [rip+.Ldc_count],DC_BYTES
    lea rcx,[rip+.Ldc_items]
    add rbx,rcx
    mov [rbx+DC_EXPR],rax
    mov rdi,rax
    call lean_inc
    mov [rbx+DC_VIEW],r14
    mov rax,[rbp+RESULT_RECORD]
    mov [rbx+DC_RECORD],rax
    mov eax,[rbp+CANDIDATE]
    mov [rbx+DC_DEPTH],eax
    mov r12,[rbp+NARGS]
    mov [rbx+DC_N],r12
.Ldc_copy:
    test r12,r12
    jz .Ldc_store
    dec r12
    mov rdi,[rbp+ARGS+r12*8]
    mov [rbx+DC_ARG+r12*8],rdi
    call lean_inc
    jmp .Ldc_copy
.Ldc_store:
    dc_slot
    mov rdx,[rcx]
    mov [rbx+DC_PREV],rdx
    mov [rcx],rbx
    inc qword ptr [rip+.Ldc_count]
    pop r12
    pop rbx
    pop rax
.Ldc_full:
    ret

.Ldc_clear:
    cmp qword ptr [rip+.Ldc_count],0
    je .Ldc_full
    push rbx
    push r12
    sub rsp,8
    lea rdi,[rip+.Ldc_head]
    mov ecx,DC_BUCKETS
    xor eax,eax
    rep stosq
.Ldc_unwind:
    dec qword ptr [rip+.Ldc_count]
    imul rbx,qword ptr [rip+.Ldc_count],DC_BYTES
    lea rax,[rip+.Ldc_items]
    add rbx,rax
    mov rdi,[rbx+DC_EXPR]
    call lean_dec
    mov r12,[rbx+DC_N]
.Ldc_drop:
    test r12,r12
    jz .Ldc_dropped
    dec r12
    mov rdi,[rbx+DC_ARG+r12*8]
    call lean_dec
    jmp .Ldc_drop
.Ldc_dropped:
    cmp qword ptr [rip+.Ldc_count],0
    jne .Ldc_unwind
    add rsp,8
    pop r12
    pop rbx
    ret
