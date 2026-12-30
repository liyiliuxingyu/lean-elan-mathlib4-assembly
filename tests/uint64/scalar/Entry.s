# SPDX-License-Identifier: Apache-2.0
# One unmodified object per Mathlib.Data.UInt export. Windows lean-link
# adds the six group prefixes. ELF builds use objcopy on the symbol names.
.intel_syntax noprefix
.bss
.balign 16
rows:       .skip 8192
decimal:    .skip 24
.ifdef WIN64
argc:       .skip 4
written:    .skip 4
.data
.balign 8
buffer:     .quad rows
.section .rdata,"dr"
.else
.section .rodata
.endif
usage:
    .ascii "Usage: byte-table [0..255]\n"
    .ascii "Columns: byte upper lower alpha digit alphanum codepoint\n"
.equ USAGE_LEN, .-usage

.text
.ifdef WIN64
.globl win_start
win_start:
    sub rsp, 40
    call GetCommandLineW
    mov rcx, rax
    lea rdx, [rip+argc]
    call CommandLineToArgvW
    test rax, rax
    jz .Lbad
    mov rbx, rax
    mov ecx, [rip+argc]
    mov rsi, [rbx+8]
.else
.globl _start
_start:
    mov rcx, [rsp]
    mov rsi, [rsp+16]
.endif
    xor r12d, r12d
    mov r13d, 256
    mov r14d, 2
    cmp ecx, 1
    je .Lvalid
    cmp ecx, 2
    jne .Lrelease
    xor ecx, ecx
.Lparse:
.ifdef WIN64
    movzx eax, word ptr [rsi]
    add rsi, 2
.else
    movzx eax, byte ptr [rsi]
    inc rsi
.endif
    test eax, eax
    jz .Lsingle
    sub eax, 48
    cmp eax, 9
    ja .Lrelease
    inc ecx
    cmp ecx, 3
    ja .Lrelease
    imul r12d, r12d, 10
    add r12d, eax
    cmp r12d, 255
    ja .Lrelease
    jmp .Lparse
.Lsingle:
    test ecx, ecx
    jz .Lrelease
    lea r13d, [r12+1]
.Lvalid:
    xor r14d, r14d
.Lrelease:
.ifdef WIN64
    mov rcx, rbx
    call LocalFree
.endif
    test r14d, r14d
    jnz .Lbad
.ifdef WIN64
    mov r15, [rip+buffer]
.else
    lea r15, [rip+rows]
.endif

# The arguments and results use the zero-extended UInt64 bridge.
.macro column prefix
    mov byte ptr [r15], 32
    inc r15
.ifdef WIN64
    mov ecx, r12d
.else
    mov edi, r12d
.endif
    call \prefix\()_lean_u64_eval
    cmp rax, 255
    ja .Lerror
    call .Lnumber
.endm
.Lrow:
    mov eax, r12d
    call .Lnumber
    column Upper
    column Lower
    column Alpha
    column Digit
    column Alphanum
    column ToChar
    mov byte ptr [r15], 10
    inc r15
    inc r12d
    cmp r12d, r13d
    jb .Lrow
    lea r12, [rip+rows]
    mov r13, r15
    sub r13, r12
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
