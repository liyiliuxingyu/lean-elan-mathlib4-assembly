# SPDX-License-Identifier: Apache-2.0
# No CRT, TLS initializer, libc, lean.h or test doubles.
.intel_syntax noprefix
.section .rodata
.balign 8
.Lpersistent: .quad 0x0000000800000000
.Lsizes:
    .quad 1, 8, 16, 17, 32, 33, 64, 65, 127, 128, 129, 255, 256, 257
    .quad 511, 512, 513, 1024, 1025, 2048, 2049, 4095, 4096, 4097, 65536, 1048579, 0
.Lclass: .quad .Lfinalize, .Lforeach
.bss
.balign 8
.Lfinalized: .zero 8
.Lvisited: .zero 8

.text
.macro require reg, val
    cmp \reg, \val
    jne .Lfail
.endm
.macro empty
    call asm_live_objects
    require rax, 0
.endm
.macro save tag, size
    mov edi, \size
    call lean_alloc_object
    mov dword ptr [rax], 1
    mov byte ptr [rax+6], 0
    mov byte ptr [rax+7], \tag
.endm

.globl _start
_start:
    cmp qword ptr [rsp], 1
    jne .Lnegative
    mov ebp, 10
    lea r12, [rip+.Lsizes]
.Lsize:
    mov r13, [r12]
    mov rdi, r13
    call lean_alloc_object
    test al, 15
    jnz .Lfail
    cmp word ptr [rax+4], 0
    jne .Lfail
    mov byte ptr [rax], 0x55
    mov byte ptr [rax+r13-1], 0xaa
    mov rdi, rax
    call asm_free_object
    add r12, 8
    cmp qword ptr [r12], 0
    jne .Lsize
    empty
    call lean_get_heartbeat
    require rax, 0

    # Reach the largest constructor. The last seven bytes may not contain
    # old uninitialized data. Release only initialized object fields.
    mov ebp, 11
    mov edi, 243
    mov esi, 255
    mov edx, 1017
    call lean_alloc_ctor
    mov rbx, rax
    movabs rcx, 0xf3ff0c0000000001
    cmp [rbx], rcx
    jne .Lfail
    cmp qword ptr [rbx+3064], 0
    jne .Lfail
    lea rdi, [rbx+8]
    mov ecx, 255
    mov eax, 1
    rep stosq
    mov rdi, rbx
    call lean_object_byte_size
    require eax, 3072
    mov rdi, rbx
    call lean_dec_ref
    empty

    # Shared array slots include an immediate, a read-only persistent object,
    # a repeated child and an invalid pointer *outside* the initialized range.
    mov ebp, 12
    xor edi, edi
    xor esi, esi
    xor edx, edx
    call lean_alloc_ctor
    mov r12, rax
    mov rdi, rax
    mov esi, 2
    call lean_inc_n
    save 246, 64
    mov rbx, rax
    mov qword ptr [rbx+8], 4
    mov qword ptr [rbx+16], 5
    mov [rbx+24], r12
    mov qword ptr [rbx+32], 17
    lea rax, [rip+.Lpersistent]
    mov [rbx+40], rax
    mov [rbx+48], r12
    mov qword ptr [rbx+56], 2
    mov rdi, rbx
    call lean_object_byte_size
    require eax, 64
    mov rdi, rbx
    call lean_object_data_byte_size
    require eax, 56
    mov rdi, rbx
    call lean_mark_mt
    mov rdi, rbx
    call lean_mark_mt
    cmp dword ptr [rbx], -1
    jne .Lfail
    cmp dword ptr [r12], -3
    jne .Lfail
    mov rdi, rbx
    call lean_inc_ref_cold
    cmp dword ptr [rbx], -2
    jne .Lfail
    mov rdi, rbx
    call lean_dec_ref_cold
    mov rdi, rbx
    call lean_dec_ref_cold
    cmp dword ptr [r12], -1
    jne .Lfail
    mov rdi, r12
    call lean_dec
    empty

    mov ebp, 13
    mov edi, 8
    mov esi, 2
    mov edx, 10
    call lean_alloc_sarray
    mov rbx, rax
    mov rdi, rbx
    call lean_object_byte_size
    require eax, 104
    mov rdi, rbx
    call lean_object_data_byte_size
    require eax, 40
    mov edi, 4
    mov esi, 64
    mov edx, 3
    call lean_alloc_string
    mov r12, rax
    mov rdi, rax
    call lean_object_byte_size
    require eax, 96
    mov rdi, r12
    call lean_object_data_byte_size
    require eax, 36
    lea rdi, [rip+.Lfail]
    mov esi, 3
    mov edx, 2
    call lean_alloc_closure
    mov [rax+24], rbx
    mov [rax+32], r12
    mov rdi, rax
    call lean_mk_thunk
    mov rdi, rax
    call lean_thunk_pure
    mov rbx, rax
    save 253, 16
    mov [rax+8], rbx
    mov rdi, rax
    call lean_dec
    empty

    # A nonzero GMP allocation owns the separate limb storage.
    mov ebp, 14
    mov edi, 16
    call lean_alloc_object
    mov rbx, rax
    save 250, 24
    mov dword ptr [rax+8], 2
    mov dword ptr [rax+12], 2
    mov [rax+16], rbx
    mov rdi, rax
    call lean_dec
    empty

    # Finalizer and traversal callback receive the actual captured value.
    mov ebp, 15
    xor edi, edi
    xor esi, esi
    xor edx, edx
    call lean_alloc_ctor
    mov r12, rax
    lea rdi, [rip+.Lclass]
    mov rsi, r12
    call lean_alloc_external
    mov rbx, rax
    mov rdi, rbx
    call lean_mark_mt
    cmp dword ptr [r12], -1
    jne .Lfail
    mov rdi, rbx
    call lean_dec
    cmp qword ptr [rip+.Lvisited], 1
    jne .Lfail
    cmp qword ptr [rip+.Lfinalized], 1
    jne .Lfail
    empty

    # Publish and drop 200,000 nodes without using a recursive work stack.
    mov ebp, 16
    mov edi, 23
    call _ZN4lean14set_heartbeatsEm
    mov r12d, 200000
    mov ebx, 1
