# SPDX-License-Identifier: Apache-2.0
# Return the slot for a project fd in RBX. Windows HANDLEs stay pointer-sized.
.macro fd reg
    cmp \reg, MAX_FD
    jae .Lbadfd
    mov eax, \reg
    shl eax, 5
    lea rbx, [rip+.Lhandles]
    add rbx, rax
    cmp qword ptr [rbx], 0
    je .Lbadfd
.endm

.Lread:
    fd edi
    mov rcx, [rbx]
    lea rdx, [rip+.Lmode]
    call GetConsoleMode
    test eax, eax
    jnz .Ltty_read
    mov rcx, [rbx]
    mov rdx, rsi
    mov r8d, 0x40000000
    cmp r12, r8
    cmovb r8, r12
    lea r9, [rip+.Lnbytes]
    mov qword ptr [rsp+32], 0
    call ReadFile
    test eax, eax
    jnz .Lcount
    call GetLastError
    cmp eax, 109                    # EOF on a pipe
    je .Lzero
    cmp eax, 38
    je .Lzero
    jmp .Lio
.Ltty_read:
    # Read Unicode without changing the console code page. Ctrl+Z ends input.
    mov rax, r12
    xor edx, edx
    mov ecx, 3
    div rcx
    mov r8d, 16384
    cmp rax, r8
    cmovb r8, rax
    test r8d, r8d
    jz .Linvalid
    mov rcx, [rbx]
    lea rdx, [rip+.Lconsole]
    lea r9, [rip+.Lnbytes]
    mov qword ptr [rsp+32], 0
    call ReadConsoleW
    test eax, eax
    jz .Lerror
    mov r9d, [rip+.Lnbytes]
    test r9d, r9d
    jz .Lzero
    cmp word ptr [rip+.Lconsole], 26
    je .Lzero
    mov ecx, 65001
    mov edx, 0x80
    lea r8, [rip+.Lconsole]
    mov [rsp+32], rsi
    mov [rsp+40], r12d
    mov qword ptr [rsp+48], 0
    mov qword ptr [rsp+56], 0
    call WideCharToMultiByte
    test eax, eax
    jz .Lio
    jmp .Lreturn

.Lwritev:
    fd edi
    xor r14d, r14d
    mov r15, r12
    mov r13, rsi
1:  test r15, r15
    jz 2f
    mov rsi, [r13]
    mov r12, [r13+8]
    call .Lwrite_one
    test rax, rax
    js .Lreturn
    add r14, rax
    cmp rax, r12
    jne 2f
    add r13, 16
    dec r15
    jmp 1b
2:  mov rax, r14
    jmp .Lreturn
.Lwrite:
    fd edi
    call .Lwrite_one
    jmp .Lreturn
.Lwrite_one:
    sub rsp, 56
    xor eax, eax
    test r12, r12
    jz .Lwrite_ret
    mov rcx, [rbx]
    lea rdx, [rip+.Lmode]
    call GetConsoleMode
    test eax, eax
    jz .Lbytes
    mov ecx, 65001
    mov edx, 8
    mov r8, rsi
    mov r9d, 16384
    cmp r12, r9
    jbe 2f
1:  mov al, [rsi+r9]
    and al, 0xc0
    cmp al, 0x80
    jne 3f
    dec r9d
    cmp r9d, 16380
    ja 1b
    jmp .Lbytes
2:  mov r9d, r12d
3:  mov [rsp+48], r9d
    lea rax, [rip+.Lconsole]
    mov [rsp+32], rax
    mov dword ptr [rsp+40], 16384
    call MultiByteToWideChar
    test eax, eax
    jz .Lbytes
    mov rcx, [rbx]
    lea rdx, [rip+.Lconsole]
    mov r8d, eax
    mov [rsp+40], eax
    lea r9, [rip+.Lnbytes]
    mov qword ptr [rsp+32], 0
    call WriteConsoleW
    test eax, eax
    jz .Lwrite_fail
    mov eax, [rsp+40]
    cmp eax, [rip+.Lnbytes]
    jne .Lwrite_fail
    mov eax, [rsp+48]
    jmp .Lwrite_ret
.Lbytes:
    test dword ptr [rbx+16], 0x400
    jz 1f
    mov rcx, [rbx]
    xor edx, edx
    xor r8d, r8d
    mov r9d, 2
    call SetFilePointerEx
    test eax, eax
    jz .Lwrite_fail
1:
    mov rcx, [rbx]
    mov rdx, rsi
    mov r8d, 0x40000000
    cmp r12, r8
    cmovb r8, r12
    lea r9, [rip+.Lnbytes]
    mov qword ptr [rsp+32], 0
    call WriteFile
    test eax, eax
    jz .Lwrite_fail
    mov eax, [rip+.Lnbytes]
    jmp .Lwrite_ret
