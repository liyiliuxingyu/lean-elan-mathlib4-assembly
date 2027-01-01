# SPDX-License-Identifier: Apache-2.0
# Exercise every initializer with a clean private flag in each process.
# One process per scenario, two top-level entries per function. Scenario
# four also reenters the parent before the first dependency returns.
.intel_syntax noprefix
.include "Plan.inc"
.data
.balign 8
failure: .ascii "FAIL initialization row 0x"
row_id:  .ascii "00000000"
         .ascii " scenario 0x"
test_id: .ascii "00000000\n"
.equ failure_size,.-failure
.balign 8
error_value: .long 7,0x01010000
             .quad 0xabcdef
rc_start: .long 1,0,5,-9
rc_after: .long 0,0,4,0
.ifdef WIN64
.globl __imp_malloc
__imp_malloc: .quad malloc
.endif
.bss
.balign 16
slot:         .skip 16
storage:      .skip 24
active:       .skip 8
scenario:     .skip 4
position:     .skip 4
abort_at:     .skip 4
pending:      .skip 4
next_rc:      .skip 4
beats:        .skip 4
made:         .skip 4
nested:       .skip 4
transferred:  .skip 4

.text
.macro argument
.ifdef WIN64
    movzx ecx, byte ptr [r12+21]
.else
    movzx edi, byte ptr [r12+21]
.endif
.endm
.macro aligned
    mov r11d, esp
    and r11d, 15
    cmp r11d, 8
    jne .Lfailed
.endm
.macro released
    mov r11d, [rip+next_rc]
    cmp [rip+slot], r11d
    jne .Lfailed
.endm

.ifdef WIN64
.globl win_start
win_start:
    and rsp, -16
    sub rsp, 64
    call GetCommandLineW
1:  add rax, 2
    cmp word ptr [rax], 0
    jne 1b
    movzx eax, word ptr [rax-2]
.else
.globl _start
_start:
    cmp qword ptr [rsp], 2
    jne .Lfailed
    mov rax, [rsp+16]
    movzx eax, byte ptr [rax]
    and rsp, -16
    sub rsp, 64
.endif
    sub eax, 48
    cmp eax, 4
    ja .Lfailed
    mov [rip+scenario], eax
    lea r12, [rip+table]
    mov ebp, entries
.Lrow:
    mov [rip+active], r12
    xor eax, eax
    mov [rip+position], eax
    mov [rip+slot], eax
    mov [rip+next_rc], eax
    mov [rip+beats], eax
    mov [rip+made], eax
    mov [rip+nested], eax
    movzx edx, byte ptr [r12+20]
    mov [rip+pending], edx
    mov r13d, [r12+16]
    mov eax, -1
    test r13d, r13d
    jz 1f
    mov ecx, [rip+scenario]
    cmp ecx, 1
    jne 2f
    xor eax, eax
    jmp 1f
2:  cmp ecx, 2
    jne 3f
    mov eax, r13d
    shr eax, 1
    jmp 1f
3:  cmp ecx, 3
    jne 1f
    lea eax, [r13-1]
1:  mov [rip+abort_at], eax
    argument
    call [r12]
    cmp [rip+active], r12
    jne .Lfailed
    cmp dword ptr [rip+pending], 0
    jne .Lfailed
    released
    mov edx, [rip+abort_at]
    cmp edx, -1
    je .Lgood
    lea rcx, [rip+error_value]
    cmp rax, rcx
    jne .Lfailed
    cmp dword ptr [rax], 7
    jne .Lfailed
    cmp dword ptr [rax+4], 0x01010000
    jne .Lfailed
    cmp qword ptr [rax+8], 0xabcdef
    jne .Lfailed
    inc edx
    mov r13d, edx
    xor r14d, r14d
    jmp .Lrepeat
.Lgood:
    call .Lverify_ok
    mov r14d, 1
    cmp dword ptr [rip+scenario], 4
    jne .Lrepeat
    test r13d, r13d
    jz .Lrepeat
    inc r14d
    cmp dword ptr [rip+nested], 1
    jne .Lfailed
