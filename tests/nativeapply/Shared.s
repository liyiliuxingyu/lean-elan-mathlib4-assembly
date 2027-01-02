# SPDX-License-Identifier: Apache-2.0
# Four native Win64 threads / four shared-VM Linux workers. No CRT/TLS.
.include "boxed-abi.inc"
.include "Console.inc"
.equ WORKERS,4
.equ ROUNDS,4096
.bss
.balign 64
.Lstart: .zero 4
.Ldone: .zero 4
.Lfail: .zero 4
.Ljoined: .zero 4
.Lcalls: .zero 8
.Lfn: .zero 8
.Lheld: .zero 8
.Lhandles: .zero 8*WORKERS
.ifndef WIN64
.balign 64
.Lstacks: .zero 65536*WORKERS
.endif
.data
.Lgood: .asciz "PASS 4 workers, 16384 shared calls, 16386 allocations, live 0, pages 0\n"
.Lbad: .asciz "FAIL shared closure\n"
console_entry asm_concurrent

# Take ownership of the capture and return ownership of the new object.
box_enter asm_shared_callback,40,rbx,r12
    first rbx
    pull r12,1,56
    cmp rbx,[rip+.Lheld]
    jne .Lwrong
    cmp qword ptr [rbx+8],303
    je .Lright
.Lwrong:
    lock inc dword ptr [rip+.Lfail]
.Lright:
    arg1 rbx
    call lean_dec
    lock inc qword ptr [rip+.Lcalls]
    mov rax,r12
box_leave asm_shared_callback,40,r12,rbx

box_enter asm_worker,32,rbx,r12,r13
.Lgate:
    pause
    cmp dword ptr [rip+.Lstart],0
    je .Lgate
    mov ebx,ROUNDS
    mov r12,[rip+.Lfn]
.Lagain:
    arg1 r12
    call lean_inc
    arg1 3
    arg2 1
    arg3 0
    call lean_alloc_ctor
    mov r13,rax
    lea r10,[rbx*2+1]
    mov [rax+8],r10
    arg1 r12
.ifdef WIN64
    mov rdx,r13
.else
    mov rsi,r13
.endif
    call lean_apply_1
    cmp rax,r13
    jne .Lworker_bad
    lea r10,[rbx*2+1]
    cmp [r13+8],r10
    jne .Lworker_bad
    cmp dword ptr [r13],1
    jne .Lworker_bad
    arg1 r13
    call lean_dec
    dec ebx
    jnz .Lagain
    lock inc dword ptr [rip+.Ldone]
    xor eax,eax
    jmp .Lworker_ok
.Lworker_bad:
    lock inc dword ptr [rip+.Lfail]
    mov eax,1
.Lworker_ok:
box_leave asm_worker,32,r13,r12,rbx

box_enter asm_concurrent,64,rbx,r12,r13
    arg1 2
    arg2 1
    arg3 0
    call lean_alloc_ctor
    mov qword ptr [rax+8],303
    mov [rip+.Lheld],rax
    lea r10,[rip+asm_shared_callback]
    arg1 r10
    arg2 2
    arg3 1
    call lean_alloc_closure
    mov r12,rax
    mov r10,[rip+.Lheld]
    mov [rax+24],r10
    mov [rip+.Lfn],rax
    arg1 rax
    call lean_mark_mt
    lea r13,[rip+.Lhandles]
    xor ebx,ebx
.Llaunch:
.ifdef WIN64
    xor ecx,ecx
    xor edx,edx
    lea r8,[rip+asm_worker]
    xor r9d,r9d
    mov qword ptr [rsp+32],0
    mov qword ptr [rsp+40],0
    call CreateThread
    test rax,rax
    jz .Llaunch_failed
.else
    # clone(CLONE_VM | SIGCHLD, stack_top, 0, 0, 0); wait4 below.
    lea esi,[rbx+1]
    shl esi,16
    lea r10,[rip+.Lstacks]
    add rsi,r10
    mov edi,0x111
    xor edx,edx
    xor r10d,r10d
    xor r8d,r8d
    mov eax,56
    syscall
    test rax,rax
    js .Llaunch_failed
    jnz 1f
    call asm_worker
    mov edi,eax
    mov eax,60
    syscall
    ud2
1:
.endif
    mov [r13+rbx*8],rax
    inc ebx
    cmp ebx,WORKERS
    jb .Llaunch
    jmp .Lrelease
.Llaunch_failed:
    lock inc dword ptr [rip+.Lfail]
.Lrelease:
    mov dword ptr [rip+.Lstart],1
.Ljoin:
    test ebx,ebx
    jz .Lverify
    dec ebx
.ifdef WIN64
    mov rcx,[r13+rbx*8]
    mov edx,-1
    call WaitForSingleObject
    test eax,eax
    jnz .Lfailed
    mov rcx,[r13+rbx*8]
    call CloseHandle
    test eax,eax
    jz .Lfailed
.else
1:  mov rdi,[r13+rbx*8]
    lea rsi,[rip+.Ljoined]
    xor edx,edx
    xor r10d,r10d
    mov eax,61
    syscall
    cmp rax,-4
    je 1b
    cmp rax,rdi
    jne .Lfailed
    cmp dword ptr [rip+.Ljoined],0
    jne .Lfailed
.endif
    jmp .Ljoin
.Lverify:
    cmp dword ptr [rip+.Lfail],0
    jne .Lfailed
    cmp dword ptr [rip+.Ldone],WORKERS
    jne .Lfailed
    cmp qword ptr [rip+.Lcalls],WORKERS*ROUNDS
    jne .Lfailed
    cmp dword ptr [r12],-1
    jne .Lfailed
    mov r10,[rip+.Lheld]
    cmp dword ptr [r10],-1
    jne .Lfailed
    arg1 r12
    call lean_dec
    mov rax,[rip+asm_box_status]
    or rax,[rip+asm_box_status+8]
    jnz .Lfailed
    cmp qword ptr [rip+asm_box_status+16],2+WORKERS*ROUNDS
    jne .Lfailed
    cmp qword ptr [rip+asm_box_status+24],2+WORKERS*ROUNDS
    jne .Lfailed
    say .Lgood
    finish 0
.Lfailed:
    say .Lbad
    finish 1
box_end asm_concurrent
box_stack_note
