# SPDX-License-Identifier: Apache-2.0
# Small freestanding console for single-threaded tests. Scripts parse
# the exact bytes and process exit status. Only ASCII is emitted.
.bss
.balign 8
.Lout: .zero 512
.Llength: .zero 8
.Lwritten: .zero 8
.text
.macro say label
    lea r10,[rip+\label]
    arg1 r10
    call asm_puts
.endm
.macro number value:vararg
    arg1 \value
    call asm_decimal
.endm
.macro finish code
    arg1 \code
    call asm_print_exit
.endm

box_enter asm_puts
    first r10
    lea r11,[rip+.Lout]
    mov rax,[rip+.Llength]
1:
    mov dl,[r10]
    test dl,dl
    jz 2f
    cmp eax,512
    jae 2f
    mov [r11+rax],dl
    inc r10
    inc eax
    jmp 1b
2:
    mov [rip+.Llength],rax
box_leave asm_puts

box_enter asm_decimal,72
    first rax
    mov r11d,10
    lea r10,[rsp+64]
    mov byte ptr [r10],0
1:
    xor edx,edx
    div r11
    add dl,48
    dec r10
    mov [r10],dl
    test rax,rax
    jnz 1b
    arg1 r10
    call asm_puts
box_leave asm_decimal,72

box_enter asm_print_exit,56,rbx,r12,r13,r14
    first r14
    lea r12,[rip+.Lout]
    mov r13d,[rip+.Llength]
.ifdef WIN64
    mov ecx,-11
    call GetStdHandle
    mov rbx,rax
.endif
.Lwrite:
.ifdef WIN64
    mov rcx,rbx
    mov rdx,r12
    mov r8d,r13d
    lea r9,[rip+.Lwritten]
    mov qword ptr [rsp+32],0
    call WriteFile
    test eax,eax
    jz .Lio
    mov eax,[rip+.Lwritten]
.else
    mov eax,1
    mov edi,1
    mov rsi,r12
    mov edx,r13d
    syscall
    cmp rax,-4
    je .Lwrite
.endif
    test rax,rax
    jle .Lio
    add r12,rax
    sub r13d,eax
    ja .Lwrite
    je .Lexit
.Lio:
    mov r14d,2
.Lexit:
.ifdef BOXED_ALLOW_FLUSH
    # A negative status is reserved for a nonterminal flush in the
    # translation example. Do not suppress any write failures.
    cmp r14d,-1
    je .Lflushed
.endif
    arg1 r14
    call asm_box_fault
    ud2
.ifdef BOXED_ALLOW_FLUSH
.Lflushed:
    mov qword ptr [rip+.Llength],0
box_leave asm_print_exit,56,r14,r13,r12,rbx
.else
box_end asm_print_exit
.endif

.macro console_entry target
.ifdef WIN64
box_enter win_start,40
    call GetCommandLineW
    mov rcx,rax
    call \target
    ud2
box_end win_start
.else
    .text
    .globl _start
    .type _start,@function
_start:
    mov rdi,rsp
    call \target
    ud2
    .size _start,.-_start
.endif
.endm
