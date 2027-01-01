# SPDX-License-Identifier: Apache-2.0
# Execute the compiled graph. Calls outside it return persistent unit
# results or a single, distinguishable injected error. The oracle lists
# every external call, startup hook, heartbeat, allocation and release.
.intel_syntax noprefix
.include "Graph.inc"
.data
.balign 8
outside_ok:    .long 0,65536
               .quad 1
outside_error: .long 9,0x01010000
               .quad 0x13579
repeat_path:   .long 3,4
usage:         .ascii "Usage: graph 0 | 1 | 2 | 3\n"
.equ usage_size,.-usage
failure:       .ascii "FAIL initialization event 0x"
row_id:        .ascii "00000000"
               .ascii " scenario 0x"
test_id:       .ascii "00000000\n"
.equ failure_size,.-failure
.ifdef WIN64
.globl __imp_malloc
__imp_malloc: .quad malloc
.endif
.bss
.balign 16
store:        .skip 24
current:      .skip 8
limit:        .skip 8
scenario:     .skip 4
occupied:     .skip 4
transferred:  .skip 4

.text
.ifdef WIN64
.globl win_start
win_start:
    and rsp, -16
    sub rsp, 64
    # cmd.exe can leave whitespace after the argument before a redirection.
    call GetCommandLineW
    mov rcx, rax
    lea rdx, [rsp+40]
    call CommandLineToArgvW
    test rax, rax
    jz .Lusage
    mov ebx, -1
    cmp dword ptr [rsp+40], 2
    jne 1f
    mov rdx, [rax+8]
    cmp word ptr [rdx], 0
    je 1f
    cmp word ptr [rdx+2], 0
    jne 1f
    movzx ebx, word ptr [rdx]
1:  mov rcx, rax
    call LocalFree
    mov eax, ebx
.else
.globl _start
_start:
    cmp qword ptr [rsp], 2
    jne .Lusage
    mov rax, [rsp+16]
    cmp byte ptr [rax], 0
    je .Lusage
    cmp byte ptr [rax+1], 0
    jne .Lusage
    movzx eax, byte ptr [rax]
    and rsp, -16
    sub rsp, 64
.endif
    sub eax, 48
    cmp eax, 3
    ja .Lusage
    mov [rip+scenario], eax
    lea rdx, [rip+cutoffs]
    mov ecx, [rdx+rax*4]
    lea rdx, [rip+trace]
    mov [rip+current], rdx
    lea rcx, [rdx+rcx*4]
    mov [rip+limit], rcx
.ifdef WIN64
    mov ecx, 1
.else
    mov edi, 1
.endif
    call initialize_mathlib_Mathlib
    mov rdx, [rip+current]
    cmp rdx, [rip+limit]
    jne .Lfailed
    cmp dword ptr [rip+scenario], 0
    je 1f
    lea rdx, [rip+outside_error]
    cmp rax, rdx
    jne .Lfailed
    cmp dword ptr [rax], 9
    jne .Lfailed
    cmp dword ptr [rax+4], 0x01010000
    jne .Lfailed
    cmp qword ptr [rax+8], 0x13579
    jne .Lfailed
    jmp 2f
1:  call .Lvalidate
2:  cmp dword ptr [rip+occupied], 0
    jne .Lfailed
    lea rax, [rip+repeat_path]
    mov [rip+current], rax
    add rax, 8
    mov [rip+limit], rax
.ifdef WIN64
    xor ecx, ecx
.else
    xor edi, edi
.endif
    call initialize_mathlib_Mathlib
    call .Lvalidate
    mov rdx, [rip+current]
    cmp rdx, [rip+limit]
    jne .Lfailed
    lea r12, [rip+success]
    mov r13d, success_size
    xor r14d, r14d
    jmp .Lreport

.Lvalidate:
    lea rdx, [rip+store+8]
    cmp rdx, rax
    jne .Lfailed
    cmp dword ptr [rip+occupied], 1
    jne .Lfailed
    cmp qword ptr [rax-8], 16
    jne .Lfailed
    cmp dword ptr [rax], 1
    jne .Lfailed
    cmp dword ptr [rax+4], 65536
    jne .Lfailed
    cmp qword ptr [rax+8], 1
    jne .Lfailed
    mov dword ptr [rip+occupied], 0
    ret
.Levent:
    mov r11, [rip+current]
    cmp r11, [rip+limit]
    jae .Lfailed
    cmp [r11], r10d
    jne .Lfailed
    add r11, 4
    mov [rip+current], r11
    ret
.Loutside:
.ifdef WIN64
    cmp cl, 1
.else
    cmp dil, 1
.endif
    jne .Lfailed
    call .Levent
    lea rax, [rip+outside_ok]
    cmp r11, [rip+limit]
    jne 1f
    lea rax, [rip+outside_error]
1:  ret

.globl lean_initialize
lean_initialize:
    mov r10d, 1
    jmp .Levent
.globl lean_initialize_runtime_module
lean_initialize_runtime_module:
    mov r10d, 2
    jmp .Levent
.globl lean_inc_heartbeat
lean_inc_heartbeat:
    mov r10d, 3
    jmp .Levent
.globl lean_alloc_object
.globl malloc
lean_alloc_object:
malloc:
.ifdef WIN64
    cmp rcx, 24
.else
    cmp rdi, 24
.endif
    jne .Lfailed
    mov r10d, 4
    call .Levent
    inc dword ptr [rip+occupied]
    cmp dword ptr [rip+occupied], 1
    jne .Lfailed
    lea rax, [rip+store]
    mov qword ptr [rax], -1
    mov qword ptr [rax+8], -1
    mov qword ptr [rax+16], -1
    ret
.globl lean_dec_ref_cold
lean_dec_ref_cold:
    mov r10d, 5
    call .Levent
.ifdef WIN64
    mov rax, rcx
.else
    mov rax, rdi
.endif
    jmp .Lvalidate
.globl lean_internal_panic_overflow
.globl lean_internal_panic_out_of_memory
lean_internal_panic_overflow:
lean_internal_panic_out_of_memory:
    jmp .Lfailed
.Lusage:
    and rsp, -16
    sub rsp, 64
    lea r12, [rip+usage]
    mov r13d, usage_size
    mov r14d, 2
    jmp .Lreport
.Lfailed:
    and rsp, -16
    sub rsp, 64
    mov rax, [rip+current]
    lea rcx, [rip+trace]
    sub rax, rcx
    shr rax, 2
    lea rdi, [rip+row_id]
    call .Lhex
    mov eax, [rip+scenario]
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
