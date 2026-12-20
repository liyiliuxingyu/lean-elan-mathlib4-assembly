# SPDX-License-Identifier: Apache-2.0
# A launcher waits for its selected binary and propagates its exit code.
# No command interpreter is involved. CreateProcessW takes a single command
# line, so quote each argument with the Windows C runtime backslash rules.
.bss
.balign 16
.Lcommand_raw: .skip 131072
.Lcommand_wide: .skip 65536
.Lenv_wide: .skip 65536
.Lstartup: .skip 104
.Lprocess: .skip 24
.Lpipe_read: .skip 8
.Lpipe_write: .skip 8
.Lnull_handle: .skip 8
.data
.balign 8
.Linherit: .quad 24, 0, 1
.section .rdata,"dr"
.Lnul_name: .short 'N','U','L',0
.text

.Lversion:
    mov r15d, 1
    jmp .Llaunch
.Lexecve:
    xor r15d, r15d
.Llaunch:
    path_at -100, rdi
    # Require the exact file specified by the selector. Avoid a second
    # implicit search by CreateProcess if the selected path is missing.
    lea rcx, [rip+.Lpath]
    call GetFileAttributesW
    cmp eax, -1
    je .Lerror
    test eax, 16
    jnz .Lmissing
    mov rbx, rsi
    lea rdi, [rip+.Lcommand_raw]
    lea r14, [rdi+131070]
    jmp .Largument
.Lnext_arg:
    cmp qword ptr [rbx], 0
    je .Lquote_end
    cmp rdi, r14
    jae .Ltoolong
    mov al, ' '
    stosb
.Largument:
    mov rsi, [rbx]
    test rsi, rsi
    jz .Linvalid
    add rbx, 8
    cmp rdi, r14
    jae .Ltoolong
    mov al, '"'
    stosb
.Lbyte:
    xor ecx, ecx
.Lbackslash:
    lodsb
    cmp al, 92
    jne .Lescaped
    inc ecx
    jmp .Lbackslash
.Lescaped:
    mov dl, al
    test dl, dl
    jz .Ltrailing
    cmp dl, '"'
    jne .Lcopy_run
    lea ecx, [rcx*2+1]
    jmp .Lcopy_run
.Ltrailing:
    add ecx, ecx
.Lcopy_run:
    lea rax, [rdi+rcx]
    cmp rax, r14
    jae .Ltoolong
    mov al, 92
    rep stosb
    mov al, dl
    test al, al
    jz .Lclose_arg
    stosb
    jmp .Lbyte
.Lclose_arg:
    mov al, '"'
    stosb
    jmp .Lnext_arg
.Lquote_end:
    mov byte ptr [rdi], 0
    lea rcx, [rip+.Lcommand_raw]
    lea rdx, [rip+.Lcommand_wide]
    mov r8d, 32767
    call .Lwide
    test eax, eax
    jz .Ltoolong

    # Only override the four keys set by run_proxy.s. The OS supplies
    # the sorted Unicode environment, preserving every other entry.
    test r15d, r15d
    jnz .Lcapture
.Lchild_env:
    mov rcx, [r12]
    test rcx, rcx
    jz .Lspawn
    add r12, 8
    cmp dword ptr [rcx], 0x48544150    # PATH
    jne 1f
    cmp byte ptr [rcx+4], '='
    je .Lset_key
    jmp .Lchild_env
1:  cmp dword ptr [rcx], 0x4e414c45    # ELAN
    jne 2f
    cmp dword ptr [rcx+4], 0x4d4f485f  # _HOM
    je .Lhome_key
    cmp dword ptr [rcx+4], 0x4f4f545f  # _TOO
    jne .Lchild_env
    cmp dword ptr [rcx+8], 0x4148434c  # LCHA
    jne .Lchild_env
    cmp word ptr [rcx+12], 0x4e49
    jne .Lchild_env
    cmp byte ptr [rcx+14], '='
    jne .Lchild_env
    jmp .Lset_key
.Lhome_key:
    cmp word ptr [rcx+8], 0x3d45
    jne .Lchild_env
    jmp .Lset_key
