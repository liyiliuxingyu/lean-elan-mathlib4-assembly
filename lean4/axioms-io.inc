# SPDX-License-Identifier: Apache-2.0
# Convert one nonempty argument to UTF-8. Keep the original wide file name.
.Largument:
.ifdef WIN64
    sub rsp, 72
    mov [rsp+32], rdi
    mov qword ptr [rsp+40], NAME_CAP
    mov qword ptr [rsp+48], 0
    mov qword ptr [rsp+56], 0
    mov r8, rsi
    mov r9d, -1
    mov edx, 0x80
    mov ecx, 65001
    call WideCharToMultiByte
    add rsp, 72
    cmp eax, 2
    jb .Lusage
.else
    cmp byte ptr [rsi], 0
    je .Lusage
    mov ecx, NAME_CAP
1:  lodsb
    stosb
    test al, al
    jz 2f
    dec ecx
    jnz 1b
    jmp .Lusage
2:
.endif
    ret

# RSI bytes -> zeroed, page-aligned, non-executable memory in RAX.
.Lallocate:
.ifdef WIN64
    push rbp
    mov rbp, rsp
    and rsp, -16
    sub rsp, 32
    xor ecx, ecx
    mov rdx, rsi
    mov r8d, 0x3000
    mov r9d, 4
    call VirtualAlloc
    mov rsp, rbp
    pop rbp
    test rax, rax
    jz .Lsize
.else
    xor edi, edi
    mov edx, 3
    mov r10d, 0x22
    mov r8, -1
    xor r9d, r9d
    mov eax, 9
    syscall
    test rax, rax
    js .Lsize
.endif
    ret

# Read a bounded private copy. The final short read also checks for growth.
.Lread_graph:
.ifdef WIN64
    sub rsp, 72
    mov rcx, rsi
    mov edx, 0x80000000
    mov r8d, 1
    xor r9d, r9d
    mov qword ptr [rsp+32], 3
    mov qword ptr [rsp+40], 128
    mov qword ptr [rsp+48], 0
    call CreateFileW
    cmp rax, -1
    je .Lio
    mov rbx, rax
    mov rcx, rax
    lea rdx, [rip+bytes]
    call GetFileSizeEx
    test eax, eax
    jz .Lio
    mov r13, [rip+bytes]
.else
    mov eax, 257
    mov edi, -100
    xor edx, edx
    xor r10d, r10d
    syscall
    test rax, rax
    js .Lio
    mov rbx, rax
    mov edi, ebx
    xor esi, esi
    mov edx, 2
    mov eax, 8
    syscall
    test rax, rax
    js .Lio
    mov [rip+bytes], rax
    mov r13, rax
    xor edx, edx
    mov eax, 8
    syscall
    test rax, rax
    jnz .Lio
.endif
    cmp r13, MAX_FILE
    ja .Lsize
    cmp r13, 24
    jb .Lbad
    inc r13
    mov rsi, r13
    call .Lallocate
    mov r12, rax
    mov r14, rax
.Lread:
.ifdef WIN64
    mov rcx, rbx
    mov rdx, r14
    mov r8d, r13d
    lea r9, [rip+count]
    mov qword ptr [rsp+32], 0
    call ReadFile
    test eax, eax
    jz .Lio
    mov eax, [rip+count]
.else
    mov edi, ebx
    mov rsi, r14
    mov edx, r13d
    xor eax, eax
    syscall
    cmp rax, -4
    je .Lread
.endif
    test rax, rax
    js .Lio
    jz .Lclose
    add r14, rax
    sub r13, rax
    ja .Lread
    jmp .Lbad
.Lclose:
    cmp r13, 1
    jne .Lbad
.ifdef WIN64
    mov rcx, rbx
    call CloseHandle
    test eax, eax
    jz .Lio
    add rsp, 72
.else
    mov edi, ebx
    mov eax, 3
    syscall
    test eax, eax
    jnz .Lio
.endif
    ret

