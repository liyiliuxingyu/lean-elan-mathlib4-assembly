# SPDX-License-Identifier: Apache-2.0
# Exercise the actual standalone allocator and destructor, with no runtime
# stubs. The process exit code distinguishes the failing test group.
.intel_syntax noprefix
.equ N, 65536
.section .rodata
.balign 8
.Llimb: .quad 0x8000000000000000
.Lbig:  .quad 0xfa00001800000000, 0x100000001, .Llimb
.Llist: .quad 0x0102001800000000, 17, .Llist_tail
.Llist_tail: .quad 0x0102001800000000, 19, 1
.text
.globl _start
.type _start,@function
_start:
    mov ebp, 2
    cmp qword ptr [rsp], 1
    je .Lzero
    # Two negative cases: capacity causing 24+8*capacity to wrap to 0,
    # and the smallest canonical GMP heap Nat.
    movabs rdi, 0x3ffffffffffffffb
    lea rax, [rip+.Lbig]
    cmp qword ptr [rsp], 2
    cmova rdi, rax
    mov esi, 1
    call lean_mk_array
    jmp .Lfail

.Lzero:
    call .Lnew
    mov rsi, rax
    mov edi, 1
    call lean_mk_array
    cmp qword ptr [rax+8], 0
    jne .Lfail
    cmp qword ptr [rax+16], 0
    jne .Lfail
    mov rdi, rax
    call lean_array_to_list
    cmp rax, 1
    jne .Lfail
    call .Lclean

    mov ebp, 3
    mov edi, 1
    mov esi, 3
    call lean_mk_array
    xor ebx, ebx
    xor r14d, r14d                 # expected capacity
.Lpush:
    mov r12, rax
    mov rdi, rax
    lea rsi, [rbx*2+1]
    call lean_array_push
    cmp rbx, r14
    jb .Lreuse
    cmp rax, r12
    je .Lfail
    lea r14, [r14*2+2]
    jmp .Lsize
.Lreuse:
    cmp rax, r12
    jne .Lfail
.Lsize:
    inc ebx
    cmp [rax+8], rbx
    jne .Lfail
    cmp [rax+16], r14
    jne .Lfail
    cmp ebx, N
    jb .Lpush
    mov r12, rax
    call lean_get_heartbeat
    mov r15, rax
    mov edi, 1
    mov rsi, r12
    call lean_array_to_list_impl
    mov r12, rax
    call lean_get_heartbeat
    sub rax, r15
    cmp rax, N
    jne .Lfail
    mov ebp, 4
    inc dword ptr [r12]
    mov edi, 1
    mov rsi, r12
    call lean_list_to_array
    mov r13, rax
    cmp qword ptr [rax+8], N
    jne .Lfail
    cmp qword ptr [rax+16], N
    jne .Lfail
    cmp dword ptr [r12], 1
    jne .Lfail
    mov rcx, r12
    xor ebx, ebx
