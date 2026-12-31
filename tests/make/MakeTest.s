# SPDX-License-Identifier: Apache-2.0
# Test one native allocation against an independent plan, preserving
# 64 distinct input identities. No closure body can run in these tests.
.intel_syntax noprefix
.include "Plan.inc"
.data
# rc, signed increment. The scalar case respects heap-only retains.
counts: .long 2,1, 0,0, -7,-1, 0x90000000,0, 11,1, 5,1
.ifdef REAL_RUNTIME
    .long 31,1
.endif
.equ cases,(.-counts)/8
failure: .ascii "FAIL allocation row 0x"
row_id:  .ascii "00000000"
         .ascii " case 0x"
test_id: .ascii "00000000\n"
.equ failure_size,.-failure
.bss
.balign 16
objects: .skip 512
args: .skip 512
want: .skip 256
force_heap: .quad 0
entry_sp: .quad 0
result: .quad 0
amount: .quad 0
actual: .quad 0
record: .quad 0
phase: .long 0
passed: .long 0
transferred: .long 0
allocations: .long 0
heartbeats: .long 0
.balign 16
guard: .quad 0
prefix: .quad 0
slot: .skip 552

.text
.ifndef REAL_RUNTIME
# For the C controls, lean_alloc_ctor expands to a size-prefixed
# allocation. Lean allocates a closure with lean_alloc_object.
.globl lean_inc_heartbeat
lean_inc_heartbeat:
    inc dword ptr [rip+heartbeats]
    ret
.globl lean_internal_panic_out_of_memory
lean_internal_panic_out_of_memory:
    jmp .Lbad
.globl malloc
malloc:
    mov r10, rsp
    and r10d, 15
    cmp r10d, 8
    jne .Lbad
.ifdef WIN64
    lea r10, [rcx-8]
.else
    lea r10, [rdi-8]
.endif
    mov [rip+actual], r10
    lea rax, [rip+prefix]
    jmp .Lallocated
.globl lean_alloc_object
lean_alloc_object:
    cmp dword ptr [rip+heartbeats], 1
    je malloc
    mov r10, rsp
    and r10d, 15
    cmp r10d, 8
    jne .Lbad
.ifdef WIN64
    mov [rip+actual], rcx
.else
    mov [rip+actual], rdi
.endif
    lea rax, [rip+slot]
.Lallocated:
    inc dword ptr [rip+allocations]
    mov r10, [rip+actual]
    cmp r10, [rip+amount]
    jne .Lbad
    # Poison caller-saved registers, including Windows shadow space.
    mov ecx, 3
    mov edx, 5
    mov r8d, 7
    mov r9d, 9
    mov r10d, 11
    mov r11d, 13
.ifdef WIN64
    mov [rsp+8], rcx
    mov [rsp+16], rdx
    mov [rsp+24], r8
    mov [rsp+32], r9
.else
    mov edi, 15
    mov esi, 17
.endif
    ret
.endif

.ifdef WIN64
.globl win_start
win_start:
    sub rsp, 536
.else
.globl _start
_start:
    sub rsp, 528
.endif
    cld
    mov [rip+entry_sp], rsp
    lea r12, [rip+table]
    xor r13d, r13d
.Lnext:
    mov [rip+record], r12
    mov ebp, [r12+20]
    lea eax, [rbp*8+8]
    cmp qword ptr [r12+8], 0
    je 1f
    add eax, 16
1:  mov [rip+amount], rax
    xor r14d, r14d
.Lrun:
    mov [rip+phase], r14d
    lea rsi, [rip+counts]
    mov ebx, [rsi+r14*8]
    mov r15d, [rsi+r14*8+4]
    xor ecx, ecx
    mov qword ptr [rip+force_heap], 0
.Lforce:
    cmp ecx, [r12+24]
    jae .Lsetup
    movzx eax, byte ptr [r12+rcx+288]
    test eax, 64
    jz 1f
    and eax, 63
    bts qword ptr [rip+force_heap], rax
