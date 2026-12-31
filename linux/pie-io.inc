# SPDX-License-Identifier: Apache-2.0
# Host boundary. The linker accepts positional paths, never paths from metadata.
.ifdef WIN64
.globl win_start
win_start:
    and rsp,-16
    sub rsp,48
    call GetCommandLineW
    mov rcx,rax
    lea rdx,[rsp+32]
    call CommandLineToArgvW
    test rax,rax
    jz .Lpie_usage
    mov edi,[rsp+32]
    mov rsi,rax
    jmp .Lpie_main

.Lpie_reserve:
    sub rsp,40
    xor ecx,ecx
    mov edx,edi
    mov r8d,0x3000
    mov r9d,4
    call VirtualAlloc
    test rax,rax
    jz .Lpie_mem_bad
    add rsp,40
    ret

# RDI name, ESI size limit. Return RAX data and RDX length.
.Lpie_load:
    sub rsp,104
    mov [rsp+96],esi
    mov rcx,rdi
    mov edx,0x80000000
    mov r8d,1
    xor r9d,r9d
    mov qword ptr [rsp+32],3
    mov qword ptr [rsp+40],0x08000080
    mov qword ptr [rsp+48],0
    call CreateFileW
    cmp rax,-1
    je .Lpie_open_bad
    mov [rsp+56],rax
    mov rcx,rax
    call GetFileType
    cmp eax,1
    jne .Lpie_open_bad
    mov rcx,[rsp+56]
    lea rdx,[rsp+64]
    call GetFileSizeEx
    test eax,eax
    jz .Lpie_open_bad
    mov rdi,[rsp+64]
    test rdi,rdi
    jle .Lpie_open_bad
    mov eax,[rsp+96]
    cmp rdi,rax
    ja .Lpie_open_bad
    call .Lpie_reserve
    mov [rsp+72],rax
    mov qword ptr [rsp+80],0
1:  mov rcx,[rsp+56]
    mov rdx,[rsp+72]
    add rdx,[rsp+80]
    mov r8,[rsp+64]
    sub r8,[rsp+80]
    mov eax,4194304
    cmp r8,rax
    cmova r8,rax
    lea r9,[rsp+88]
    mov qword ptr [rsp+32],0
    call ReadFile
    test eax,eax
    jz .Lpie_open_bad
    mov eax,[rsp+88]
    test eax,eax
    jz .Lpie_open_bad
    add rax,[rsp+80]
    mov [rsp+80],rax
    cmp rax,[rsp+64]
    jb 1b
    jne .Lpie_open_bad
    mov rcx,[rsp+56]
    call CloseHandle
    test eax,eax
    jz .Lpie_open_bad
    mov rax,[rsp+72]
    mov rdx,[rsp+64]
    add rsp,104
    ret

.Lpie_write:
    sub rsp,88
    mov [rsp+64],rsi
    mov [rsp+72],rdx
    mov rcx,rdi
    mov edx,0x40000000
    xor r8d,r8d
    xor r9d,r9d
    mov qword ptr [rsp+32],1            # CREATE_NEW
    mov qword ptr [rsp+40],128
    mov qword ptr [rsp+48],0
    call CreateFileW
    cmp rax,-1
    je .Lpie_out_bad
    mov [rsp+56],rax
1:  mov rcx,[rsp+56]
    mov rdx,[rsp+64]
    mov r8d,4194304
    cmp [rsp+72],r8
    cmovb r8,[rsp+72]
    lea r9,[rsp+80]
    mov qword ptr [rsp+32],0
    call WriteFile
    test eax,eax
    jz .Lpie_out_bad
    mov eax,[rsp+80]
    test eax,eax
    jz .Lpie_out_bad
    add [rsp+64],rax
    sub [rsp+72],rax
    jb .Lpie_out_bad
    jne 1b
    mov rcx,[rsp+56]
    call CloseHandle
    test eax,eax
    jz .Lpie_out_bad
    add rsp,88
    ret

.Lpie_exit:
    cld
    and rsp,-16
    sub rsp,64
    mov ecx,-11
    test ebx,ebx
    jz 1f
    dec ecx
1:  call GetStdHandle
    mov rcx,rax
    mov rdx,rsi
    xor r8d,r8d
1:  cmp byte ptr [rsi+r8],0
    je 2f
    inc r8d
    jmp 1b
2:  lea r9,[rsp+48]
    mov qword ptr [rsp+32],0
    call WriteFile
    mov ecx,ebx
    call ExitProcess
.else
.globl _start
_start:
    mov rdi,[rsp]
    lea rsi,[rsp+8]
    jmp .Lpie_main

.Lpie_reserve:
    mov esi,edi
    xor edi,edi
    mov edx,3
    mov r10d,0x22
    mov r8,-1
    xor r9d,r9d
    mov eax,9
    syscall
    cmp rax,-4095
    jae .Lpie_mem_bad
    ret

.Lpie_load:
    sub rsp,168
    mov [rsp+144],esi
    mov esi,0x20800                     # O_NOFOLLOW | O_NONBLOCK
    xor edx,edx
    mov eax,2
    syscall
    test rax,rax
    js .Lpie_open_bad
    mov r8,rax
    mov edi,eax
    mov rsi,rsp
    mov eax,5
    syscall
    test rax,rax
    jne .Lpie_open_bad
    mov eax,[rsp+24]
    and eax,0xf000
    cmp eax,0x8000
    jne .Lpie_open_bad
    mov rsi,[rsp+48]
    test rsi,rsi
    jle .Lpie_open_bad
    mov eax,[rsp+144]
    cmp rsi,rax
    ja .Lpie_open_bad
    xor edi,edi
    mov edx,1
    mov r10d,2
    xor r9d,r9d
    mov eax,9
    syscall
    cmp rax,-4095
    jae .Lpie_mem_bad
    mov [rsp+152],rax
    mov edi,r8d
    mov eax,3
    syscall
    test rax,rax
    jne .Lpie_open_bad
    mov rax,[rsp+152]
    mov rdx,[rsp+48]
    add rsp,168
    ret

.Lpie_write:
    mov r8,rdx
    mov r9,rsi
    mov esi,193                         # O_WRONLY | O_CREAT | O_EXCL
    .ifdef PIE_TEXT_OUTPUT
    mov edx,420                         # 0644 for assembly text
    .else
    mov edx,493                         # 0755, subject to umask
    .endif
    mov eax,2
    syscall
    test rax,rax
    js .Lpie_out_bad
    mov edi,eax
    mov rsi,r9
    mov rdx,r8
1:  mov eax,1
    syscall
    cmp rax,-4
    je 1b
    test rax,rax
    jle .Lpie_out_bad
    add rsi,rax
    sub rdx,rax
    jb .Lpie_out_bad
    jne 1b
    mov eax,3
    syscall
    test eax,eax
    jnz .Lpie_out_bad
    ret

.Lpie_exit:
    mov edi,1
    test ebx,ebx
    jz 1f
    inc edi
1:  xor edx,edx
2:  cmp byte ptr [rsi+rdx],0
    je 3f
    inc edx
    jmp 2b
3:  mov eax,1
    syscall
    mov edi,ebx
    mov eax,60
    syscall
.endif
