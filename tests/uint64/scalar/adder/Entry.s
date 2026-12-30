# SPDX-License-Identifier: Apache-2.0
# An eight-stage ripple-carry adder, using two unmodified lean-c-flow
# objects from Mathlib.Data.Bool.Basic. Each result is checked against
# an independent nine-bit addition before it can be printed.
.intel_syntax noprefix
.bss
.balign 16
rows:       .skip 6*131072
decimal:    .skip 24
count:      .skip 4
mode:       .skip 4
carrybit:   .skip 4
.ifdef WIN64
written:    .skip 4
.data
.balign 8
buffer:     .quad rows
.section .rdata,"dr"
.else
.section .rodata
.endif
usage:
    .ascii "Usage: add8 [0..255 0..255 [0|1] | --all]\n"
    .ascii "Returns the low byte and carry bit. No arguments: test all cases.\n"
.equ USAGE_LEN, .-usage
passed:
    .ascii "PASS - 131072 inputs, 8 stages, Mathlib Bool.xor3 and Bool.carry\n"
.equ PASS_LEN, .-passed

.text
.ifdef WIN64
.globl win_start
win_start:
    sub rsp, 40
    call GetCommandLineW
    mov rcx, rax
    lea rdx, [rip+count]
    call CommandLineToArgvW
    test rax, rax
    jz .Lbad
    mov rbx, rax
.else
.globl _start
_start:
    mov eax, [rsp]
    mov [rip+count], eax
    lea rbx, [rsp+8]
.endif
    xor r12d, r12d
    xor r13d, r13d
    xor r14d, r14d
    mov r15d, 2
    mov ecx, [rip+count]
    cmp ecx, 1
    je .Lvalid
    cmp ecx, 2
    je .Lflag
    cmp ecx, 4
    ja .Lrelease
    mov dword ptr [rip+mode], 2
    mov r10d, 1
.Larg:
    mov rsi, [rbx+r10*8]
    xor ecx, ecx
    xor edx, edx

.macro nextchar
.ifdef WIN64
    movzx eax, word ptr [rsi]
    add rsi, 2
.else
    movzx eax, byte ptr [rsi]
    inc rsi
.endif
.endm
.Ldigit:
    nextchar
    test eax, eax
    jz .Lnumber_end
    sub eax, 48
    cmp eax, 9
    ja .Lrelease
    inc ecx
    cmp ecx, 3
    ja .Lrelease
    imul edx, edx, 10
    add edx, eax
    cmp edx, 255
    ja .Lrelease
    jmp .Ldigit
.Lnumber_end:
    test ecx, ecx
    jz .Lrelease
    cmp r10d, 1
    jne 1f
    mov r12d, edx
    jmp .Lnext_arg
1:  cmp r10d, 2
    jne 2f
    mov r13d, edx
    jmp .Lnext_arg
2:  cmp ecx, 1
    jne .Lrelease
    cmp edx, 1
    ja .Lrelease
    mov r14d, edx
.Lnext_arg:
    inc r10d
    cmp r10d, [rip+count]
    jb .Larg
    jmp .Lvalid
.Lflag:
    mov rsi, [rbx+8]
.irp value,45,45,97,108,108,0
    nextchar
    cmp eax, \value
    jne .Lrelease
.endr
    mov dword ptr [rip+mode], 1
.Lvalid:
    xor r15d, r15d
.Lrelease:
.ifdef WIN64
    mov rcx, rbx
    call LocalFree
.endif
    test r15d, r15d
    jnz .Lbad
.ifdef WIN64
    mov r15, [rip+buffer]
.else
    lea r15, [rip+rows]
.endif

# Nonvolatile registers: r12=x, r13=y, r14=carry-in, r15=output,
# ebx=bit mask and ebp=the partial result. Both calls see the same
# input carry. No carry is inferred from CPU flags.
.macro bit dest, src
    xor \dest, \dest
    test \src, ebx
    jz 1f
    inc \dest
1:
.endm
.macro evaluate prefix
.ifdef WIN64
    bit ecx, r12d
    bit edx, r13d
    mov r8d, [rip+carrybit]
.else
    bit edi, r12d
    bit esi, r13d
    mov edx, [rip+carrybit]
.endif
    call \prefix\()_lean_u64_eval
    cmp rax, 1
    ja .Lerror
.endm
.Lrow:
    mov [rip+carrybit], r14d
    mov ebx, 1
    xor ebp, ebp
.Lstage:
    evaluate Sum
    test eax, eax
    jz .Lzero
    or ebp, ebx
.Lzero:
    evaluate Carry
    mov [rip+carrybit], eax
    add ebx, ebx
    cmp ebx, 256
    jb .Lstage

# Compare the pair with x+y+carry. This path never computes any
# output bits. A failing result exits with 3 and no success message.
    shl eax, 8
    add eax, ebp
    mov edx, r12d
    add edx, r13d
    add edx, r14d
    cmp eax, edx
    jne .Lerror
    cmp dword ptr [rip+mode], 0
    je .Lnext_row
    mov eax, ebp
    call .Lnumber
    mov byte ptr [r15], 32
    mov al, [rip+carrybit]
    add al, 48
    mov [r15+1], al
    mov byte ptr [r15+2], 10
    add r15, 3
    cmp dword ptr [rip+mode], 2
    je .Lready
.Lnext_row:
    xor r14d, 1
    jnz .Lrow
    inc r13d
    cmp r13d, 256
    jb .Lrow
    xor r13d, r13d
    inc r12d
    cmp r12d, 256
    jb .Lrow
    cmp dword ptr [rip+mode], 0
    jne .Lready
    lea r12, [rip+passed]
    mov r13d, PASS_LEN
    jmp .Lsuccess
.Lready:
    lea r12, [rip+rows]
    mov r13, r15
    sub r13, r12
.Lsuccess:
    xor r14d, r14d
    mov edi, 1
    jmp .Loutput

.Lnumber:
    lea rsi, [rip+decimal+16]
    mov ecx, 10
1:  xor edx, edx
    div ecx
    add dl, 48
    dec rsi
    mov [rsi], dl
    test eax, eax
    jnz 1b
    lea rax, [rip+decimal+16]
2:  mov dl, [rsi]
    inc rsi
    mov [r15], dl
    inc r15
    cmp rsi, rax
    jne 2b
    ret

.Lbad:
    mov r14d, 2
    lea r12, [rip+usage]
    mov r13d, USAGE_LEN
    mov edi, 2
.Loutput:
.ifdef WIN64
    mov ecx, -10
    sub ecx, edi
    call GetStdHandle
    mov rbx, rax
.Lwrite:
    mov rcx, rbx
    mov rdx, r12
    mov r8d, r13d
    lea r9, [rip+written]
    mov qword ptr [rsp+32], 0
    call WriteFile
    test eax, eax
    jz .Lerror
    mov eax, [rip+written]
.else
.Lwrite:
    mov eax, 1
    mov rsi, r12
    mov rdx, r13
    syscall
    cmp rax, -4
    je .Lwrite
.endif
    test rax, rax
    jle .Lerror
    add r12, rax
    sub r13, rax
    ja .Lwrite
    jz .Lexit
.Lerror:
    mov r14d, 3
.Lexit:
.ifdef WIN64
    mov ecx, r14d
    call ExitProcess
.else
    mov edi, r14d
    mov eax, 60
    syscall
.section .note.GNU-stack,"",@progbits
.endif
