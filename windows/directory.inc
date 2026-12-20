# SPDX-License-Identifier: Apache-2.0
# Directory-relative operations for the offline manager and cache restorer.
.section .rdata,"dr"
.Lwildcard: .asciz "*"
.Lhex: .ascii "0123456789abcdef"
.data
.balign 2
.Lmutex: .short 'L','o','c','a','l',92,'L','e','a','n','A','s','m','-'
.Lmutex_key: .skip 48
.short 0
.text

.Lrandom:
    test r12, r12
    jnz .Linvalid
    xor ecx, ecx
    mov rdx, rdi
    mov r8d, esi
    mov r9d, 2                      # BCRYPT_USE_SYSTEM_PREFERRED_RNG
    call BCryptGenRandom
    test eax, eax
    jnz .Lio
    mov eax, esi
    jmp .Lreturn

.Lsync:
    fd edi
    mov rcx, [rbx]
    call FlushFileBuffers
    jmp .Lbool

# A per-volume, per-file mutex also works on directory handles, unlike a
# Windows byte-range lock. Its lifetime follows the selected descriptor.
.Llock:
    fd edi
    cmp qword ptr [rbx+24], 0
    jne .Lzero
    mov rcx, [rbx]
    lea rdx, [rip+.Linfo]
    call GetFileInformationByHandle
    test eax, eax
    jz .Lerror
    lea rdi, [rip+.Lmutex_key]
    lea rsi, [rip+.Lhex]
    mov edx, [rip+.Linfo+28]
    mov ecx, 8
    call .Lformat_key
    mov rdx, [rip+.Linfo+44]
    mov ecx, 16
    call .Lformat_key
    xor ecx, ecx
    xor edx, edx
    lea r8, [rip+.Lmutex]
    call CreateMutexW
    test rax, rax
    jz .Lerror
    mov [rbx+24], rax
    mov rcx, rax
    mov edx, 30000
    call WaitForSingleObject
    test eax, eax
    jz .Lzero
    cmp eax, 0x80
    je .Lzero
    jmp .Lio
.Lformat_key:
    mov eax, edx
    and eax, 15
    movzx eax, byte ptr [rsi+rax]
    stosw
    shr rdx, 4
    dec ecx
    jnz .Lformat_key
    ret

.Ldup:
    fd edi
    call GetCurrentProcess
    mov rcx, rax
    mov rdx, [rbx]
    mov r8, rax
    lea r9, [rsp+96]
    mov qword ptr [rsp+32], 0
    mov qword ptr [rsp+40], 0
    mov qword ptr [rsp+48], 2
    call DuplicateHandle
    test eax, eax
    jz .Lerror
    mov rdi, [rsp+96]
    mov r12d, [rbx+16]
    jmp .Lslot

.Lsendfile:
    fd esi
    mov rcx, [rbx]
    lea rdx, [rip+.Lconsole]
    mov r8d, 32768
    cmp r13, r8
    cmovb r8, r13
    lea r9, [rip+.Lnbytes]
    mov qword ptr [rsp+32], 0
    call ReadFile
    test eax, eax
    jz .Lerror
    fd edi
    mov r12d, [rip+.Lnbytes]
    lea rsi, [rip+.Lconsole]
    call .Lwrite_one
    cmp rax, r12
    jne .Lio
    jmp .Lreturn

.Lmkdir:
    mov rsi, rdi
    mov edi, -100
.Lmkdirat:
    path_at edi, rsi
    lea rcx, [rip+.Lpath]
    xor edx, edx
    call CreateDirectoryW
    jmp .Lbool

# Return one complete dirent per invocation. Never expose a reparse point
# as an ordinary directory to the recursive remover.
.Lgetdents:
    fd edi
    cmp r12, 1024
    jb .Linvalid
    mov rcx, [rbx+8]
    cmp rcx, -1
    je .Lzero
    test rcx, rcx
    jnz .Lnext_find
    lea rdx, [rip+.Lwildcard]
    mov ecx, edi
    lea r8, [rip+.Lpath]
    call .Lpath_at
    test eax, eax
    jz .Linvalid
    lea rcx, [rip+.Lpath]
    lea rdx, [rip+.Linfo]
    call FindFirstFileW
    mov [rbx+8], rax
    cmp rax, -1
    jne .Ldirent
    call GetLastError
    cmp eax, 2
    je .Lzero
    jmp .Lio
.Lnext_find:
    lea rdx, [rip+.Linfo]
    call FindNextFileW
    test eax, eax
    jnz .Ldirent
    call GetLastError
    cmp eax, 18
    jne .Lio
    mov rcx, [rbx+8]
    call FindClose
    mov qword ptr [rbx+8], -1
    jmp .Lzero
.Ldirent:
    lea rcx, [rip+.Linfo+44]
    lea rdx, [rsi+19]
    lea r8d, [r12-19]
    call .Lutf8
    test eax, eax
    jz .Lio
    mov qword ptr [rsi], 1
    mov qword ptr [rsi+8], 0
    add eax, 26
    and eax, -8
    mov [rsi+16], ax
    mov dl, 8
    test dword ptr [rip+.Linfo], 16
    jz 1f
    mov dl, 4
