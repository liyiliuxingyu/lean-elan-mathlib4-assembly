# SPDX-License-Identifier: Apache-2.0
# Inspect expression edges only. Every address is checked against the mapped
# parts before a slot in the side table is indexed. No recursive host calls.
# Shared children contribute once per root; a back edge is an error.
.include "catalog_layout.inc"

.equ VE_LIMIT, 268435456
.equ VE_MAX_DEPTH, 65536
.equ VE_HOST, 0
.equ VE_MEMO, 8
.equ VE_CEILING, 16
.equ VE_RANGE, 24
.equ VE_NEXT, 28
.equ VE_LAST, 29
.equ VE_BINDS, 30
.equ VE_BYTES, 32

.bss
.balign 8
.Lve_arena: .skip A_BYTES
.Lve_epoch: .long 0
.Lve_sorry: .long 0
.Lve_type_nodes: .quad 0
.Lve_type_sorry: .quad 0
.Lve_proof_nodes: .quad 0
.Lve_proof_sorry: .quad 0
.Lve_frames: .skip VE_BYTES*VE_MAX_DEPTH
.Lve_top:

.section .rodata
# First and last Expr field offsets, and whether the last field binds a
# variable. Tags: bvar, fvar, mvar, sort, const, app, lam, forall, let,
# lit, mdata, proj. Non-expressions (levels, metadata, etc.) are opaque.
.Lve_first: .byte 0,0,0,0,0,8,16,16,16,0,16,24
.Lve_last:  .byte 0,0,0,0,0,16,24,24,32,0,16,24
.Lve_binds: .byte 0,0,0,0,0,0,1,1,1,0,0,0
.Lve_none: .asciz "-\t-"
.Lve_overflow: .asciz "mathlib-v5: expression traversal limit or allocation failure\n"

.text
# One reusable unsigned 64-bit memo per aligned slot, keyed by (saved
# address - first base). High word = root number, low word = range of
# loose bound variables. The sentinel -1 marks an unfinished ancestor.
.Lve_prepare:
    mov rax,[rip+.Lvp_end]
    mov rsi,[rax-VP_WIDTH+VP_BASE]
    add rsi,[rax-VP_WIDTH+VP_SIZE]
    jc .Lvp_bad
    sub rsi,[rip+.Lvp_regions+VP_BASE]
    jc .Lvp_bad
    cmp rsi,VE_LIMIT
    ja .Lve_limit
    lea rdi,[rip+.Lve_arena]
    mov qword ptr [rdi+A_USED],0
    call catalog_extend
    test rax,rax
    jz .Lve_limit
    ret
.Lve_limit:
    lea rsi,[rip+.Lve_overflow]
    jmp .Lvp_fatal

# RAX = serialized root; return RAX = distinct nodes, RDX = mentions sorryAx.
# For a closed constant, both the type and any theorem value must be closed.
.Lve_graph:
    push r12
    push r13
    push r14
    push r15
    mov r12,rax
    inc dword ptr [rip+.Lve_epoch]
    jnz .Lve_fresh
    mov rdi,[rip+.Lve_arena+A_DATA]
    mov rcx,[rip+.Lve_arena+A_CAP]
    shr rcx,3
    xor eax,eax
    rep stosq
    inc dword ptr [rip+.Lve_epoch]
.Lve_fresh:
    mov dword ptr [rip+.Lve_sorry],0
    lea r13,[rip+.Lve_frames]
    xor r15d,r15d

.Lve_visit:
    mov rax,r12
    call .Lvp_expr
    mov r14,r12
    sub r14,[rip+.Lvp_regions+VP_BASE]
    add r14,[rip+.Lve_arena+A_DATA]
    mov edx,[rip+.Lve_epoch]
    cmp [r14+4],edx
    jne .Lve_new
    mov edx,[r14]
    cmp edx,-1
    je .Lvp_bad
    jmp .Lve_return
.Lve_new:
    mov [r14+4],edx
    mov dword ptr [r14],-1
    inc r15
.ifdef V5_DIRECT_REFS
    # Expr.foldConsts visits the projected type name before the expression.
    cmp esi,11
    jne .Lve_not_projection
    push rax
    push r11
    mov r8,[rax+8]
    call .Lvd_capture
    pop r11
    pop rax
    mov esi,11
