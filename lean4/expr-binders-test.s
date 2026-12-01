# SPDX-License-Identifier: Apache-2.0
# Standalone traversal, ownership, list-layout and OOM controls.
.intel_syntax noprefix
.data
.balign 8
.macro header rc, fields, tag
    .long \rc
    .short 0
    .byte \fields, \tag
.endm
.Lname_a: header 0, 2, 1
    .quad 1, 1, 0
.Lname_b: header 0, 2, 1
    .quad 1, 1, 0
.Lname_c: header 0, 2, 1
    .quad 1, 1, 0
.Lleaf: header 0, 1, 0
    .quad 1, 0
.Lforall1: header 0, 3, 7
    .quad .Lname_a, .Lleaf, .Lleaf, 0, 0
.Lforall2: header 0, 3, 7
    .quad .Lname_b, .Lleaf, .Lforall1, 0, 0
.Lmetadata: header 0, 2, 10
    .quad 1, .Lforall2, 0
.Lmixed: header 0, 3, 7
    .quad .Lname_c, .Lleaf, .Lmetadata, 0, 0
.Louter: header 0, 2, 10
    .quad 1, .Lmixed, 0
.Lbig: header 3, 0, 250

.section .data.rel.ro
.Ltwo_names: .quad .Lname_b, .Lname_a
.Lone_name: .quad .Lname_c
.bss
.balign 8
.Ldeep: .skip 4096*48
.Lcells: .skip 4096*24
.Lused: .skip 8
.Lheartbeat: .skip 8
.Lcold_inc: .skip 8
.Lcold_dec: .skip 8
.Lbig_eq: .skip 8
.Lbig_sub: .skip 8
.Loom: .skip 8

.text
.globl _start
.type _start,@function
_start:
    mov ebp, 1
    cmp qword ptr [rsp], 1
    jne .Loom_control
    xor r12d, r12d
.Ltag:
    cmp r12d, 7
    je .Lnext_tag
    cmp r12d, 10
    je .Lnext_tag
    mov [rip + .Lleaf + 7], r12b
    lea rdi, [rip + .Lleaf]
    call l_Lean_Expr_getForallBody
    lea rdx, [rip + .Lleaf]
    cmp rax, rdx
    jne .Lfail
    lea rdi, [rip + .Lleaf]
    call l_Lean_Expr_getNumHeadForalls
    cmp rax, 1
    jne .Lfail
    lea rdi, [rip + .Lleaf]
    call l_Lean_Expr_getForallBinderNames
    cmp rax, 1
    jne .Lfail
.Lnext_tag:
    inc r12d
    cmp r12d, 12
    jb .Ltag
    mov byte ptr [rip + .Lleaf + 7], 0

    inc ebp
    lea rdi, [rip + .Louter]
    call l_Lean_Expr_consumeMData
    lea rdx, [rip + .Lmixed]
    cmp rax, rdx
    jne .Lfail
    lea rdi, [rip + .Louter]
    call l_Lean_Expr_getForallBody
    lea rdx, [rip + .Louter]
    cmp rax, rdx
    jne .Lfail
    lea rdi, [rip + .Lmixed]
    call l_Lean_Expr_getForallBody
    lea rdx, [rip + .Lmetadata]
    cmp rax, rdx
    jne .Lfail
    lea rdi, [rip + .Louter]
    call l_Lean_Expr_getNumHeadForalls___boxed
    cmp rax, 7
    jne .Lfail

    inc ebp
    xor r12d, r12d
.Lsmall_bound:
    lea rdi, [r12*2 + 1]
    lea rsi, [rip + .Lforall2]
    call l_Lean_Expr_getForallBodyMaxDepth
    lea rdx, [rip + .Lleaf]
    cmp r12d, 2
    jae .Lbound_result
    lea rdx, [rip + .Lforall1]
    test r12d, r12d
    jnz .Lbound_result
    lea rdx, [rip + .Lforall2]
.Lbound_result:
    cmp rax, rdx
    jne .Lfail
    inc r12d
    cmp r12d, 5
    jb .Lsmall_bound
    lea rdi, [rip + .Lbig]
    lea rsi, [rip + .Lforall2]
    call l_Lean_Expr_getForallBodyMaxDepth___boxed
    lea rdx, [rip + .Lleaf]
    cmp rax, rdx
    jne .Lfail
    cmp qword ptr [rip + .Lbig_eq], 1
    jne .Lfail
    cmp qword ptr [rip + .Lbig_sub], 1
    jne .Lfail
    cmp dword ptr [rip + .Lbig], 2
    jne .Lfail

    inc ebp
    lea rdi, [rip + .Lforall2]
    call l_Lean_Expr_getForallBinderNames
    lea rdx, [rip + .Ltwo_names]
    mov ecx, 2
    call .Lcheck_names
    cmp qword ptr [rip + .Lheartbeat], 2
    jne .Lfail
    lea rdi, [rip + .Lmixed]
    call l_Lean_Expr_getForallBinderNames___boxed
    lea rdx, [rip + .Lone_name]
    mov ecx, 1
    call .Lcheck_names
    cmp qword ptr [rip + .Lheartbeat], 3
    jne .Lfail
    lea rdi, [rip + .Louter]
    call l_Lean_Expr_getForallBinderNames
    cmp rax, 1
    jne .Lfail

    inc ebp
    mov dword ptr [rip + .Lleaf], -1
    mov dword ptr [rip + .Lforall2], 1
    lea rdi, [rip + .Lforall2]
    call l_Lean_Expr_getForallBody___boxed
    lea rdx, [rip + .Lleaf]
    cmp rax, rdx
    jne .Lfail
    cmp dword ptr [rip + .Lleaf], -2
    jne .Lfail
    cmp qword ptr [rip + .Lcold_inc], 1
    jne .Lfail
    cmp qword ptr [rip + .Lcold_dec], 1
    jne .Lfail
    mov dword ptr [rip + .Lleaf], 0
    mov dword ptr [rip + .Lforall2], 0
    mov dword ptr [rip + .Louter], 2
    lea rdi, [rip + .Louter]
    call l_Lean_Expr_consumeMData___boxed
    lea rdx, [rip + .Lmixed]
    cmp rax, rdx
    jne .Lfail
    cmp dword ptr [rip + .Louter], 1
    jne .Lfail
    mov dword ptr [rip + .Louter], 0

    inc ebp
    mov qword ptr [rip + .Lused], 0
    mov qword ptr [rip + .Lheartbeat], 0
    lea rdi, [rip + .Ldeep]
    lea rdx, [rip + .Lleaf]
    mov ecx, 4096
