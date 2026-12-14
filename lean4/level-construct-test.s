# SPDX-License-Identifier: Apache-2.0
# Freestanding integration test. Uses the product allocator, not test stubs.
.intel_syntax noprefix
.text
.macro expect reg, value
    movabs rdx, \value
    cmp \reg, rdx
    jne .Lfail
.endm
.macro live count
    call asm_live_objects
    cmp rax, \count
    jne .Lfail
.endm
.globl _start
_start:
    mov edi, 1
    call lean_level_mk_zero
    cmp rax, 1
    jne .Lfail
    mov rdi, rax
    call l_Lean_Level_data___override___boxed
    cmp qword ptr [rax+8], 2221
    jne .Lfail
    mov rdi, rax
    call l_Lean_Level_Data_hash___boxed
    cmp qword ptr [rax+8], 2221
    jne .Lfail
    mov rdi, rax
    call lean_dec_ref_cold
    live 0

    call lean_get_heartbeat
    mov rbp, rax
    mov edi, 1
    call lean_level_mk_param
    expect [rax], 0x0401001800000001
    expect [rax+16], 0x0000000241ead3a2
    mov r12, rax
    mov edi, 1
    call l_Lean_mkLevelMVar
    expect [rax], 0x0501001800000001
    expect [rax+16], 0x000000017c1f7645
    mov r13, rax
    mov rdi, r12
    mov rsi, r13
    call l_Lean_Level_max___override
    expect [rax], 0x0202002000000001
    expect [rax+24], 0x00000103acb656fb
    cmp [rax+8], r12
    jne .Lfail
    cmp [rax+16], r13
    jne .Lfail
    # Pass two references to the same child to imax.
    mov r14, rax
    mov rdi, rax
    call lean_inc_ref
    mov rdi, r14
    mov rsi, r14
    call lean_level_mk_imax
    expect [rax], 0x0302002000000001
    expect [rax+24], 0x000002034854e7b6
    cmp dword ptr [r14], 2
    jne .Lfail
    mov rdi, rax
    call lean_level_mk_succ
    expect [rax], 0x0101001800000001
    expect [rax+16], 0x00000303abb0548c
    mov r15, rax
    call lean_get_heartbeat
    sub rax, rbp
    cmp rax, 15
    jne .Lfail
    live 5
    mov rdi, r15
    call l_Lean_Level_data___override___boxed
    expect [rax+8], 0x00000303abb0548c
    mov rdi, rax
    call l_Lean_Level_Data_depth___boxed
    cmp eax, 7
    jne .Lfail
    live 0

    movabs rdi, 0x1122334455667788
    mov esi, 0x1ffffff              # boxed 2^24-1
    mov edx, 1
    mov ecx, 1
    call l_Lean_Level_mkData
    expect [rax+8], 0xffffff0355667788
    mov rdi, rax
    mov esi, 3
    mov edx, 1
    mov ecx, 3
    call l_Lean_Level_mkData___boxed
    expect [rax+8], 0x0000010255667788
    mov r12, rax
    mov rdi, rax
    call lean_inc_ref
    mov rdi, r12
    mov rsi, r12
    call l_Lean_instBEqData___boxed
    cmp eax, 3
    jne .Lfail
    live 0

    # A real 65,536-node unary spine must release completely on the last drop.
    call lean_get_heartbeat
    mov rbp, rax
    mov r12d, 65536
    mov eax, 1
.Lchain:
    mov rdi, rax
    call lean_level_mk_succ
    dec r12d
    jnz .Lchain
    mov r15, rax
    mov rdi, [rax+16]
    call l_Lean_Level_Data_depth
    cmp eax, 65536
    jne .Lfail
    call lean_get_heartbeat
    sub rax, rbp
    cmp rax, 196607
    jne .Lfail
    live 65536
    mov rdi, r15
    call lean_dec_ref_cold
    live 0

    # Too-deep inputs get the default data value and emit one diagnostic.
    mov edi, 123
    mov esi, 0x2000001
    mov edx, 1
    xor ecx, ecx
    call l_Lean_Level_mkData
    cmp qword ptr [rax+8], 0
    jne .Lfail
    cmp dword ptr [rax], 0
    jne .Lfail
    live 0
    xor edi, edi
    jmp .Lexit
.Lfail:
    mov edi, 1
.Lexit:
    mov eax, 60
    syscall
.section .note.GNU-stack,"",@progbits
