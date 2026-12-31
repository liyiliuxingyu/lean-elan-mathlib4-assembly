# SPDX-License-Identifier: Apache-2.0
# Link this same test driver to direct objects, GNU-assembled listings
# or the original generated C compiled with the corresponding lean.h.
.intel_syntax noprefix
.include "Plan.inc"
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.balign 8
# rc and size of a retain. Shared counts are tested only with the
# external Lean runtime. All objects remain live across a whole case.
counts:
    .long 2,1
    .long 7,1
    .long 0,0
    .long 11,1
.ifdef REAL_RUNTIME
    .long -7,-1
.endif
.equ cases,(.-counts)/8
.data
failure: .ascii "FAIL chain row 0x"
row_id:  .ascii "00000000"
         .ascii " case 0x"
test_id: .ascii "00000000\n"
.equ failure_size,.-failure
.bss
.balign 16
levels:    .skip 32*2048
fallback:  .skip 2048
payload:   .skip 2048
objects:   .skip 512
args:      .skip 512
watch:     .skip 512
want:      .skip 256
entry_sp:  .quad 0
expected:  .quad 0
terminal:  .long 0
passed:    .long 0
transferred: .long 0

.text
.ifndef REAL_RUNTIME
# Even an apparently correct result must fail on an unexpected cold call.
.globl lean_dec_ref_cold
lean_dec_ref_cold:
    mov rsp, [rip+entry_sp]
    jmp .Lbad
.endif
.ifdef WIN64
.globl win_start
win_start:
    sub rsp, 536                       # aligned, 64 arg slots incl. shadow
.else
.globl _start
_start:
    sub rsp, 528
.endif
    cld
    lea rax, [rip+fallback]
    mov rdi, rax
    mov ecx, 256
    rep stosq
    mov dword ptr [rip+fallback], 37
    mov dword ptr [rip+fallback+4], 0xff0000
    lea rdi, [rip+payload+8]
    mov ecx, 255
    rep stosq
    mov dword ptr [rip+payload+4], 0xff0000
    mov [rip+entry_sp], rsp
    lea r12, [rip+table]
    xor r13d, r13d
.Lnext:
    xor r14d, r14d
.Lrun:
    lea rsi, [rip+counts]
    mov ebp, [rsi+r14*8]
    mov r15d, [rsi+r14*8+4]
    mov [rip+payload], ebp
    mov [rip+terminal], ebp
    mov ebx, [r12+8]
    lea rdx, [rip+objects]
    lea r8, [rip+args]
    lea r9, [rip+watch]
    lea r10, [rip+want]
    xor ecx, ecx
.Larg:
    mov [rdx], ebp
    mov [r9+rcx*8], rdx
    mov [r8+rcx*8], rdx
    mov eax, ebp
    bt qword ptr [r12+56], rcx
    jnc .Lsave
    # Give generic releases a tagged scalar on case 3, except at a
    # projection root or at a direct argument requiring lean_inc_ref.
    cmp r14d, 3
    jne .Ldec
    bt qword ptr [r12+64], rcx
    jc .Ldec
    cmp ebx, ecx
    jne .Lscalar
    cmp dword ptr [r12+20], 0
    jne .Ldec
    cmp dword ptr [r12+16], 2
    je .Ldec
.Lscalar:
    lea esi, [rcx+rcx+19]
    mov [r8+rcx*8], rsi
    jmp .Lsave
.Ldec:
    sub eax, r15d
.Lsave:
    mov [r10+rcx*4], eax
    add rdx, 8
    inc ecx
    cmp ecx, 64
    jb .Larg
    cmp ebx, -1
    jne .Lobject
    mov eax, [r12+12]
    mov [rip+expected], rax
    jmp .Lcall
.Lobject:
    mov rdx, [r8+rbx*8]
    cmp dword ptr [r12+20], 0
    jne .Lprojection
    cmp r14d, 3
    jne .Lretain
    cmp dword ptr [r12+16], 2
    je .Lretain
    bt qword ptr [r12+64], rbx
    jc .Lretain
    mov edx, 147
    mov [r8+rbx*8], rdx
    jmp .Ldirect
.Lretain:
    cmp dword ptr [r12+16], 0
    je .Ldirect
    add [r10+rbx*4], r15d
.Ldirect:
    mov [rip+expected], rdx
    jmp .Lcall
.Lprojection:
    lea rdx, [rip+payload]
    cmp r14d, 3
    jne 1f
    cmp dword ptr [r12+16], 2
    je 1f
    mov edx, 147
    jmp 2f
1:  cmp dword ptr [r12+16], 0
    je 2f
    add [rip+terminal], r15d
2:  mov [rip+expected], rdx
    # Rebuild from the innermost projection. A wrong load sees fallback.
    mov r8d, [r12+20]
    lea r9, [rip+levels]
.Llayers:
    test r8d, r8d
    jz .Lset
    dec r8d
    mov rdi, r9
    lea rax, [rip+fallback]
    mov ecx, 256
    rep stosq
    mov [r9], ebp
    mov dword ptr [r9+4], 0xff0000
    movzx eax, byte ptr [r12+24+r8]
    mov [r9+rax*8+8], rdx
    mov rdx, r9
    add r9, 2048
    jmp .Llayers
.Lset:
    lea rax, [rip+args]
    mov [rax+rbx*8], rdx
    lea rax, [rip+watch]
    mov [rax+rbx*8], rdx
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
    cmp rax, [rip+expected]
    jne .Lbad
    mov eax, [rip+terminal]
    cmp eax, [rip+payload]
    jne .Lbad
    cmp dword ptr [rip+fallback], 37
    jne .Lbad
    lea r9, [rip+watch]
    lea r10, [rip+want]
    xor ecx, ecx
.Lcheck:
    mov rdx, [r9+rcx*8]
    mov eax, [r10+rcx*4]
    cmp [rdx], eax
    jne .Lbad
    inc ecx
    cmp ecx, 64
    jb .Lcheck
    mov ecx, [r12+20]
    lea rdi, [rip+levels]
1:  cmp ecx, 1
    jbe 2f
    cmp [rdi], ebp
    jne .Lbad
    add rdi, 2048
    dec ecx
    jmp 1b
2:  inc dword ptr [rip+passed]
    inc r14d
    cmp r14d, cases
    jb .Lrun
    inc r13d
    cmp r13d, entries
    jae .Lend
    add r12, 80
    jmp .Lnext
.Lend:
    cmp dword ptr [rip+passed], entries*cases
    jne .Lbad
    lea r12, [rip+success]
    mov r13d, success_size
    xor r14d, r14d
    jmp .Lreport
.Lbad:
    mov r13d, [r12+72]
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
