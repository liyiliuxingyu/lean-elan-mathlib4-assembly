# SPDX-License-Identifier: Apache-2.0
# Portable test host for four externally linked entries. The implementation
# below covers the selected constant ASCII path, not arbitrary Lean I/O.
# Commands 1-3 call an unreachable entry only with the local test sink
# linked in place of Lean's panic handler. The sink never returns.
.intel_syntax noprefix
.section .bss
.balign 16
metadata: .skip 256
wide:     .skip 16
count:    .long 0
.section .data
result:   .ascii "0\n"
.ifdef WIN64
.balign 8
address: .quad result
.endif

.text
.ifdef WIN64
.globl win_start
win_start:
    sub rsp, 72
    call GetCommandLineW
    mov rcx, rax
    lea rdx, [rip+count]
    call CommandLineToArgvW
    test rax, rax
    jz .Lusage
    xor r12d, r12d
    cmp dword ptr [rip+count], 1
    je 1f
    cmp dword ptr [rip+count], 2
    jne .Lusage
    mov rdx, [rax+8]
    cmp word ptr [rdx], 0
    je .Lusage
    mov r12d, [rdx]                   # one UTF-16 unit and terminating NUL
    sub r12d, 48
1:  mov rcx, rax
    call LocalFree
.else
.globl _start
_start:
    xor r12d, r12d
    cmp qword ptr [rsp], 1
    je .Ldispatch
    cmp qword ptr [rsp], 2
    jne .Lusage
    mov rdx, [rsp+16]
    cmp byte ptr [rdx], 0
    je .Lusage
    movzx r12d, word ptr [rdx]
    sub r12d, 48
.endif
.Ldispatch:
    test r12d, r12d
    jz .Lroot
    cmp r12d, 3
    ja .Lusage
.ifdef WIN64
    xor ecx, ecx
    xor edx, edx
.else
    xor edi, edi
    xor esi, esi
.endif
    cmp r12d, 1
    je 1f
    cmp r12d, 2
    je 2f
    call lp_batteries_Fin_decodeEmpty___redArg
    jmp .Lbad
1:  call lp_mathlib_CategoryTheory_functorOfIsEmpty___at___00CategoryTheory_equivalenceOfIsEmpty___at___00CategoryTheory_emptyEquivalence_spec__0_spec__0___redArg___lam__0
    jmp .Lbad
2:  call lp_mathlib_instSemigroupPEmpty___lam__0
    jmp .Lbad

.Lroot:
    call lp_mathlib_Cache_IO_isMathlibRoot
    cmp al, 1
    ja .Lbad
    add [rip+result], al
.ifdef WIN64
    mov ecx, -11
    call GetStdHandle
    mov rcx, rax
    mov rdx, [rip+address]
    mov r8d, 2
    lea r9, [rip+count]
    mov qword ptr [rsp+32], 0
    call WriteFile
    test eax, eax
    jz .Lbad
    cmp dword ptr [rip+count], 2
    jne .Lbad
.else
1:  mov eax, 1
    mov edi, 1
    lea rsi, [rip+result]
    mov edx, 2
    syscall
    cmp rax, -4
    je 1b
    cmp rax, 2
    jne .Lbad
.endif
    xor ecx, ecx
    jmp .Lexit

# Permanent seven-byte path in a Lean string object. This hook reads
# the actual payload, so editing the path slot changes the tested file.
.globl l_System_FilePath_pathExists
l_System_FilePath_pathExists:
.ifdef WIN64
    mov rdx, rcx
.else
    mov rdx, rdi
.endif
    mov rax, 0xf900000000000000
    cmp [rdx], rax
    jne .Lbad
    cmp qword ptr [rdx+8], 8
    jne .Lbad
    cmp qword ptr [rdx+16], 8
    jne .Lbad
    cmp qword ptr [rdx+24], 7
    jne .Lbad
    cmp byte ptr [rdx+39], 0
    jne .Lbad
.ifdef WIN64
    xor r8d, r8d
    lea rcx, [rip+wide]
1:  movzx eax, byte ptr [rdx+r8+32]
    mov [rcx+r8*2], ax
    inc r8d
    cmp r8d, 8
    jb 1b
    sub rsp, 72
    xor edx, edx                       # query metadata, no read/write access
    mov r8d, 7
    xor r9d, r9d
    mov qword ptr [rsp+32], 3          # OPEN_EXISTING
    mov qword ptr [rsp+40], 0x02000000 # FILE_FLAG_BACKUP_SEMANTICS for directories
    mov qword ptr [rsp+48], 0
    call CreateFileW
    cmp rax, -1
    je 2f
    mov rcx, rax
    call CloseHandle
    test eax, eax
    jz .Lbad
    mov eax, 1
    add rsp, 72
    ret
2:  xor eax, eax
    add rsp, 72
.else
    lea rsi, [rdx+32]
    mov edi, -100
    lea rdx, [rip+metadata]
    xor r10d, r10d
1:  mov eax, 262                       # newfstatat with symlink traversal
    syscall
    cmp rax, -4
    je 1b
    test rax, rax
    sete al
    movzx eax, al
.endif
    ret

.globl lean_internal_panic_unreachable
lean_internal_panic_unreachable:
    lea ecx, [r12+90]
    jmp .Lexit
.Lbad:
    mov ecx, 99
    jmp .Lexit
.Lusage:
    mov ecx, 2
.Lexit:
.ifdef WIN64
    and rsp, -16
    sub rsp, 32
    call ExitProcess
.else
    mov edi, ecx
    mov eax, 60
    syscall
.section .note.GNU-stack,"",@progbits
.endif