.Lverify:
    lea rdx, [rbx*2+1]
    cmp [rax+24+rbx*8], rdx
    jne .Lfail
    cmp [rcx+8], rdx
    jne .Lfail
    mov rcx, [rcx+16]
    inc ebx
    cmp ebx, N
    jb .Lverify
    cmp rcx, 1
    jne .Lfail
    mov rdi, r12
    call lean_dec_ref_cold
    mov rdi, r13
    call lean_dec_ref_cold
    call .Lclean

    # One payload repeated three times. Shared copy adds three references.
    mov ebp, 5
    call .Lnew
    mov rbx, rax
    mov rsi, rax
    mov edi, 7
    call lean_mk_array
    cmp dword ptr [rbx], 3
    jne .Lfail
    mov r12, rax
    inc dword ptr [r12]
    mov rdi, r12
    mov esi, 1
    call lean_copy_expand_array
    cmp dword ptr [rbx], 6
    jne .Lfail
    cmp dword ptr [r12], 1
    jne .Lfail
    cmp qword ptr [rax+16], 8
    jne .Lfail
    mov r13, rax
    inc dword ptr [r13]
    mov rdi, r13
    mov esi, 3
    call lean_array_push           # 8 >= 2*3+1, copy without growing
    cmp rax, r13
    je .Lfail
    cmp qword ptr [rax+16], 8
    jne .Lfail
    cmp qword ptr [rax+8], 4
    jne .Lfail
    cmp qword ptr [r13+8], 3
    jne .Lfail
    cmp dword ptr [rbx], 9
    jne .Lfail
    mov r14, rax
    mov rdi, r12
    call lean_dec_ref_cold
    mov rdi, r13
    call lean_dec_ref_cold
    cmp dword ptr [rbx], 3
    jne .Lfail
    mov rdi, r14
    call lean_dec_ref_cold
    call .Lclean

    mov ebp, 6
    call .Lnew
    mov rbx, rax
    mov dword ptr [rbx], -1
    mov rsi, rbx
    mov edi, 9
    call lean_mk_array
    cmp dword ptr [rbx], -4
    jne .Lfail
    mov r12, rax
    mov dword ptr [rax], -2
    mov rdi, rax
    xor esi, esi
    call lean_copy_expand_array
    mov r13, rax
    cmp dword ptr [rbx], -8
    jne .Lfail
    cmp dword ptr [r12], -1
    jne .Lfail
    mov rdi, r12
    call lean_dec_ref_cold
    cmp dword ptr [rbx], -4
    jne .Lfail
    mov rdi, r13
    call lean_dec_ref_cold
    call .Lclean

    # The read-only persistent prefix must still exist after appending.
    mov ebp, 7
    lea rdi, [rip+.Llist]
    call lean_array_mk
    lea rdi, [rip+.Llist]
    mov rsi, rax
    call l_List_toArrayAux___rarg
    cmp qword ptr [rax+8], 4
    jne .Lfail
    cmp qword ptr [rax+16], 6
    jne .Lfail
    cmp qword ptr [rax+24], 17
    jne .Lfail
    cmp qword ptr [rax+32], 19
    jne .Lfail
    cmp qword ptr [rax+40], 17
    jne .Lfail
    cmp qword ptr [rax+48], 19
    jne .Lfail
    mov rdi, rax
    call lean_dec_ref_cold
    call .Lclean
    # A raw slot is borrowed. The owned lookup is transferred to a second
    # slot, then copy-on-write and pop must each remove exactly one owner.
    mov ebp, 8
    mov edi, 9
    call lean_mk_empty_array_with_capacity
    mov r12, rax
    mov rdi, rax
    mov esi, 2
    call lean_array_set_size
    call .Lnew
    mov rbx, rax
    mov rdi, r12
    xor esi, esi
    mov rdx, rbx
    call lean_array_set_core
    mov rdi, r12
    xor esi, esi
    call lean_array_get_core
    cmp rax, rbx
    jne .Lfail
    cmp dword ptr [rbx], 1
    jne .Lfail
    mov rdi, r12
    mov esi, 1
    call lean_array_fget
    cmp rax, rbx
    jne .Lfail
    cmp dword ptr [rbx], 2
    jne .Lfail
    mov rdi, r12
    mov esi, 1
    mov rdx, rax
    call lean_array_set_core
    inc dword ptr [r12]
    mov rdi, r12
    mov esi, 1
    mov edx, 77
    call lean_array_fset
    cmp rax, r12
    je .Lfail
    cmp [r12+24], rbx
    jne .Lfail
    cmp dword ptr [rbx], 3
    jne .Lfail
    mov r13, rax
    mov rdi, r13
    mov esi, 1
    lea rdx, [rip+.Lbig]
    call lean_array_swap
    cmp rax, r13
    jne .Lfail
    cmp qword ptr [r13+24], 77
    jne .Lfail
    mov rdi, r13
    call lean_array_pop
    cmp dword ptr [rbx], 2
    jne .Lfail
    mov rdi, rax
    call lean_array_sz
    cmp rax, 3
    jne .Lfail
    mov rdi, r12
    call lean_dec_ref_cold
    call .Lclean
    xor ebp, ebp
.Lfail:
    mov edi, ebp
    mov eax, 60
    syscall
.Lnew:
    xor edi, edi
    xor esi, esi
    mov edx, 8
    jmp lean_alloc_ctor
.Lclean:
    sub rsp, 8
    call asm_live_objects
    add rsp, 8
    test rax, rax
    jnz .Lfail
    ret
.size _start,.-_start
.section .note.GNU-stack,"",@progbits
