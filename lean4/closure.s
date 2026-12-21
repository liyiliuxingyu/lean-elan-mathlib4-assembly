# SPDX-License-Identifier: Apache-2.0
# Boxed Lean 4.19 closure calls and Thunk.get, standalone runtime only.
# Shared SysV x86-64 calling convention, including internal calls on Windows.
# The entry points consume f and one owned reference per argument.
# The argument vector itself is borrowed and never written through.
.intel_syntax noprefix
.section .rodata
.Lcall_error: .asciz "invalid closure application"
.Lthunk_error: .asciz "invalid thunk"
.text

# Marshal explicit arguments to the same path used by lean_apply_n. The
# caller of a K-argument entry passes K+1 objects, counting the closure.
.macro explicit_call n
.globl lean_apply_\n
.type lean_apply_\n, @function
lean_apply_\n:
    sub rsp,136
    mov [rsp],rsi
.if \n >= 2
    mov [rsp+8],rdx
.endif
.if \n >= 3
    mov [rsp+16],rcx
.endif
.if \n >= 4
    mov [rsp+24],r8
.endif
.if \n >= 5
    mov [rsp+32],r9
.endif
.if \n > 5
    mov r10,rdi
    lea rsi,[rsp+144]
    lea rdi,[rsp+40]
    mov ecx,\n-5
    rep movsq
    mov rdi,r10
.endif
    mov esi,\n
    mov rdx,rsp
    call lean_apply_n
    add rsp,136
    ret
.size lean_apply_\n, .-lean_apply_\n
.endm
.irp count,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16
    explicit_call \count
.endr

.globl lean_apply_m
.type lean_apply_m, @function
lean_apply_m:
    cmp esi,16
    jbe .Linvalid_call
    jmp lean_apply_n
.size lean_apply_m, .-lean_apply_m

# R12: owned function, R13D: pending count, R14: pending arguments.
# R15: scratch vector, or the capture slots of a new partial application.
# Stack 0..127 holds up to 16 arguments. A larger vector uses temporary
# allocator storage, bounded by the closure's 16-bit arity, without alloca.
.equ PARTIAL,128
.equ TAKE,136
.equ MOVE_CAPTURES,140
.globl lean_apply_n
.type lean_apply_n, @function
lean_apply_n:
    test esi,esi
    jz .Linvalid_call
    test rdx,rdx
    jz .Linvalid_call
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp,152
    mov r12,rdi
    mov r13d,esi
    mov r14,rdx
.Lapply_next:
    test r12,r12
    jz .Linvalid_call
    test r12b,1
    jnz .Lerased
    cmp byte ptr [r12+7],245
    jne .Linvalid_call
    cmp qword ptr [r12+8],0
    je .Linvalid_call
    movzx ebx,word ptr [r12+16]
    movzx ebp,word ptr [r12+18]
    mov eax,ebx
    sub eax,ebp
    jbe .Linvalid_call
    mov [rsp+TAKE],eax
    mov dword ptr [rsp+MOVE_CAPTURES],0
    mov qword ptr [rsp+PARTIAL],0
    cmp r13d,eax
    jb .Lpartial
    cmp ebx,16
    ja .Lvector
    mov r15,rsp
    cmp r13d,eax
    jne .Lcopy_captures
    jmp .Lcheck_unique
.Lvector:
    lea edi,[rbx*8]
    call mi_malloc_small
    test rax,rax
    jz lean_internal_panic_out_of_memory
    mov r15,rax
    jmp .Lcopy_captures
.Lpartial:
    mov rdi,[r12+8]
    mov esi,ebx
    lea edx,[rbp+r13]
    call lean_alloc_closure
    mov [rsp+PARTIAL],rax
    mov [rsp+TAKE],r13d
    lea r15,[rax+24]
.Lcheck_unique:
    # Only move out of an exclusive closure. A shared, persistent or
    # atomic closure is still entitled to all its original children.
    cmp dword ptr [r12],1
    sete byte ptr [rsp+MOVE_CAPTURES]
.Lcopy_captures:
    xor ebp,ebp
.Lcapture:
    cmp bp,word ptr [r12+18]
    jae .Lnew_args
    mov rdi,[r12+rbp*8+24]
    mov [r15+rbp*8],rdi
    cmp byte ptr [rsp+MOVE_CAPTURES],0
    jne .Lcaptured
    call lean_inc