.Lve_not_projection:
.endif
    test esi,esi
    jz .Lve_bvar
    cmp esi,3
    jb .Lvp_bad                         # fvar / mvar
    cmp esi,4
    je .Lve_const
    lea rcx,[rip+.Lve_first]
    movzx edx,byte ptr [rcx+rsi]
    test edx,edx
    jz .Lve_leaf
    lea rcx,[rip+.Lve_top]
    cmp r13,rcx
    jae .Lve_limit
    mov [r13+VE_HOST],rax
    mov [r13+VE_MEMO],r14
    mov rcx,[r11+VP_BASE]
    add rcx,[r11+VP_SIZE]
    mov [r13+VE_CEILING],rcx
    mov dword ptr [r13+VE_RANGE],0
    mov [r13+VE_NEXT],dl
    lea rcx,[rip+.Lve_last]
    mov cl,[rcx+rsi]
    mov [r13+VE_LAST],cl
    lea rcx,[rip+.Lve_binds]
    mov cl,[rcx+rsi]
    mov [r13+VE_BINDS],cl
    add r13,VE_BYTES
.Lve_child:
    movzx eax,byte ptr [r13-VE_BYTES+VE_NEXT]
    mov r12,[r13-VE_BYTES+VE_HOST]
    mov r12,[r12+rax]
    cmp r12,[r13-VE_BYTES+VE_CEILING]
    jae .Lvp_bad                         # no forward reference to a later part
    jmp .Lve_visit
.Lve_bvar:
    mov rdx,[rax+8]
    test dl,1
    jz .Lvp_bad
    shr rdx,1
    cmp rdx,VE_MAX_DEPTH
    jae .Lvp_bad
    inc edx
    jmp .Lve_finish
.Lve_const:
    mov r8,[rax+8]
.ifdef V5_DIRECT_REFS
    call .Lvd_capture
    jmp .Lve_leaf
.else
    call .Lvp_render
    cmp qword ptr [rip+.Lvp_name_size],7
    jne .Lve_leaf
    mov rax,0x0078417972726f73           # ASCII "sorryAx" and terminator
    cmp [rip+.Lvp_name],rax
    jne .Lve_leaf
    mov dword ptr [rip+.Lve_sorry],1
.endif
.Lve_leaf:
    xor edx,edx
.Lve_finish:
    mov [r14],edx
.Lve_return:
    lea rcx,[rip+.Lve_frames]
    cmp r13,rcx
    je .Lve_end
    mov al,[r13-VE_BYTES+VE_NEXT]
    cmp al,[r13-VE_BYTES+VE_LAST]
    je .Lve_body
    cmp edx,[r13-VE_BYTES+VE_RANGE]
    jbe 1f
    mov [r13-VE_BYTES+VE_RANGE],edx
1:  add byte ptr [r13-VE_BYTES+VE_NEXT],8
    jmp .Lve_child
.Lve_body:
    sub r13,VE_BYTES
    test edx,edx
    jz 1f
    movzx eax,byte ptr [r13+VE_BINDS]
    sub edx,eax
1:  cmp edx,[r13+VE_RANGE]
    cmovb edx,[r13+VE_RANGE]
    mov r14,[r13+VE_MEMO]
    jmp .Lve_finish
.Lve_end:
    test edx,edx
    jnz .Lvp_bad
    mov rax,r15
    mov edx,[rip+.Lve_sorry]
    pop r15
    pop r14
    pop r13
    pop r12
    ret

.Lve_record:
    mov rax,[rip+.Lvp_type]
    call .Lve_graph
    mov [rip+.Lve_type_nodes],rax
    mov [rip+.Lve_type_sorry],rdx
    mov rax,[rip+.Lvp_proof]
    test rax,rax
    jz .Lve_restore
    call .Lve_graph
    mov [rip+.Lve_proof_nodes],rax
    mov [rip+.Lve_proof_sorry],rdx
.Lve_restore:
    # Constant names in the graph used the shared name buffer.
    mov rax,[rip+.Lvp_names]
    mov r8,[rax+rbp*8]
    jmp .Lvp_render

.Lve_print:
    vp_emit .Lvp_field
    mov rax,[rip+.Lve_type_nodes]
    call .Lvp_uint
    vp_emit .Lvp_field
    mov rax,[rip+.Lve_type_sorry]
    call .Lvp_uint
    vp_emit .Lvp_field
    cmp qword ptr [rip+.Lvp_proof],0
    je .Lve_absent
    mov rax,[rip+.Lve_proof_nodes]
    call .Lvp_uint
    vp_emit .Lvp_field
    mov rax,[rip+.Lve_proof_sorry]
    call .Lvp_uint
    jmp .Lvp_newline
.Lve_absent:
    vp_emit .Lve_none
    jmp .Lvp_newline