.Lcons:
    mov edi, 1
    mov esi, 1
    xor edx, edx
    call lean_alloc_ctor
    mov [rax+8], rbx
    mov rbx, rax
    dec r12d
    jnz .Lcons
    call _ZN4lean18get_num_heartbeatsEv
    require rax, 200023
    call asm_live_objects
    require rax, 200000
    mov rdi, rbx
    call lean_mark_mt
    mov rdi, rbx
    call lean_dec
    empty

    # Create a cyclic graph. Persistence must terminate, revisit no object,
    # and protect every reachable node against ordinary RC changes.
    mov ebp, 17
    mov edi, 1
    mov esi, 1
    xor edx, edx
    call lean_alloc_ctor
    mov rbx, rax
    mov edi, 1
    mov esi, 1
    xor edx, edx
    call lean_alloc_ctor
    mov r12, rax
    mov [rbx+8], r12
    mov [r12+8], rbx
    mov rdi, rbx
    call lean_mark_persistent
    mov rdi, rbx
    call lean_inc
    mov rdi, r12
    call lean_dec
    cmp dword ptr [rbx], 0
    jne .Lfail
    cmp dword ptr [r12], 0
    jne .Lfail
    call asm_live_objects
    require rax, 2
    # Explicit test cleanup only. No more accesses through either child.
    mov rdi, rbx
    call lean_free_object
    mov rdi, r12
    call lean_free_object
    empty
    xor ebp, ebp
.Lfail:
    mov edi, ebp
    mov eax, 60
    syscall

.Lforeach:
    inc qword ptr [rip+.Lvisited]
    push rdi
    push rsi
    sub rsp, 8
    call lean_inc
    add rsp, 8
    pop rsi
    pop rdi
    jmp qword ptr [rsi+8]
.Lfinalize:
    inc qword ptr [rip+.Lfinalized]
    jmp lean_dec

.Lnegative:
    mov ebp, 20
    mov rax, [rsp+16]
    cmp byte ptr [rax], 'o'
    je .Loom
    cmp byte ptr [rax], 't'
    je .Ltag
    cmp byte ptr [rax], 's'
    je .Lscalar_overflow
    cmp byte ptr [rax], 'b'
    je .Lstring_overflow
    cmp byte ptr [rax], 'f'
    je .Lclosure_invalid
    mov edi, 244
    xor esi, esi
    xor edx, edx
    call lean_alloc_ctor
    jmp .Lfail
.Lscalar_overflow:
    mov edi, 8
    xor esi, esi
    mov rdx, -1
    call lean_alloc_sarray
    jmp .Lfail
.Lstring_overflow:
    mov edi, 1
    mov rsi, -1
    xor edx, edx
    call lean_alloc_string
    jmp .Lfail
.Lclosure_invalid:
    xor edi, edi
    mov esi, 1
    mov edx, 1
    call lean_alloc_closure
    jmp .Lfail
.Loom:
    mov rdi, -1
    call lean_alloc_object
    jmp .Lfail
.Ltag:
    save 252, 24
    mov rdi, rax
    call lean_dec
    jmp .Lfail
.section .note.GNU-stack,"",@progbits