.Lcaptured:
    inc ebp
    jmp .Lcapture
.Lnew_args:
    mov ecx,[rsp+TAKE]
    sub r13d,ecx
    lea rdi,[r15+rbp*8]
    mov rsi,r14
    rep movsq
    mov r14,rsi
    mov rbp,[rsp+PARTIAL]
    test rbp,rbp
    jnz .Lrelease_function
    cmp ebx,16
    ja .Linvoke_vector
    # The seventh and following arguments already occupy consecutive
    # slots. Move RSP up over the register arguments for the call. The
    # callee can overwrite those six slots, which are now dead.
    mov rdi,[rsp]
    mov rsi,[rsp+8]
    mov rdx,[rsp+16]
    mov rcx,[rsp+24]
    mov r8,[rsp+32]
    mov r9,[rsp+40]
    add rsp,48
    call qword ptr [r12+8]
    sub rsp,48
    mov rbp,rax
    jmp .Lrelease_function
.Linvoke_vector:
    mov rdi,r15
    call qword ptr [r12+8]
    mov rbp,rax
    mov rdi,r15
    call asm_free_object
.Lrelease_function:
    mov rdi,r12
    cmp byte ptr [rsp+MOVE_CAPTURES],0
    je .Ldrop_function
    call asm_free_object
    jmp .Lresult
.Ldrop_function:
    call lean_dec
.Lresult:
    test rbp,rbp
    jz .Linvalid_call
    mov r12,rbp
    # Over-application can yield another partial function repeatedly.
    # Apply the remaining arguments in a loop, with no recursive growth.
    test r13d,r13d
    jnz .Lapply_next
    jmp .Lreturn
.Lerased:
    # An erased proof in function position consumes every remaining input.
    mov rdi,[r14]
    call lean_dec
    add r14,8
    dec r13d
    jnz .Lerased
.Lreturn:
    mov rax,r12
    add rsp,152
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret
.Linvalid_call:
    lea rdi,[rip+.Lcall_error]
    jmp lean_internal_panic
.size lean_apply_n, .-lean_apply_n

# Both entries borrow t. A single exchange selects the worker that owns
# the suspended function. It consumes the function by applying it to Unit,
# marks the complete result for sharing and only then publishes its address.
# An aligned load has acquire semantics on x86-64. Other workers never read
# the result graph until they observe a non-null published pointer.
.globl lean_thunk_get
.globl lean_thunk_get_core
.type lean_thunk_get, @function
.type lean_thunk_get_core, @function
lean_thunk_get:
lean_thunk_get_core:
    test rdi,rdi
    jz .Linvalid_thunk
    test dil,1
    jnz .Linvalid_thunk
    cmp byte ptr [rdi+7],251
    jne .Linvalid_thunk
    mov rax,[rdi+8]
    test rax,rax
    jnz .Lready
    xchg rax,[rdi+16]
    test rax,rax
    jz .Lwaiting
    push rbx
    push r12
    sub rsp,8
    mov rbx,rdi
    mov rdi,rax
    mov esi,1                         # lean_box(0)
    call lean_apply_1
    mov r12,rax
    mov rdi,rax
    call lean_mark_mt
    mov rax,r12
    xchg rax,[rbx+8]
    mov rax,r12
    add rsp,8
    pop r12
    pop rbx
    ret
.Lwaiting:
    pause
    mov rax,[rdi+8]
    test rax,rax
    jz .Lwaiting
.Lready:
    ret
.Linvalid_thunk:
    lea rdi,[rip+.Lthunk_error]
    jmp lean_internal_panic
.size lean_thunk_get_core, .-lean_thunk_get_core
.size lean_thunk_get, .-lean_thunk_get

.globl lean_thunk_get_own
.type lean_thunk_get_own, @function
lean_thunk_get_own:
    sub rsp,8
    call lean_thunk_get
    mov [rsp],rax
    mov rdi,rax
    call lean_inc
    mov rax,[rsp]
    add rsp,8
    ret
.size lean_thunk_get_own, .-lean_thunk_get_own
.section .note.GNU-stack,"",@progbits
