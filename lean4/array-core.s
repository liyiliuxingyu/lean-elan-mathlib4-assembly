# SPDX-License-Identifier: Apache-2.0
# Lean 4.19.0: runtime/object.cpp, include/lean/lean.h,
# Init/Data/List/ToArrayImpl.lean and Init/Data/Array/Basic.lean.
# Consuming Array and List entry points.  All loops use constant stack space.
.intel_syntax noprefix
.text

.macro start fn
.globl \fn
.type \fn,@function
\fn:
    .cfi_startproc
.endm
.macro finish fn
    .cfi_endproc
.size \fn,.-\fn
.endm
.macro save reg
    push \reg
    .cfi_adjust_cfa_offset 8
    .cfi_rel_offset \reg,0
.endm
.macro restore reg
    pop \reg
    .cfi_restore \reg
    .cfi_adjust_cfa_offset -8
.endm

# Inputs are valid Lean objects.  Negative RC encodes a shared atomic count.
# .Lhold preserves all registers (including RDI).
.Lhold:
    test dil, 1
    jnz .Lret
    cmp dword ptr [rdi], 0
    jl .Lhold_mt
    je .Lret
    inc dword ptr [rdi]
.Lret:
    ret
.Lhold_mt:
    lock sub dword ptr [rdi], 1
    ret
.Ldrop:
    test dil, 1
    jnz .Lret
    cmp dword ptr [rdi], 1
    jg .Ldrop_st
    cmp dword ptr [rdi], 0
    je .Lret
    jmp lean_dec_ref_cold@PLT
.Ldrop_st:
    dec dword ptr [rdi]
    ret

# .Lalloc(size, capacity).  Do the overflow check BEFORE computing bytes.
# Large objects use the 24-byte header and do not cost a heartbeat.
start lean_alloc_array
.Lalloc:
    movabs rax, 0x1ffffffffffffffc
    cmp rsi, rax
    ja lean_internal_panic_out_of_memory@PLT
    cmp rdi, rsi
    ja lean_internal_panic_out_of_memory@PLT
    sub rsp, 24
    .cfi_adjust_cfa_offset 24
    mov [rsp], rdi
    mov [rsp+8], rsi
    lea rdi, [rsi*8+24]
    call lean_alloc_object@PLT
    movabs rcx, 0xf600000000000001   # LeanArray, RC=1, m_cs_sz=0
    mov [rax], rcx
    mov rcx, [rsp]
    mov [rax+8], rcx
    mov rcx, [rsp+8]
    mov [rax+16], rcx
    add rsp, 24
    .cfi_adjust_cfa_offset -24
    ret
finish lean_alloc_array

# A canonical heap Nat is at least 2^63.  Even a single pointer per
# element would overflow the address space.  Never truncate the length.
start lean_mk_array
    test dil, 1
    jz lean_internal_panic_out_of_memory@PLT
    save rbx
    save r12
    save r13
    mov rbx, rsi
    shr rdi, 1
    mov r12, rdi
    mov rsi, rdi
    call .Lalloc
    mov r13, rax
    test r12, r12
    jnz .Lfill
    mov rdi, rbx
    call .Ldrop                     # no slot owns the supplied value
    jmp .Lfilled
.Lfill:
    lea rdi, [rax+24]
    mov rcx, r12
    mov rax, rbx
    rep stosq
    test bl, 1
    jnz .Lfilled
    dec r12
    jz .Lfilled
    cmp dword ptr [rbx], 0
    je .Lfilled
    jl .Lfill_mt
    add dword ptr [rbx], r12d
    jmp .Lfilled
.Lfill_mt:
    lock sub dword ptr [rbx], r12d
.Lfilled:
    mov rax, r13
    restore r13
    restore r12
    restore rbx
    ret
finish lean_mk_array

# Always allocate a distinct array, including when expand=false.
start lean_copy_expand_array
    save rbx
    save r12
    save r13
    mov rbx, rdi
    mov r12, [rbx+8]
    test sil, sil
    mov rsi, [rbx+16]
    jz .Lcopy_alloc
    lea rsi, [rsi*2+2]             # (old_capacity + 1) * 2