.Lwrite_fail:
    mov rax, -5
.Lwrite_ret:
    add rsp, 56
    ret
.Lcount:
    mov eax, [rip+.Lnbytes]
    jmp .Lreturn

# ECX = parent fd or AT_FDCWD, RDX = UTF-8 name, R8 = wide output.
# For directory-relative operations use the path of the open directory.
# In a relative component reject drive/stream syntax and native backslashes.
.Lpath_at:
    push rbx
    push rdi
    push rsi
    sub rsp, 32
    mov rsi, rdx
    mov rdi, r8
    lea rbx, [rdi+PATH_CHARS*2]
    cmp ecx, -100
    je .Lconvert_name
    cmp ecx, MAX_FD
    jae .Lpath_failed
    cmp byte ptr [rsi], '/'
    je .Lpath_failed
    xor eax, eax
1:  mov dl, [rsi+rax]
    cmp dl, ':'
    je .Lpath_failed
    cmp dl, 92
    je .Lpath_failed
    inc rax
    test dl, dl
    jnz 1b
    shl ecx, 5
    lea rax, [rip+.Lhandles]
    mov rcx, [rax+rcx]
    mov rdx, rdi
    mov r8d, PATH_CHARS
    xor r9d, r9d
    call GetFinalPathNameByHandleW
    test eax, eax
    jz .Lpath_failed
    cmp eax, PATH_CHARS-2
    jae .Lpath_failed
    lea rdi, [rdi+rax*2]
    cmp word ptr [rdi-2], 92
    je .Lconvert_name
    mov word ptr [rdi], 92
    add rdi, 2
.Lconvert_name:
    mov rcx, rsi
    mov rdx, rdi
    mov r8, rbx
    sub r8, rdi
    shr r8, 1
    call .Lwide
    test eax, eax
    jz .Lpath_failed
1:  cmp word ptr [rdi], '/'
    jne 2f
    mov word ptr [rdi], 92
2:  add rdi, 2
    cmp word ptr [rdi-2], 0
    jne 1b
    jmp .Lpath_ret
.Lpath_failed:
    xor eax, eax
.Lpath_ret:
    add rsp, 32
    pop rsi
    pop rdi
    pop rbx
    ret

.macro path_at parent, name, dest=.Lpath
    mov ecx, \parent
    mov rdx, \name
    lea r8, [rip+\dest]
    call .Lpath_at
    test eax, eax
    jz .Linvalid
.endm

.Lopen:
    mov r12d, esi
    mov rsi, rdi
    mov edi, -100
.Lopenat:
    path_at edi, rsi
    jmp .Lopen_flags
.Lopen_self:
    xor r12d, r12d
    xor ecx, ecx
    lea rdx, [rip+.Lpath]
    mov r8d, PATH_CHARS
    call GetModuleFileNameW
    test eax, eax
    jz .Lerror
    cmp eax, PATH_CHARS
    jae .Ltoolong
.Lopen_flags:
    mov edx, 0x80000000             # GENERIC_READ
    test r12d, 1
    jz 1f
    mov edx, 0x40000000
1:  test r12d, 2
    jz 2f
    mov edx, 0xc0000000
2:  mov r9d, 3                      # OPEN_EXISTING
    test r12d, 0x40                 # O_CREAT
    jz 3f
    mov r9d, 4                      # OPEN_ALWAYS
    test r12d, 0x80
    jz 3f
    mov r9d, 1                      # CREATE_NEW
    jmp 4f
3:  test r12d, 0x200
    jz 4f
    xor r9d, 6                      # OPEN_EXISTING -> 5, OPEN_ALWAYS -> 2
4:  mov eax, 0x02000000             # FILE_FLAG_BACKUP_SEMANTICS
    test r12d, 0x20000
    jz 5f
    or eax, 0x00200000              # FILE_FLAG_OPEN_REPARSE_POINT
5:  mov [rsp+32], r9d
    mov [rsp+40], eax
    mov qword ptr [rsp+48], 0
    lea rcx, [rip+.Lpath]
    mov r8d, 7
    xor r9d, r9d
    call CreateFileW
    cmp rax, -1
    je .Lerror
    mov rdi, rax
    test r12d, 0x30000
    jz .Lslot
    mov rcx, rdi
    lea rdx, [rip+.Linfo]
    call GetFileInformationByHandle
    test eax, eax
    jz .Lreject_file
    test r12d, 0x20000
    jz 1f
    test dword ptr [rip+.Linfo], 0x400
    jnz .Lreject_file
