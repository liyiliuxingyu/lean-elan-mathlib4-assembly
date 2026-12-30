# SPDX-License-Identifier: Apache-2.0
# Stream SignType tags through two compilations of real Mathlib functions.
# The previous tag stays zero until a nonzero tag has been accepted.
.intel_syntax noprefix
.equ MAX_SIGNS, 4096
.equ COMBINATIONS, 6561
.bss
.balign 16
rows:       .skip 11*COMBINATIONS
input:      .skip MAX_SIGNS+1
kept:       .skip MAX_SIGNS
runs:       .skip MAX_SIGNS
decimal:    .skip 24
.balign 4
count:      .skip 4
mode:       .skip 4
nkept:      .skip 4
nruns:      .skip 4
.ifdef WIN64
written:    .skip 4
.data
.balign 8
buffer:     .quad rows
.section .rdata,"dr"
.else
.section .rodata
.endif
alphabet: .ascii "0-+"
usage:
    .ascii "Usage: signs [SEQUENCE | --trace SEQUENCE | --all]\n"
    .ascii "Use up to 4096 characters from + - 0. No arguments: self-test.\n"
.equ USAGE_LEN, .-usage
passed:
    .ascii "PASS - 6561 sequences, Mathlib nonzero and unequal signs\n"
.equ PASS_LEN, .-passed
inputKey:  .ascii "input    "
keptKey:   .ascii "nonzero  "
runsKey:   .ascii "runs     "
sumKey:    .ascii "changes  "

.macro nextchar
.ifdef WIN64
    movzx eax, word ptr [rsi]
    add rsi, 2
.else
    movzx eax, byte ptr [rsi]
    inc rsi
.endif
.endm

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
    mov r15d, 2
    mov ecx, [rip+count]
    cmp ecx, 1
    je .Lvalid
    cmp ecx, 2
    je .Lone
    cmp ecx, 3
    jne .Lrelease
    mov rsi, [rbx+8]
.irp value,45,45,116,114,97,99,101,0
    nextchar
    cmp eax, \value
    jne .Lrelease
.endr
    mov dword ptr [rip+mode], 3
    mov rsi, [rbx+16]
    jmp .Lparse
.Lone:
    mov rsi, [rbx+8]
.irp value,45,45,97,108,108,0
    nextchar
    cmp eax, \value
    jne .Lraw
.endr
    mov dword ptr [rip+mode], 1
    jmp .Lvalid
.Lraw:
    mov dword ptr [rip+mode], 2
    mov rsi, [rbx+8]
.Lparse:
    lea rdi, [rip+input]
    xor ecx, ecx
.Laccept:
    nextchar
    test eax, eax
    jz .Lend
    cmp ecx, MAX_SIGNS
    jae .Lrelease
    cmp eax, 43
    je .Lstore
    cmp eax, 45
    je .Lstore
    cmp eax, 48
    jne .Lrelease
.Lstore:
    mov [rdi+rcx], al
    inc ecx
    jmp .Laccept
.Lend:
    mov byte ptr [rdi+rcx], 0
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
    xor r13d, r13d
    cmp dword ptr [rip+mode], 2
    jae .Lscan

# Generate 00000000, 0000000-, 0000000+, ... in the oracle's order.
.Lnext:
    mov eax, r13d
    mov ecx, 8
    mov r8d, 3
    lea rsi, [rip+alphabet]
    lea rdi, [rip+input]
.Lbase3:
    xor edx, edx
    div r8d
    dec ecx
    mov dl, [rsi+rdx]
    mov [rdi+rcx], dl
    test ecx, ecx
    jnz .Lbase3

# r12 = input cursor, r13d = row, r14d = current tag, r15 = output.
# ebx = previous nonzero tag, ebp = number of sign changes.
.Lscan:
    xor ebx, ebx
    xor ebp, ebp
    mov [rip+nkept], ebx
    mov [rip+nruns], ebx
    lea r12, [rip+input]
.Lread:
    movzx eax, byte ptr [r12]
    test eax, eax
    jz .Lcomplete
    inc r12
    xor r14d, r14d
    cmp al, 48
    je .Ltag
    inc r14d
    cmp al, 45
    je .Ltag
    inc r14d
.Ltag:
.ifdef WIN64
    mov ecx, r14d
.else
    mov edi, r14d
.endif
    call Nonzero_lean_u64_eval
    xor edx, edx
    test r14d, r14d
    setnz dl
    cmp rax, rdx
    jne .Lerror
    test eax, eax
    jz .Lread
    lea rdi, [rip+kept]
    mov ecx, [rip+nkept]
    mov dl, [r12-1]
    mov [rdi+rcx], dl
    inc dword ptr [rip+nkept]
    test ebx, ebx
    jz .Lrun
.ifdef WIN64
    mov ecx, ebx
    mov edx, r14d
.else
    mov edi, ebx
    mov esi, r14d
.endif
    call Different_lean_u64_eval
    xor edx, edx
    cmp ebx, r14d
    setne dl
    cmp rax, rdx
    jne .Lerror
    test eax, eax
    jz .Lread
    inc ebp
.Lrun:
    lea rdi, [rip+runs]
    mov ecx, [rip+nruns]
    mov dl, [r12-1]
    mov [rdi+rcx], dl
    inc dword ptr [rip+nruns]
    mov ebx, r14d
    jmp .Lread

.Lcomplete:
    mov eax, [rip+nruns]
    test eax, eax
    jz 1f
    dec eax
1:  cmp ebp, eax
    jne .Lerror
    mov eax, [rip+mode]
    cmp eax, 3
    je .Ltrace
    cmp eax, 2
    je .Lsingle
    test eax, eax
    jz .Ladvance
    mov rax, [rip+input]
    mov [r15], rax
    add r15, 8
    mov byte ptr [r15], 32
    inc r15
    call .Lvalue
.Ladvance:
    inc r13d
    cmp r13d, COMBINATIONS
    jb .Lnext
    cmp dword ptr [rip+mode], 0
    jne .Lready
    lea r12, [rip+passed]
    mov r13d, PASS_LEN
    jmp .Lsuccess

.macro key name
    lea rsi, [rip+\name]
    mov ecx, 9
    call .Lcopy
.endm
.Ltrace:
    key inputKey
    lea rsi, [rip+input]
    mov rcx, r12
    sub rcx, rsi
    call .Lline
    key keptKey
    lea rsi, [rip+kept]
    mov ecx, [rip+nkept]
    call .Lline
    key runsKey
    lea rsi, [rip+runs]
    mov ecx, [rip+nruns]
    call .Lline
    key sumKey
.Lsingle:
    call .Lvalue
    jmp .Lready
.Lcopy:
    mov rdi, r15
    rep movsb
    mov r15, rdi
    ret
.Lline:
    call .Lcopy
    jmp .Lnewline
.Lvalue:
    mov eax, ebp
    call .Lnumber
.Lnewline:
    mov byte ptr [r15], 10
    inc r15
    ret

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