2:  cmp dword ptr [rcx], 0x4e41454c    # LEAN
    jne .Lchild_env
    cmp dword ptr [rcx+4], 0x4345525f  # _REC
    jne .Lchild_env
    mov rax, 0x435f4e4f49535255       # URSION_C
    cmp [rcx+8], rax
    jne .Lchild_env
    cmp dword ptr [rcx+16], 0x544e554f
    jne .Lchild_env
    cmp byte ptr [rcx+20], '='
    jne .Lchild_env
.Lset_key:
    lea rdx, [rip+.Lenv_wide]
    mov r8d, 32767
    call .Lwide
    test eax, eax
    jz .Ltoolong
    lea rcx, [rip+.Lenv_wide]
    mov rdx, rcx
1:  add rdx, 2
    cmp word ptr [rdx], '='
    jne 1b
    mov word ptr [rdx], 0
    add rdx, 2
    call SetEnvironmentVariableW
    test eax, eax
    jz .Lerror
    jmp .Lchild_env

.Lcapture:
    lea rcx, [rip+.Lpipe_read]
    lea rdx, [rip+.Lpipe_write]
    lea r8, [rip+.Linherit]
    mov r9d, 65536
    call CreatePipe
    test eax, eax
    jz .Lerror
    mov rcx, [rip+.Lpipe_read]
    mov edx, 1
    xor r8d, r8d
    call SetHandleInformation
    test eax, eax
    jz .Lpipe_error
    lea rcx, [rip+.Lnul_name]
    mov edx, 0xc0000000
    mov r8d, 3
    lea r9, [rip+.Linherit]
    mov dword ptr [rsp+32], 3
    mov dword ptr [rsp+40], 0
    mov qword ptr [rsp+48], 0
    call CreateFileW
    cmp rax, -1
    je .Lpipe_error
    mov [rip+.Lnull_handle], rax
    mov dword ptr [rip+.Lstartup+60], 0x100
    mov [rip+.Lstartup+80], rax
    mov [rip+.Lstartup+96], rax
    mov rax, [rip+.Lpipe_write]
    mov [rip+.Lstartup+88], rax
.Lspawn:
    mov dword ptr [rip+.Lstartup], 104
    lea rcx, [rip+.Lpath]
    lea rdx, [rip+.Lcommand_wide]
    xor r8d, r8d
    xor r9d, r9d
    mov qword ptr [rsp+32], 1
    mov qword ptr [rsp+40], 0
    mov qword ptr [rsp+48], 0
    mov qword ptr [rsp+56], 0
    lea rax, [rip+.Lstartup]
    mov [rsp+64], rax
    lea rax, [rip+.Lprocess]
    mov [rsp+72], rax
    call CreateProcessW
    test eax, eax
    jz .Lspawn_error
    mov rcx, [rip+.Lprocess+8]
    call CloseHandle
    mov edx, -1
    test r15d, r15d
    jz .Lwait
    mov rcx, [rip+.Lpipe_write]
    call CloseHandle
    mov rcx, [rip+.Lnull_handle]
    call CloseHandle
    mov edx, 10000
.Lwait:
    mov rcx, [rip+.Lprocess]
    call WaitForSingleObject
    test eax, eax
    jnz .Lwait_failed
    mov rcx, [rip+.Lprocess]
    lea rdx, [rsp+96]
    call GetExitCodeProcess
    test eax, eax
    jz .Lcleanup_process
    mov rcx, [rip+.Lprocess]
    call CloseHandle
    mov edi, [rsp+96]
    test r15d, r15d
    jz .Lexit
    test edi, edi
    jnz .Lread_failed
    mov rdi, [rip+.Lpipe_read]
    xor r12d, r12d
    jmp .Lslot
.Lwait_failed:
    test r15d, r15d
    jz .Lcleanup_process
    mov rcx, [rip+.Lprocess]
    mov edx, 1
    call TerminateProcess
.Lcleanup_process:
    mov rcx, [rip+.Lprocess]
    call CloseHandle
    test r15d, r15d
    jz .Lio
    jmp .Lread_failed
.Lspawn_error:
    test r15d, r15d
    jz .Lerror
    mov rcx, [rip+.Lnull_handle]
    call CloseHandle
.Lpipe_error:
    mov rcx, [rip+.Lpipe_write]
    call CloseHandle
.Lread_failed:
    mov rcx, [rip+.Lpipe_read]
    call CloseHandle
    jmp .Lio