1:  test r12d, 0x10000
    jz .Lslot
    test dword ptr [rip+.Linfo], 16
    jnz .Lslot
    mov rcx, rdi
    call CloseHandle
    jmp .Lnotdir
.Lreject_file:
    mov rcx, rdi
    call CloseHandle
    mov rax, -40                    # ELOOP on an unfollowed link
    jmp .Lreturn
.Lslot:
    lea rbx, [rip+.Lhandles+3*FD_BYTES]
    mov eax, 3
1:  cmp qword ptr [rbx], 0
    je 2f
    add rbx, FD_BYTES
    inc eax
    cmp eax, MAX_FD
    jb 1b
    mov rcx, rdi
    call CloseHandle
    mov rax, -24
    jmp .Lreturn
2:  mov [rbx], rdi
    mov qword ptr [rbx+8], 0
    mov [rbx+16], r12d
    mov qword ptr [rbx+24], 0
    jmp .Lreturn

.Lclose:
    fd edi
    mov rcx, [rbx+8]
    test rcx, rcx
    jz 1f
    cmp rcx, -1
    je 1f
    call FindClose
1:  mov rcx, [rbx+24]
    test rcx, rcx
    jz 2f
    call ReleaseMutex
    mov rcx, [rbx+24]
    call CloseHandle
2:  mov rcx, [rbx]
    mov qword ptr [rbx], 0
    call CloseHandle
    jmp .Lbool

.Lstat:
    xor r13d, r13d
    jmp .Lstat_path
.Llstat:
    mov r13d, 0x100
.Lstat_path:
    mov r12, rsi
    mov rsi, rdi
    mov edi, -100
.Lfstatat:
    path_at edi, rsi
    mov eax, 0x02000000
    test r13d, 0x100
    jz 1f
    or eax, 0x00200000
1:  lea rcx, [rip+.Lpath]
    xor edx, edx
    mov r8d, 7
    xor r9d, r9d
    mov dword ptr [rsp+32], 3
    mov [rsp+40], eax
    mov qword ptr [rsp+48], 0
    call CreateFileW
    cmp rax, -1
    je .Lerror
    mov rbx, rax
    mov rcx, rax
    lea rdx, [rip+.Linfo]
    call GetFileInformationByHandle
    mov edi, eax
    mov rcx, rbx
    call CloseHandle
    test edi, edi
    jz .Lio
    jmp .Lstat_result
.Lfstat:
    fd edi
    mov r12, rsi
    mov rcx, [rbx]
    lea rdx, [rip+.Linfo]
    call GetFileInformationByHandle
    test eax, eax
    jz .Lerror
.Lstat_result:
    # Populate the fields used by the project's x86-64 stat consumers.
    mov rdi, r12
    mov ecx, 18
    xor eax, eax
    rep stosq
    lea rdx, [rip+.Linfo]
    mov eax, [rdx+28]
    mov [r12], rax
    mov eax, [rdx+48]
    mov ecx, [rdx+44]
    shl rcx, 32
    or rax, rcx
    mov [r12+8], rax
    mov eax, [rdx+40]
    mov [r12+16], rax
    mov eax, 0x81ed                # regular, readable/executable
    test dword ptr [rdx], 16
    jz 1f
    mov eax, 0x41ed
1:  test dword ptr [rdx], 0x400
    jz 2f
    mov eax, 0xa1ff
2:  mov [r12+24], eax
    mov eax, [rdx+32]
    shl rax, 32
    mov ecx, [rdx+36]
    or rax, rcx
    mov [r12+48], rax
    jmp .Lzero

.Lgetcwd:
    mov ecx, PATH_CHARS
    lea rdx, [rip+.Lpath]
    call GetCurrentDirectoryW
    test eax, eax
    jz .Lerror
    cmp eax, PATH_CHARS
    jae .Ltoolong
    lea rcx, [rip+.Lpath]
    mov rdx, rdi
    mov r8d, esi
    call .Lutf8
    test eax, eax
    jz .Ltoolong
    mov rax, rdi
    call .Lslash
    sub rax, rdi
    inc rax
    jmp .Lreturn

.Lfullpath:
    path_at -100, rdi
    lea rcx, [rip+.Lpath]
    mov edx, PATH_CHARS
    lea r8, [rip+.Lother]
    xor r9d, r9d
    call GetFullPathNameW
    test eax, eax
    jz .Lerror
    cmp eax, PATH_CHARS
    jae .Ltoolong
    cmp word ptr [rip+.Lother+2], ':'
    jne .Linvalid
    lea rcx, [rip+.Lother]
    mov rdx, rsi
    mov r8d, r12d
    call .Lutf8
    test eax, eax
    jz .Ltoolong
    mov rax, rsi
    call .Lslash
    sub rax, rsi
    jmp .Lreturn