.Ldeep_link:
    mov byte ptr [rdi + 6], 3
    mov byte ptr [rdi + 7], 7
    lea rax, [rip + .Lname_a]
    mov [rdi + 8], rax
    mov [rdi + 16], rdx
    mov [rdi + 24], rdx
    mov rdx, rdi
    add rdi, 48
    dec ecx
    jnz .Ldeep_link
    mov r12, rdx
    mov rdi, r12
    call l_Lean_Expr_getNumHeadForalls
    cmp rax, 8193
    jne .Lfail
    mov rdi, r12
    call l_Lean_Expr_getForallBody
    lea rdx, [rip + .Lleaf]
    cmp rax, rdx
    jne .Lfail
    mov rdi, r12
    call l_Lean_Expr_getForallBinderNames
    xor ecx, ecx
.Ldeep_names:
    cmp ecx, 4096
    je .Ldeep_end
    cmp word ptr [rax + 6], 0x0102
    jne .Lfail
    lea rdx, [rip + .Lname_a]
    cmp [rax + 8], rdx
    jne .Lfail
    mov rax, [rax + 16]
    inc ecx
    jmp .Ldeep_names
.Ldeep_end:
    cmp rax, 1
    jne .Lfail
    cmp qword ptr [rip + .Lheartbeat], 4096
    jne .Lfail
    xor edi, edi
    jmp .Lexit

.Loom_control:
    mov qword ptr [rip + .Loom], 1
    lea rdi, [rip + .Lforall1]
    call l_Lean_Expr_getForallBinderNames
    ud2
.Lfail:
    mov edi, ebp
.Lexit:
    mov eax, 60
    syscall
.size _start, . - _start

.Lcheck_names:
    xor r8d, r8d
.Lname_cell:
    cmp r8d, ecx
    je .Lname_end
    cmp word ptr [rax + 6], 0x0102
    jne .Lfail
    cmp dword ptr [rax], 1
    jne .Lfail
    cmp word ptr [rax + 4], 24
    jne .Lfail
    mov r9, [rdx + r8*8]
    cmp [rax + 8], r9
    jne .Lfail
    mov rax, [rax + 16]
    inc r8d
    jmp .Lname_cell
.Lname_end:
    cmp rax, 1
    jne .Lfail
    ret

.Lcheck_alignment:
    mov rax, rsp
    and eax, 15
    cmp eax, 8
    jne .Lfail
    ret
.globl lean_inc_heartbeat
lean_inc_heartbeat:
    sub rsp, 8
    call .Lcheck_alignment
    add rsp, 8
    inc qword ptr [rip + .Lheartbeat]
    mov eax, 0xdeadbeef
    xor edi, edi
    xor ecx, ecx
    ret
.globl mi_malloc_small
mi_malloc_small:
    sub rsp, 8
    call .Lcheck_alignment
    add rsp, 8
    cmp rdi, 24
    jne .Lfail
    cmp qword ptr [rip + .Loom], 0
    jne .Lzero_allocation
    mov rax, [rip + .Lused]
    lea rcx, [rax + 24]
    cmp rcx, 4096*24
    ja .Lfail
    mov [rip + .Lused], rcx
    lea rcx, [rip + .Lcells]
    add rax, rcx
    ret
.Lzero_allocation:
    xor eax, eax
    ret
.globl lean_internal_panic_out_of_memory
lean_internal_panic_out_of_memory:
    cmp qword ptr [rip + .Loom], 1
    jne .Lfail
    cmp qword ptr [rip + .Lheartbeat], 1
    jne .Lfail
    mov edi, 73
    jmp .Lexit

.globl lean_inc_ref_cold
lean_inc_ref_cold:
    inc qword ptr [rip + .Lcold_inc]
    dec dword ptr [rdi]
    mov eax, 0xdeadbeef
    xor edi, edi
    xor ecx, ecx
    ret
.globl lean_dec_ref_cold
lean_dec_ref_cold:
    inc qword ptr [rip + .Lcold_dec]
    mov eax, 0xdeadbeef
    xor edi, edi
    xor ecx, ecx
    ret
.globl lean_nat_big_eq
lean_nat_big_eq:
    inc qword ptr [rip + .Lbig_eq]
    cmp rsi, 1
    jne .Lfail
    xor eax, eax
    ret
.globl lean_nat_big_sub
lean_nat_big_sub:
    inc qword ptr [rip + .Lbig_sub]
    cmp rsi, 3
    jne .Lfail
    mov rax, -1
    ret
.section .note.GNU-stack,"",@progbits