1:  inc ecx
    jmp .Lforce
.Lsetup:
    lea rdx, [rip+objects]
    lea r8, [rip+args]
    lea r9, [rip+want]
    xor ecx, ecx
.Larg:
    mov [rdx], ebx
    mov dword ptr [rdx+4], 0
    mov [r9+rcx*4], ebx
    mov rax, rdx
    cmp r14d, 4
    je .Lscalar
    cmp r14d, 5
    jne .Lsave
    test ecx, 1
    jz .Lsave
.Lscalar:
    bt qword ptr [rip+force_heap], rcx
    jc .Lsave
    lea eax, [rcx+rcx+101]
.Lsave:
    mov [r8+rcx*8], rax
    add rdx, 8
    inc ecx
    cmp ecx, 64
    jb .Larg
    xor ecx, ecx
.Linc:
    cmp ecx, [r12+24]
    jae .Lclean
    movzx eax, byte ptr [r12+rcx+288]
    and eax, 63
    test byte ptr [r8+rax*8], 1
    jnz 1f
    add [r9+rax*4], r15d
1:  inc ecx
    jmp .Linc
.Lclean:
.ifndef REAL_RUNTIME
    mov dword ptr [rip+heartbeats], 0
    mov dword ptr [rip+allocations], 0
    mov qword ptr [rip+actual], 0
    lea rdi, [rip+guard]
    mov ecx, 71
    mov rax, 0x6767676767676767
    rep stosq
.endif
.Lcall:
.ifdef WIN64
    lea rsi, [rip+args+32]
    lea rdi, [rsp+32]
    mov ecx, 60
    rep movsq
    mov rcx, [rip+args]
    mov rdx, [rip+args+8]
    mov r8, [rip+args+16]
    mov r9, [rip+args+24]
.else
    lea rsi, [rip+args+48]
    mov rdi, rsp
    mov ecx, 58
    rep movsq
    mov rdi, [rip+args]
    mov rsi, [rip+args+8]
    mov rdx, [rip+args+16]
    mov rcx, [rip+args+24]
    mov r8, [rip+args+32]
    mov r9, [rip+args+40]
.endif
    call qword ptr [r12]
    cmp rsp, [rip+entry_sp]
    jne .Lbad
    cmp r12, [rip+record]
    jne .Lbad
    mov [rip+result], rax
    test rax, rax
    jz .Lbad
    test al, 7
    jnz .Lbad
.ifndef REAL_RUNTIME
    cmp dword ptr [rip+allocations], 1
    jne .Lbad
    lea rdx, [rip+slot]
    cmp rdx, rax
    jne .Lbad
    mov rdx, 0x6767676767676767
    cmp [rip+guard], rdx
    jne .Lbad
    mov rcx, [rip+amount]
    cmp [rax+rcx], rdx
    jne .Lbad
    cmp qword ptr [r12+8], 0
    je 1f
    cmp [rip+prefix], rdx
    jne .Lbad
    cmp dword ptr [rip+heartbeats], 0
    jne .Lbad
    jmp 2f
1:  cmp [rip+prefix], rcx
    jne .Lbad
    cmp dword ptr [rip+heartbeats], 1
    jne .Lbad
2:
.endif
    cmp dword ptr [rax], 1
    jne .Lbad
    cmp word ptr [rax+4], 0
    jne .Lbad
    mov rdx, [r12+8]
    test rdx, rdx
    jz .Lconstructor
    cmp word ptr [rax+6], 0xf500
    jne .Lbad
    cmp [rax+8], rdx
    jne .Lbad
    movzx edx, word ptr [rax+16]
    cmp edx, [r12+16]
    jne .Lbad
    movzx edx, word ptr [rax+18]
    cmp edx, ebp
    jne .Lbad
    add rax, 24
    jmp .Lfields
.Lconstructor:
    mov rdx, [rip+amount]
    cmp [rax-8], rdx
    jne .Lbad
    movzx edx, byte ptr [rax+7]
    cmp edx, [r12+16]
    jne .Lbad
    movzx edx, byte ptr [rax+6]
    cmp edx, ebp
    jne .Lbad
    add rax, 8
