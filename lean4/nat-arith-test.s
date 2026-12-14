# SPDX-License-Identifier: Apache-2.0
# The same vectors exercise the freestanding assembly and the official DSO.
.intel_syntax noprefix
.ifdef REFERENCE
    .set lean_get_heartbeat,_ZN4lean18get_num_heartbeatsEv
    .macro ref name
        .set lean_\name,reference_\name
    .endm
    ref nat_succ
    ref nat_pred
    ref nat_add
    ref nat_sub
    ref nat_mul
    ref nat_div
    ref nat_mod
    ref nat_land
    ref nat_lor
    ref nat_lxor
    ref unsigned_to_nat
    ref uint64_to_nat
    ref usize_to_nat
.endif
.include "nat-arith-vectors.inc"
.text
.ifdef REFERENCE
.globl main
main:
    sub rsp,8
    call lean_initialize_runtime_module
.else
.globl _start
_start:
    cmp qword ptr [rsp],1
    je .Lnormal
    # Negative cases: an oversized exponent, immediate or heap.
    movabs rsi,0x200000001
    cmp qword ptr [rsp],2
    je .Linvalid
    movabs rdi,0x8000000000000000
    call lean_big_uint64_to_nat
    mov rsi,rax
.Linvalid:
    mov edi,3
    mov rax,[rsp+16]
    cmp byte ptr [rax],'p'
    je .Linvalid_pow
    call lean_nat_shiftl
    xor edi,edi
    jmp .Lexit
.Linvalid_pow:
    call lean_nat_pow
    xor edi,edi
    jmp .Lexit
.Lnormal:
.endif
    lea rbx,[rip+.Lrows]
.Lnext:
    call lean_get_heartbeat
    mov r13,rax
    mov rdi,[rbx+8]
    mov rsi,[rbx+16]
    call [rbx]
    mov r12,rax
    call lean_get_heartbeat
    sub rax,r13
    mov r14,[rbx+24]
    test r14b,1
    jz .Lbig
    test rax,rax
    jne .Lfailure
    cmp r12,r14
    jne .Lfailure
    jmp .Lcheck_rc
.Lbig:
    cmp dword ptr [rbx+32],3
    jb .Lfresh
    test rax,rax
    jne .Lfailure
    cmp r12,[rbx+8]
    jne .Lfailure
    mov eax,7
    sub eax,[rbx+32]                # 4 references if borrowed, 3 if owned
    cmp [r12],eax
    jne .Lfailure
    mov dword ptr [r12],3
    jmp .Lcheck_live
.Lfresh:
    cmp rax,1
    jne .Lfailure
    test r12b,1
    jnz .Lfailure
    movabs rax,0xfa00001800000001
    cmp [r12],rax
    jne .Lfailure
    mov ecx,[r14+12]
    cmp [r12+12],ecx
    jne .Lfailure
    cmp [r12+8],ecx
    jl .Lfailure
    mov rsi,[r12+16]
    mov rdi,[r14+16]
    repe cmpsq
    jne .Lfailure
    mov rdi,r12
    call lean_dec_ref_cold
.Lcheck_rc:
    mov edx,[rbx+32]
    cmp edx,2
    je .Lcheck_live
    mov rdi,[rbx+8]
    mov rsi,[rbx+16]
    mov ecx,3
    sub ecx,edx
    test dil,1
    jnz .Lsecond
    cmp rdi,rsi
    jne .Lfirst
    sub ecx,edx                       # aliased pair, two owned references
.Lfirst:
    cmp [rdi],ecx
    jne .Lfailure
    mov dword ptr [rdi],3
    cmp rdi,rsi
    je .Lcheck_live
.Lsecond:
    test sil,1
    jnz .Lcheck_live
    cmp [rsi],ecx
    jne .Lfailure
    mov dword ptr [rsi],3
.Lcheck_live:
.ifndef REFERENCE
    call asm_live_objects
    test rax,rax
    jne .Lfailure
.endif
    add rbx,40
    lea rax,[rip+.Lendrows]
    cmp rbx,rax
    jb .Lnext

    # Consume a real MPZ with two references in one boxed call.
    mov rdi,-1
    call lean_big_uint64_to_nat
    mov dword ptr [rax],2
    mov rdi,rax
    mov rsi,rax
    call l_Nat_sub___boxed
    cmp rax,1
    jne .Lfailure
.ifndef REFERENCE
    call asm_live_objects
    test rax,rax
    jne .Lfailure
.endif
    xor edi,edi
    jmp .Lexit
.Lfailure:
    # Report a 1-based vector number even when linked without libc.
    lea rcx,[rip+.Lrows]
    mov rax,rbx
    sub rax,rcx
    xor edx,edx
    mov ecx,40
    div rcx
    inc rax
    sub rsp,32
    lea rsi,[rsp+31]
    mov byte ptr [rsi],10
    mov ecx,10
.Ldecimal:
    xor edx,edx
    div rcx
    add dl,48
    dec rsi
    mov [rsi],dl
    test rax,rax
    jnz .Ldecimal
    lea rdx,[rsp+32]
    sub rdx,rsi
    mov eax,1
    mov edi,2
    syscall
    mov edi,1
.Lexit:
    mov eax,231
    syscall
.section .note.GNU-stack,"",@progbits