.Lrepeat:
    cmp [rip+position], r13d
    jne .Lfailed
    cmp [rip+made], r14d
    jne .Lfailed
    cmp [rip+beats], r14d
    jne .Lfailed
    # The guard is sticky even after an error. Disallow any more calls.
    mov dword ptr [rip+pending], -1
    argument
    call [r12]
    call .Lverify_ok
    inc r14d
    cmp [rip+position], r13d
    jne .Lfailed
    cmp [rip+made], r14d
    jne .Lfailed
    cmp [rip+beats], r14d
    jne .Lfailed
    add r12, 32
    dec ebp
    jnz .Lrow
    lea r12, [rip+success]
    mov r13d, success_size
    xor r14d, r14d
    jmp .Lreport

.Lverify_ok:
    lea rdx, [rip+storage+8]
    cmp rax, rdx
    jne .Lfailed
    cmp qword ptr [rax-8], 16
    jne .Lfailed
    cmp dword ptr [rax], 1
    jne .Lfailed
    cmp dword ptr [rax+4], 65536
    jne .Lfailed
    cmp qword ptr [rax+8], 1
    jne .Lfailed
    ret

.globl lean_initialize
lean_initialize:
    aligned
    cmp dword ptr [rip+pending], 1
    jne .Lfailed
    mov dword ptr [rip+pending], 0
    ret
.globl lean_initialize_runtime_module
lean_initialize_runtime_module:
    aligned
    cmp dword ptr [rip+pending], 2
    jne .Lfailed
    mov dword ptr [rip+pending], 0
    ret

# Probe every edge in order and verify the previous success reference
# was released exactly once. Never release the error on its way out.
.Ltarget:
    aligned
    released
    cmp dword ptr [rip+pending], 0
    jne .Lfailed
    mov r8, [rip+active]
.ifdef WIN64
    cmp [r8+21], cl
.else
    cmp [r8+21], dil
.endif
    jne .Lfailed
    mov edx, [rip+position]
    cmp edx, [r8+16]
    jae .Lfailed
    mov r9, [r8+8]
    cmp [r9+rdx*4], r10d
    jne .Lfailed
    inc dword ptr [rip+position]
    cmp edx, [rip+abort_at]
    je .Lerror_result
    test edx, edx
    jnz 1f
    cmp dword ptr [rip+scenario], 4
    jne 1f
    inc dword ptr [rip+nested]
    cmp dword ptr [rip+nested], 1
    jne .Lfailed
    sub rsp, 40
.ifdef WIN64
    mov ecx, 0x77
.else
    mov edi, 0x77
.endif
    call [r8]
    call .Lverify_ok
    add rsp, 40
    cmp dword ptr [rip+position], 1
    jne .Lfailed
    xor edx, edx
1:  add edx, [rip+scenario]
    and edx, 3
    lea rax, [rip+slot]
    lea r8, [rip+rc_start]
    mov ecx, [r8+rdx*4]
    mov [rax], ecx
    mov dword ptr [rax+4], 65536
    mov qword ptr [rax+8], 1
    lea r8, [rip+rc_after]
    mov ecx, [r8+rdx*4]
    mov [rip+next_rc], ecx
    ret
.Lerror_result:
    lea rax, [rip+error_value]
    ret
.globl lean_dec_ref_cold
lean_dec_ref_cold:
    aligned
    lea rax, [rip+slot]
.ifdef WIN64
    cmp rax, rcx
.else
    cmp rax, rdi
.endif
    jne .Lfailed
    cmp dword ptr [rax], 1
    je 1f
    cmp dword ptr [rax], -9
    jne .Lfailed
1:  mov dword ptr [rax], 0
    ret
.globl lean_inc_heartbeat
lean_inc_heartbeat:
    aligned
    released
    inc dword ptr [rip+beats]
    ret
.globl lean_internal_panic_overflow
lean_internal_panic_overflow:
.globl lean_internal_panic_out_of_memory
lean_internal_panic_out_of_memory:
    jmp .Lfailed
.globl lean_alloc_object
.globl malloc
lean_alloc_object:
malloc:
    aligned
.ifdef WIN64
    cmp rcx, 24
.else
    cmp rdi, 24
.endif
    jne .Lfailed
    inc dword ptr [rip+made]
    lea rax, [rip+storage]
    mov qword ptr [rax], -1
    mov qword ptr [rax+8], -1
    mov qword ptr [rax+16], -1
    ret

.Lfailed:
    and rsp, -16
    sub rsp, 64
    mov rax, [rip+active]
    test rax, rax
    jz 1f
    mov eax, [rax+24]
1:  lea rdi, [rip+row_id]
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