.Lfields:
    lea r8, [rip+args]
    xor ecx, ecx
.Lone:
    cmp ecx, ebp
    jae .Linspect
    mov edx, [r12+rcx*4+32]
    test edx, edx
    js 1f
    mov rdx, [r8+rdx*8]
    jmp 2f
1:  neg edx
    lea edx, [rdx+rdx-1]
2:  cmp [rax+rcx*8], rdx
    jne .Lbad
    inc ecx
    jmp .Lone
.Linspect:
    call .Lcheck_refs
.ifdef REAL_RUNTIME
    # Release only the outer allocation in synthetic boundary cases.
    # In the final case, every child can be safely decremented by the
    # real destructor without its count reaching zero.
    cmp r14d, 6
    je .Ldrop_real
    mov rcx, [rip+result]
    call lean_free_object
    jmp .Ldone_case
.Ldrop_real:
    lea r8, [rip+want]
    xor ecx, ecx
1:  cmp ecx, ebp
    jae 3f
    mov edx, [r12+rcx*4+32]
    test edx, edx
    js 2f
    dec dword ptr [r8+rdx*4]
2:  inc ecx
    jmp 1b
3:  mov rcx, [rip+result]
    call lean_dec_ref_cold
    call .Lcheck_refs
.endif
.Ldone_case:
    inc dword ptr [rip+passed]
    inc r14d
    cmp r14d, cases
    jb .Lrun
    add r12, 304
    inc r13d
    cmp r13d, entries
    jb .Lnext
    cmp dword ptr [rip+passed], entries*cases
    jne .Lbad
    lea r12, [rip+success]
    mov r13d, success_size
    xor r14d, r14d
    jmp .Lreport

.Lcheck_refs:
    lea rdi, [rip+objects]
    lea rsi, [rip+want]
    xor ecx, ecx
1:  mov eax, [rsi+rcx*4]
    cmp [rdi+rcx*8], eax
    jne .Lbad
    cmp dword ptr [rdi+rcx*8+4], 0
    jne .Lbad
    inc ecx
    cmp ecx, 64
    jb 1b
    ret
.Lbad:
    mov rsp, [rip+entry_sp]
    mov r12, [rip+record]
    mov r13d, [r12+28]
    mov r14d, [rip+phase]
    mov eax, r13d
    lea rdi, [rip+row_id]
    call .Lhex
    mov eax, r14d
    lea rdi, [rip+test_id]
    call .Lhex
    lea r12, [rip+failure]
    mov r13d, failure_size
    mov r14d, 1
.Lreport:
.ifdef WIN64
    mov ecx, -11
    call GetStdHandle
    mov rbx, rax
.endif
.Loutput:
.ifdef WIN64
    mov rcx, rbx
    mov rdx, r12
    mov r8d, r13d
    lea r9, [rip+transferred]
    mov qword ptr [rsp+32], 0
    call WriteFile
    test eax, eax
    jz .Lio
    mov eax, [rip+transferred]
.else
    mov eax, 1
    mov edi, 1
    mov rsi, r12
    mov edx, r13d
    syscall
    cmp rax, -4
    je .Loutput
.endif
    test rax, rax
    jle .Lio
    add r12, rax
    sub r13d, eax
    ja .Loutput
    je .Lexit
.Lio:
    mov r14d, 2
.Lexit:
.ifdef WIN64
    mov ecx, r14d
    call ExitProcess
.else
    mov edi, r14d
    mov eax, 60
    syscall
.endif
.Lhex:
    mov ecx, 8
1:  rol eax, 4
    mov edx, eax
    and edx, 15
    cmp dl, 10
    jb 2f
    add dl, 39
2:  add dl, 48
    mov [rdi], dl
    inc rdi
    loop 1b
    ret
.ifndef WIN64
.section .note.GNU-stack,"",@progbits
.endif