.Lcopy_alloc:
    mov rdi, r12
    call .Lalloc
    mov r13, rax
    lea rdi, [rax+24]
    lea rsi, [rbx+24]
    mov rcx, r12
    rep movsq
    cmp dword ptr [rbx], 1
    jne .Lcopy_shared
    # Move the owned slots.  The old container is now empty, so its normal
    # destructor can release it without disposing of the transferred items.
    mov qword ptr [rbx+8], 0
    jmp .Lcopy_release
.Lcopy_shared:
    test r12, r12
    jz .Lcopy_release
    dec r12
    mov rdi, [r13+24+r12*8]
    call .Lhold
    jmp .Lcopy_shared
.Lcopy_release:
    mov rdi, rbx
    call .Ldrop
    mov rax, r13
    restore r13
    restore r12
    restore rbx
    ret
finish lean_copy_expand_array

start lean_array_push
    save rbx
    mov rbx, rsi
    mov rax, rdi
    mov rcx, [rdi+8]
    cmp dword ptr [rdi], 1
    jne .Lpush_shared
    cmp [rdi+16], rcx
    ja .Lappend
    mov esi, 1
    jmp .Lgrow
.Lpush_shared:
    lea rcx, [rcx*2+1]
    cmp [rdi+16], rcx
    setb sil
.Lgrow:
    call lean_copy_expand_array
    mov rcx, [rax+8]
.Lappend:
    mov [rax+24+rcx*8], rbx
    inc qword ptr [rax+8]
    restore rbx
    ret
finish lean_array_push

# The two Init exports take an extra erased type argument.
start lean_list_to_array
    mov rdi, rsi
    jmp lean_array_mk
finish lean_list_to_array
start lean_array_mk
    save rbx
    mov rbx, rdi
    xor esi, esi
.Llength:
    test dil, 1
    jnz .Lreserve
    inc rsi
    mov rdi, [rdi+16]
    jmp .Llength
.Lreserve:
    xor edi, edi
    call .Lalloc
    mov rdi, rbx
    mov rsi, rax
    restore rbx
    jmp l_List_toArrayAux___rarg
finish lean_array_mk

# List.toArrayAux(xs, acc) consumes both arguments; acc need not be unique.
start l_List_toArrayAux___rarg
    save rbx
    save r12
    save r13
    mov rbx, rdi
    mov r12, rsi
.Lcons:
    test bl, 1
    jnz .Ldone
    mov rdi, [rbx+8]
    call .Lhold
    mov r13, rdi
    mov rdi, [rbx+16]
    call .Lhold
    xchg rdi, rbx
    call .Ldrop
    mov rdi, r12
    mov rsi, r13
    call lean_array_push
    mov r12, rax
    jmp .Lcons
.Ldone:
    mov rax, r12
    restore r13
    restore r12
    restore rbx
    ret
finish l_List_toArrayAux___rarg

start lean_array_to_list_impl
    mov rdi, rsi
    jmp lean_array_to_list
finish lean_array_to_list_impl
start lean_array_to_list
    save rbx
    save r12
    save r13
    mov rbx, rdi
    mov r12, [rbx+8]
    mov r13d, 1                     # List.nil
.Lfoldr:
    test r12, r12
    jz .Lfolded
    dec r12
    call lean_inc_heartbeat@PLT
    mov edi, 24
    call lean_alloc_object@PLT
    movabs rcx, 0x0102001800000001  # List.cons, RC=1, two pointers
    mov [rax], rcx
    mov rdi, [rbx+24+r12*8]
    call .Lhold
    mov [rax+8], rdi
    mov [rax+16], r13
    mov r13, rax
    jmp .Lfoldr
.Lfolded:
    mov rdi, rbx
    call .Ldrop
    mov rax, r13
    restore r13
    restore r12
    restore rbx
    ret
finish lean_array_to_list

# Out-of-line counterparts of the lean.h object-array primitives.  As with
# the release header, raw or proof-indexed access requires valid indices.
start lean_array_size
    mov rax, [rdi+8]
    ret
finish lean_array_size
start lean_array_capacity
    mov rax, [rdi+16]
    ret