# Write an entire span. Preserve the traversal and formatting cursors.
# RDI = descriptor, RSI = data, RDX = length. All text spans end at a
# complete row. No console code page changes are made on Windows.
.Lsend:
    test rdx, rdx
    jz .Lsent
.ifdef WIN64
    push rbp
    mov rbp, rsp
    push rbx
    push r12
    push r13
    push r14
    push r15
    and rsp, -16
    sub rsp, 64
    mov r12, rsi
    mov r13, rdx
    mov ecx, -10
    sub ecx, edi
    call GetStdHandle
    mov rbx, rax
    mov rcx, rax
    lea rdx, [rip+count]
    call GetConsoleMode
    test eax, eax
    jz .Lfile_out
    cmp edi, 1
    jne 1f
    cmp dword ptr [rip+mode], MASKS
    je .Lwrite_error
    cmp dword ptr [rip+mode], ROUTES
    je .Lwrite_error                   # never send binary data to a console
1:  mov r8, r12
    mov r9d, r13d
    lea r12, [rip+wide]
    mov [rsp+32], r12
    mov qword ptr [rsp+40], BUFFER
    mov edx, 8
    mov ecx, 65001
    call MultiByteToWideChar
    test eax, eax
    jz .Lwrite_error
    mov r13d, eax
.Lconsole_part:
    mov r8d, 16000
    cmp r13d, r8d
    cmovb r8d, r13d
    movzx eax, word ptr [r12+r8*2-2]
    and eax, 0xfc00
    cmp eax, 0xd800
    jne 2f
    dec r8d
2:  mov rcx, rbx
    mov rdx, r12
    lea r9, [rip+count]
    mov qword ptr [rsp+32], 0
    call WriteConsoleW
    test eax, eax
    jz .Lwrite_error
    mov eax, [rip+count]
    test eax, eax
    jz .Lwrite_error
    lea r12, [r12+rax*2]
    sub r13d, eax
    ja .Lconsole_part
    jne .Lwrite_error
    jmp .Lrestore
.Lfile_out:
    mov rcx, rbx
    mov rdx, r12
    mov r8d, r13d
    lea r9, [rip+count]
    mov qword ptr [rsp+32], 0
    call WriteFile
    test eax, eax
    jz .Lwrite_error
    mov eax, [rip+count]
    test eax, eax
    jz .Lwrite_error
    add r12, rax
    sub r13, rax
    ja .Lfile_out
    jne .Lwrite_error
.Lrestore:
    lea rsp, [rbp-40]
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    pop rbp
.else
.Lfile_out:
    mov eax, 1
    syscall
    cmp rax, -4
    je .Lfile_out
    test rax, rax
    jle .Lwrite_error
    add rsi, rax
    sub rdx, rax
    ja .Lfile_out
    jne .Lwrite_error
.endif
.Lsent:
    ret

.macro message label, length, code, fd
    lea rsi, [rip+\label]
    mov edx, \length
    mov r14d, \code
    mov edi, \fd
    jmp .Lmessage
.endm
.Lhelp:
    message usage, USAGE_LEN, 0, 1
.Lmiss:
    message missing, MISSING_LEN, 1, 2
.Lusage:
    message usage, USAGE_LEN, 2, 2
.Lio:
    message error_io, IO_LEN, 3, 2
.Lbad:
    message invalid, INVALID_LEN, 4, 2
.Lsize:
    message limit, LIMIT_LEN, 5, 2
.Lmessage:
    mov rsp, [rip+saved_sp]
    call .Lsend
    jmp .Lexit
.Lwrite_error:
    mov r14d, 3
    jmp .Lexit
.Lsuccess:
    xor r14d, r14d
.Lexit:
    mov rsp, [rip+saved_sp]
.ifdef WIN64
    mov rcx, [rip+argv]
    test rcx, rcx
    jz 1f
    call LocalFree
1:  mov ecx, r14d
    call ExitProcess
.else
    mov edi, r14d
    mov eax, 60
    syscall
.endif
    ud2