1:  test dword ptr [rip+.Linfo], 0x400
    jz 2f
    mov dl, 10
2:  mov [rsi+18], dl
    jmp .Lreturn

.Lunlink:
    mov rsi, rdi
    mov edi, -100
    xor r12d, r12d
.Lunlinkat:
    path_at edi, rsi
    lea rcx, [rip+.Lpath]
    call GetFileAttributesW
    cmp eax, -1
    je .Lerror
    test eax, 16
    jz .Ldelete_file
    test eax, 0x400
    jnz .Ldelete_dir
    test r12d, 0x200
    jz .Ldenied
.Ldelete_dir:
    lea rcx, [rip+.Lpath]
    call RemoveDirectoryW
    jmp .Lbool
.Ldelete_file:
    test r12d, 0x200
    jnz .Lnotdir
    lea rcx, [rip+.Lpath]
    call DeleteFileW
    jmp .Lbool

.Lreplace_file:
    path_at edi, rsi
    path_at r12d, r13, .Lother
    lea rcx, [rip+.Lother]          # existing file
    lea rdx, [rip+.Lpath]           # flushed replacement
    xor r8d, r8d
    xor r9d, r9d
    mov qword ptr [rsp+32], 0
    mov qword ptr [rsp+40], 0
    call ReplaceFileW
    jmp .Lbool

.Lrenameat:
    xor r14d, r14d
.Lrenameat2:
    cmp r14d, 1
    ja .Linvalid
    path_at edi, rsi
    path_at r12d, r13, .Lother
    lea rcx, [rip+.Lpath]
    lea rdx, [rip+.Lother]
    mov r8d, r14d
    xor r8d, 1                      # RENAME_NOREPLACE vs MOVEFILE_REPLACE_EXISTING
    call MoveFileExW
    jmp .Lbool

.Llinkat:
    path_at edi, rsi
    path_at r12d, r13, .Lother
    lea rcx, [rip+.Lother]
    lea rdx, [rip+.Lpath]
    xor r8d, r8d
    call CreateHardLinkW
    jmp .Lbool

.Lsymlinkat:
    # Archive links must stay relative. Never reinterpret a Windows drive
    # or NT namespace as a relative Unix name during extraction.
    mov rax, rdi
1:  mov cl, [rax]
    cmp cl, ':'
    je .Linvalid
    cmp cl, 92
    je .Linvalid
    inc rax
    test cl, cl
    jnz 1b
    cmp byte ptr [rdi], '/'
    je .Linvalid
    path_at esi, r12, .Lother
    xor r14d, r14d
    jmp .Lmake_symlink
.Lsymlink:
    path_at -100, rsi, .Lother
    mov r14d, 1
.Lmake_symlink:
    path_at -100, rdi
    lea rcx, [rip+.Lother]
    lea rdx, [rip+.Lpath]
    lea r8d, [r14+2]
    call CreateSymbolicLinkW
    test al, al
    jnz .Lzero
    call GetLastError
    cmp eax, 87                     # Win7 does not recognize the extra flag
    je .Llegacy_symlink
    cmp eax, 1314
    je .Ldenied
    cmp eax, 183
    je .Lexists
    jmp .Lio
.Llegacy_symlink:
    lea rcx, [rip+.Lother]
    lea rdx, [rip+.Lpath]
    mov r8d, r14d
    call CreateSymbolicLinkW
    test al, al
    jz .Lerror
    jmp .Lzero

.Lreadlink:
    path_at -100, rdi
    lea rcx, [rip+.Lpath]
    call GetFileAttributesW
    cmp eax, -1
    je .Lerror
    test eax, 0x400
    jz .Linvalid
    lea rcx, [rip+.Lpath]
    xor edx, edx
    mov r8d, 7
    xor r9d, r9d
    mov dword ptr [rsp+32], 3
    mov dword ptr [rsp+40], 0x02000000
    mov qword ptr [rsp+48], 0
    call CreateFileW
    cmp rax, -1
    je .Lerror
    mov rdi, rax
    mov rcx, rax
    jmp .Lfinal
.Lfd_path:
    fd edi
    mov rcx, [rbx]
    xor edi, edi
.Lfinal:
    lea rdx, [rip+.Lpath]
    mov r8d, PATH_CHARS
    xor r9d, r9d
    call GetFinalPathNameByHandleW
    mov ebx, eax
    test rdi, rdi
    jz 1f
    mov rcx, rdi
    call CloseHandle
1:  test ebx, ebx
    jz .Lio
    cmp ebx, PATH_CHARS
    jae .Ltoolong
    lea rcx, [rip+.Lpath]
    cmp word ptr [rcx+10], ':'
    jne .Linvalid
    add rcx, 8
    mov rdx, rsi
    mov r8d, r12d
    call .Lutf8
    test eax, eax
    jz .Ltoolong
    mov rax, rsi
    call .Lslash
    sub rax, rsi
    jmp .Lreturn