finish lean_array_capacity
start lean_array_byte_size
    mov rax, [rdi+16]
    lea rax, [rax*8+24]
    ret
finish lean_array_byte_size
start lean_array_data_byte_size
    mov rax, [rdi+8]
    lea rax, [rax*8+24]
    ret
finish lean_array_data_byte_size
start lean_array_cptr
    lea rax, [rdi+24]
    ret
finish lean_array_cptr
start lean_array_set_size
    mov [rdi+8], rsi
    ret
finish lean_array_set_size
start lean_array_get_core
    mov rax, [rdi+rsi*8+24]
    ret
finish lean_array_get_core
start lean_array_set_core
    mov [rdi+rsi*8+24], rdx
    ret
finish lean_array_set_core
start lean_array_get_size
    mov rax, [rdi+8]
    lea rax, [rax*2+1]
    ret
finish lean_array_get_size
start lean_array_sz
    save rbx
    mov rbx, [rdi+8]
    call .Ldrop
    lea rax, [rbx*2+1]
    restore rbx
    ret
finish lean_array_sz
start lean_mk_empty_array
    xor esi, esi
    xor edi, edi
    jmp .Lalloc
finish lean_mk_empty_array
start lean_mk_empty_array_with_capacity
    test dil, 1
    jz lean_internal_panic_out_of_memory@PLT
    mov rsi, rdi
    shr rsi, 1
    xor edi, edi
    jmp .Lalloc
finish lean_mk_empty_array_with_capacity

start lean_array_uget
    mov rax, [rdi+rsi*8+24]
    mov rdi, rax
    jmp .Lhold
finish lean_array_uget
start lean_array_fget
    shr rsi, 1
    jmp lean_array_uget
finish lean_array_fget

start lean_copy_array
    xor esi, esi
    jmp lean_copy_expand_array
finish lean_copy_array
start lean_ensure_exclusive_array
    cmp dword ptr [rdi], 1
    jne lean_copy_array
    mov rax, rdi
    ret
finish lean_ensure_exclusive_array

start lean_array_uset
    save rbx
    save r12
    save r13
    mov r12, rsi
    mov r13, rdx
    call lean_ensure_exclusive_array
    mov rbx, rax
    mov rdi, [rbx+r12*8+24]
    call .Ldrop
    mov [rbx+r12*8+24], r13
    mov rax, rbx
    restore r13
    restore r12
    restore rbx
    ret
finish lean_array_uset
start lean_array_fset
    shr rsi, 1
    jmp lean_array_uset
finish lean_array_fset
start lean_array_pop
    save rbx
    call lean_ensure_exclusive_array
    mov rbx, rax
    mov rcx, [rbx+8]
    test rcx, rcx
    jz .Lpopped
    dec rcx
    mov [rbx+8], rcx
    mov rdi, [rbx+rcx*8+24]
    call .Ldrop
.Lpopped:
    mov rax, rbx
    restore rbx
    ret
finish lean_array_pop

start lean_array_uswap
    sub rsp, 24
    .cfi_adjust_cfa_offset 24
    mov [rsp], rsi
    mov [rsp+8], rdx
    call lean_ensure_exclusive_array
    mov rsi, [rsp]
    mov rdx, [rsp+8]
    add rsp, 24
    .cfi_adjust_cfa_offset -24
    mov rcx, [rax+24+rsi*8]
    mov r8, [rax+24+rdx*8]
    mov [rax+24+rsi*8], r8
    mov [rax+24+rdx*8], rcx
    ret
finish lean_array_uswap
start lean_array_fswap
    shr rsi, 1
    shr rdx, 1
    jmp lean_array_uswap
finish lean_array_fswap
start lean_array_swap
    mov rax, rdi
    test sil, 1
    jz .Lnoswap
    test dl, 1
    jz .Lnoswap
    shr rsi, 1
    shr rdx, 1
    cmp rsi, [rdi+8]
    jae .Lnoswap
    cmp rdx, [rdi+8]
    jb lean_array_uswap
.Lnoswap:
    ret
finish lean_array_swap

.section .note.GNU-stack,"",@progbits
