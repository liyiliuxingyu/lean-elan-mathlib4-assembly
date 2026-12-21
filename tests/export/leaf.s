# SPDX-License-Identifier: Apache-2.0
# Exercise real leaf functions from reassembled Lean SDK and Mathlib exports.
# No C startup code, Lean loader, allocator or standard library is linked.
.intel_syntax noprefix
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
pass: .ascii "PASS: 12 functions, 133136 results (Lean SDK + Mathlib)\n"
.Lpass_end:
fail: .ascii "FAIL: export result mismatch\n"
.Lfail_end:

.macro call_byte symbol
.ifdef WIN64
    mov ecx,r12d
.else
    mov edi,r12d
.endif
    call \symbol
.endm

.macro call_bool symbol
.ifdef WIN64
    mov ecx,r13d
    mov edx,r14d
    mov r8d,r15d
.else
    mov edi,r13d
    mov esi,r14d
    mov edx,r15d
.endif
    call \symbol
.endm

.macro call_pair symbol
.ifdef WIN64
    mov rcx,r13
    mov rdx,r14
.else
    mov rdi,r13
    mov rsi,r14
.endif
    call \symbol
.endm

.text
.globl export_entry
.ifdef WIN64
.seh_proc export_entry
.endif
export_entry:
.ifdef WIN64
    sub rsp,56
    .seh_stackalloc 56
    .seh_endprologue
.endif
    xor r12d,r12d
.Lbytes:
    xor r13d,r13d
    xor r14d,r14d
    xor r15d,r15d
    cmp r12d,'0'
    jb .Lcheck
    cmp r12d,'9'
    jbe .Ldigit
    cmp r12d,'A'
    jb .Lcheck
    cmp r12d,'Z'
    jbe .Lupper
    cmp r12d,'a'
    jb .Lcheck
    cmp r12d,'z'
    ja .Lcheck
    inc r14d
    jmp .Lcheck
.Ldigit:
    inc r15d
    jmp .Lcheck
.Lupper:
    inc r13d
.Lcheck:
    mov ebp,1
    call_byte lp_mathlib_UInt8_isASCIIUpper
    cmp al,r13b
    jne .Lfail
    inc ebp
    call_byte lp_mathlib_UInt8_isASCIILower
    cmp al,r14b
    jne .Lfail
    inc ebp
    mov ebx,r13d
    or ebx,r14d
    call_byte lp_mathlib_UInt8_isASCIIAlpha
    cmp al,bl
    jne .Lfail
    inc ebp
    call_byte lp_mathlib_UInt8_isASCIIDigit
    cmp al,r15b
    jne .Lfail
    inc ebp
    or ebx,r15d
    call_byte lp_mathlib_UInt8_isASCIIAlphanum
    cmp al,bl
    jne .Lfail
    inc ebp
    call_byte lp_mathlib_UInt8_toChar
    cmp eax,r12d
    jne .Lfail
    inc ebp
    mov ebx,r13d
    shl ebx,5
    add ebx,r12d
    call_byte l_UInt8_toAsciiLower
    cmp al,bl
    jne .Lfail
    inc ebp
    mov ebx,r14d
    shl ebx,5
    neg ebx
    add ebx,r12d
    call_byte l_UInt8_toAsciiUpper
    cmp al,bl
    jne .Lfail
    inc r12d
    cmp r12d,256
    jb .Lbytes

    xor r12d,r12d
.Lbool:
    mov r13d,r12d
    and r13d,1
    mov r14d,r12d
    shr r14d,1
    and r14d,1
    mov r15d,r12d
    shr r15d,2
    lea ebx,[r13+r14]
    add ebx,r15d
    mov ebp,9
    call_bool lp_mathlib_Bool_xor3
    mov ecx,ebx
    and ecx,1
    cmp al,cl
    jne .Lfail
    inc ebp
    shr ebx,1
    call_bool lp_mathlib_Bool_carry
    cmp al,bl
    jne .Lfail
    inc r12d
    cmp r12d,8
    jb .Lbool

    xor r13d,r13d
    mov r14,-1
    mov r12d,65536
.Lwords:
    # Unsigned extrema over deterministic values including both boundaries.
    mov rbx,r13
    mov r15,r14
    cmp rbx,r15
    jbe 1f
    xchg rbx,r15
1:  mov ebp,11
    call_pair l_instMinUInt64___lam__0
    cmp rax,rbx
    jne .Lfail
    inc ebp
    call_pair l_instMaxUInt64___lam__0
    cmp rax,r15
    jne .Lfail
    mov rax,6364136223846793005
    imul r13,rax
    inc r13
    mov rax,1442695040888963407
    imul r14,rax
    inc r14
    dec r12d
    jnz .Lwords

    xor ebp,ebp
    lea r12,[rip+pass]
    lea r13,[rip+.Lpass_end]
    jmp .Lprint
.Lfail:
    lea r12,[rip+fail]
    lea r13,[rip+.Lfail_end]
.Lprint:
    sub r13,r12
.ifdef WIN64
    mov ecx,-11
    call GetStdHandle
    mov rcx,rax
    mov rdx,r12
    mov r8d,r13d
    lea r9,[rsp+40]
    mov qword ptr [rsp+32],0
    call WriteFile
    mov ecx,ebp
    call ExitProcess
    ud2
    .seh_endproc
.else
    mov eax,1
    mov edi,1
    mov rsi,r12
    mov edx,r13d
    syscall
    mov edi,ebp
    mov eax,60
    syscall
    ud2
.section .note.GNU-stack,"",@progbits
.endif
