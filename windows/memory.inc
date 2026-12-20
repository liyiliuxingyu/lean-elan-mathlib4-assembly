# SPDX-License-Identifier: Apache-2.0
# Supported mappings are private and start at offset zero. In particular,
# no permission or copy-on-write changes are applied to the input file.
.Lmap:
    test rdi, rdi
    jnz .Linvalid
    test rsi, rsi
    jz .Linvalid
    test r15, r15
    jnz .Linvalid
    test r13d, 0x20
    jnz .Lanonymous
    cmp r14d, MAX_FD
    jae .Lbadfd
    mov eax, r14d
    shl eax, 5
    lea rcx, [rip+.Lhandles]
    mov rcx, [rcx+rax]
    test rcx, rcx
    jz .Lbadfd
    xor edx, edx
    mov r8d, 2                      # PAGE_READONLY
    test r12d, 2
    jz 1f
    mov r8d, 8                      # PAGE_WRITECOPY
1:  xor r9d, r9d
    mov qword ptr [rsp+32], 0
    mov qword ptr [rsp+40], 0
    call CreateFileMappingW
    test rax, rax
    jz .Lerror
    mov rbx, rax
    mov rcx, rax
    mov edx, 4                      # FILE_MAP_READ
    test r12d, 2
    jz 1f
    mov edx, 1                      # FILE_MAP_COPY
1:  xor r8d, r8d
    xor r9d, r9d
    mov [rsp+32], rsi
    call MapViewOfFile
    mov rdi, rax
    mov rcx, rbx
    call CloseHandle
    mov rax, rdi
    test rax, rax
    jz .Lnomem
    jmp .Lreturn

.Lanonymous:
    mov rdx, rsi
    xor ecx, ecx
    mov r8d, 0x3000                 # MEM_COMMIT | MEM_RESERVE
    mov r9d, 4                      # PAGE_READWRITE
    call VirtualAlloc
    test rax, rax
    jz .Lnomem
    jmp .Lreturn

.Lunmap:
    mov rcx, rdi
    xor edx, edx
    mov r8d, 0x8000                 # MEM_RELEASE, whole allocations only
    call VirtualFree
    test eax, eax
    jnz .Lzero
    mov rcx, rdi
    call UnmapViewOfFile
    jmp .Lbool

# All current mremap callers operate on private anonymous allocations.
# Leave the old mapping intact when allocating the replacement fails.
.Lremap:
    test rdi, rdi
    jz .Linvalid
    cmp r13d, 1
    jne .Linvalid
    xor ecx, ecx
    mov rdx, r12
    mov r8d, 0x3000
    mov r9d, 4
    call VirtualAlloc
    test rax, rax
    jz .Lnomem
    mov rbx, rax
    mov r13, rdi
    mov rcx, rsi
    cmp rcx, r12
    cmova rcx, r12
    mov rsi, rdi
    mov rdi, rax
    rep movsb
    mov rcx, r13
    xor edx, edx
    mov r8d, 0x8000
    call VirtualFree
    test eax, eax
    jz .Lio
    mov rax, rbx
    jmp .Lreturn
