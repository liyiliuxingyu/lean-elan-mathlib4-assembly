# SPDX-License-Identifier: Apache-2.0
# Materialize the 32 Link/ entries directly into the first 32 slots in
# lk_file. Source files are opened without write sharing and mapped once.
# All calls are Win64 except the two internal SysV assembly entry points.
.equ DEP_COUNT,32
.bss
.balign 8
dep_old_page:  .skip 4
.section .rdata,"dr"
dep_err:       .asciz "Cannot assemble and validate all 32 dependencies.\r\n"
dep_msg:       .asciz "Assembling 32 startup and library inputs from text...\r\n"
dep_match:     .asciz "32 inputs / 66,062,337 bytes / SHA-256 MATCH\r\n"
dep_outputs:   .asciz "Writing 29 libraries and 3 startup objects...\r\n"
dep_done:      .asciz "All 32 dependencies match. See MATCH.txt in "
.text
.Ldep_build:
    sub rsp,72
    say dep_msg
    mov byte ptr [rip+link_keep],1
    lea r12,[rip+dep_sources]
    lea rbp,[rip+lk_file]
.Ldep_item:
    call .Lverify_file
    test r15,r15
    jz .Ldep_error
    xor ecx,ecx
    mov rdx,[r12+40]
    mov [rbp+8],rdx
    mov r8d,0x3000                    # MEM_COMMIT | MEM_RESERVE
    mov r9d,4                         # PAGE_READWRITE
    call VirtualAlloc
    test rax,rax
    jz .Ldep_error
    mov [rbp],rax
    mov rdi,r15
    mov rsi,[rip+size]
    mov rdx,rax
    mov rcx,[rbp+8]
    call lean_build_dependency
    cmp rax,[rbp+8]
    jne .Ldep_error
    mov rcx,r15
    call UnmapViewOfFile
    test eax,eax
    jz .Ldep_error
    mov rcx,r14
    call CloseHandle
    mov rcx,r13
    call CloseHandle
    mov rcx,[rbp]
    mov rdx,[rbp+8]
    mov r8d,2                         # PAGE_READONLY, never executable
    lea r9,[rip+dep_old_page]
    call VirtualProtect
    test eax,eax
    jz .Ldep_error
    mov rdi,[rbp]
    mov rsi,[rbp+8]
    lea rdx,[rip+hash]
    call mathlib_sha256
    lea rax,[rip+lk_file]
    mov rcx,rbp
    sub rcx,rax
    shr ecx,4
    imul ecx,ecx,40
    lea rdi,[rip+link_inputs+8]
    add rdi,rcx
    lea rsi,[rip+hash]
    mov ecx,4
    repe cmpsq
    jne .Ldep_error
    add r12,48
    add rbp,16
    lea rax,[rip+lk_file+16*DEP_COUNT]
    cmp rbp,rax
    jb .Ldep_item
    cmp qword ptr [r12],0
    jne .Ldep_error
    mov byte ptr [rip+link_keep],0
    say dep_match
    add rsp,72
    ret
.Ldep_error:
    lea rsi,[rip+dep_err]
    jmp .Lerror

# --inputs is a separate inspection mode. No files are published unless
# every in-memory result matched. Each output is re-opened and checked.
.Ldep_save:
    say dep_outputs
    lea r12,[rip+dep_results]
    lea rbp,[rip+lk_file]
1:  mov rsi,[r12]
    lea rdi,[rip+path]
    call .Lwide
    lea rcx,[rip+path]
    mov edx,0x40000000
    xor r8d,r8d
    xor r9d,r9d
    mov qword ptr [rsp+32],1             # CREATE_NEW
    mov qword ptr [rsp+40],128
    mov qword ptr [rsp+48],0
    call CreateFileW
    cmp rax,-1
    je .Lrun_error
    mov r13,rax
    mov rcx,rax
    mov rdx,[rbp]
    mov r8d,[rbp+8]
    lea r9,[rip+written]
    mov qword ptr [rsp+32],0
    call WriteFile
    test eax,eax
    jz .Lrun_error
    mov eax,[rip+written]
    cmp eax,[rbp+8]
    jne .Lrun_error
    mov rcx,r13
    call CloseHandle
    test eax,eax
    jz .Lrun_error
    call .Lverify_file
    add r12,40
    add rbp,16
    lea rax,[rip+lk_file+16*DEP_COUNT]
    cmp rbp,rax
    jb 1b
    cmp qword ptr [r12],0
    jne .Lrun_error
    jmp .Lreport
