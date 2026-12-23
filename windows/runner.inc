# SPDX-License-Identifier: Apache-2.0
# Win64 helpers for the desktop front end and the standalone test program.
# One request at a time. Only launch commands named by the program itself.
.intel_syntax noprefix
.equ WA_CAP, 4194304
.ifndef WA_TIMEOUT_MS
.equ WA_TIMEOUT_MS, 30000
.endif
.bss
.balign 16
wa_buffer: .skip WA_CAP+8
wa_length: .skip 4
wa_error: .skip 4
wa_code: .skip 4
wa_app: .skip 520
wa_path: .skip 520
wa_cmd: .skip 2048
wa_stdin: .skip 8
wa_reader: .skip 8
wa_writer: .skip 8
wa_info: .skip 104
wa_process: .skip 24
wa_count: .skip 4
wa_start: .skip 4
.section .rdata,"dr"
.balign 8
wa_inherit: .long 24, 0
    .quad 0
    .long 1, 0
wa_nul: .short 78,85,76,0
wa_elan: .short 69,76,65,78,95,72,79,77,69,0
wa_lean_path: .short 76,69,65,78,95,80,65,84,72,0
wa_examples: .short 101,120,97,109,112,108,101,115,0
wa_tool: .short 69,76,65,78,95,84,79,79,76,67,72,65,73,78,0
wa_dist: .short 69,76,65,78,95,68,73,83,84,95,65,82,67,72,73,86,69,95,68,73,82,0
.text

# Convert NUL-terminated UTF-8 RCX -> UTF-16 RDX, capacity R8D (incl. NUL).
wa_wide:
    sub rsp, 56
    mov [rsp+32], rdx
    mov [rsp+40], r8d
    mov r8, rcx
    mov r9d, -1
    mov ecx, 65001
    mov edx, 8
    call MultiByteToWideChar
    add rsp, 56
    ret

# Work relative to the executable even if launched from a shortcut, an IDE
# or a different drive. Keep all environment changes in our own process.
wa_setup:
    sub rsp, 40
    mov ecx, 0x8003
    call SetErrorMode
    xor ecx, ecx
    lea rdx, [rip+wa_app]
    mov r8d, 260
    call GetModuleFileNameW
    cmp eax, 260
    jae .Lwa_setup_fail
    lea rdx, [rip+wa_app]
.Lwa_sep:
    test eax, eax
    jz .Lwa_setup_fail
    dec eax
    cmp word ptr [rdx+rax*2], 92
    jne .Lwa_sep
    mov word ptr [rdx+rax*2+2], 0
    mov rcx, rdx
    call SetCurrentDirectoryW
    test eax, eax
    jz .Lwa_setup_fail
    lea rcx, [rip+wa_elan]
    xor edx, edx
    call SetEnvironmentVariableW
    lea rcx, [rip+wa_tool]
    xor edx, edx
    call SetEnvironmentVariableW
    lea rcx, [rip+wa_dist]
    xor edx, edx
    call SetEnvironmentVariableW
    # Keep opt-in import resolution inside the portable examples.
    lea rcx, [rip+wa_lean_path]
    lea rdx, [rip+wa_examples]
    call SetEnvironmentVariableW
    test eax, eax
    jz .Lwa_setup_fail
    mov eax, 1
    jmp .Lwa_setup_end
.Lwa_setup_fail:
    mov word ptr [rip+wa_app], 0
    xor eax, eax
.Lwa_setup_end:
    add rsp, 40
    ret

# RCX: fixed UTF-8 command (no spaces in relative executable name).
# RDX: borrowed inheritable input file, or zero for NUL.
# Result: process exit status, 0xffffffff for a host or transport failure.
# A pipe is drained while the process is alive, then until no bytes remain.
wa_run:
    push rbx
    push rsi
    push rdi
    sub rsp, 80
    mov rbx, rdx
    mov dword ptr [rip+wa_length], 0
    mov dword ptr [rip+wa_error], 0
    mov dword ptr [rip+wa_code], -1
    mov byte ptr [rip+wa_buffer], 0
    lea rdx, [rip+wa_cmd]
    mov r8d, 1024
    call wa_wide
    test eax, eax
    jz .Lwa_error
    lea rsi, [rip+wa_cmd]
    mov rdi, rsi
.Lwa_first:
    movzx eax, word ptr [rdi]
    test eax, eax
    jz .Lwa_split
    cmp eax, 32
    je .Lwa_split
    add rdi, 2
    jmp .Lwa_first
.Lwa_split:
    mov [rsp+64], ax
    mov word ptr [rdi], 0
    mov rcx, rsi
    mov edx, 260
    lea r8, [rip+wa_path]
    xor r9d, r9d
    call GetFullPathNameW
    mov dx, [rsp+64]
    mov [rdi], dx
    test eax, eax
    jz .Lwa_error
    cmp eax, 260
    jae .Lwa_too_long

    lea rcx, [rip+wa_reader]
    lea rdx, [rip+wa_writer]
    lea r8, [rip+wa_inherit]
    xor r9d, r9d
    call CreatePipe
    test eax, eax
    jz .Lwa_error
    mov rcx, [rip+wa_reader]
    mov edx, 1
    xor r8d, r8d
    call SetHandleInformation
    test eax, eax
    jz .Lwa_pipe_error
    mov rax, rbx
    test rax, rax
    jnz .Lwa_have_input
    lea rcx, [rip+wa_nul]
    mov edx, 0x80000000
    mov r8d, 3
    lea r9, [rip+wa_inherit]
    mov qword ptr [rsp+32], 3
    mov qword ptr [rsp+40], 0x80
    mov qword ptr [rsp+48], 0
    call CreateFileW
    cmp rax, -1
    je .Lwa_pipe_error
.Lwa_have_input:
    mov [rip+wa_stdin], rax
    mov dword ptr [rip+wa_info], 104
    mov dword ptr [rip+wa_info+60], 0x100
    mov [rip+wa_info+80], rax
    mov rax, [rip+wa_writer]
    mov [rip+wa_info+88], rax
    mov [rip+wa_info+96], rax
    lea rcx, [rip+wa_path]
    lea rdx, [rip+wa_cmd]
    xor r8d, r8d
    xor r9d, r9d
    mov qword ptr [rsp+32], 1
    mov qword ptr [rsp+40], 0x08000000        # CREATE_NO_WINDOW
    mov qword ptr [rsp+48], 0
    mov qword ptr [rsp+56], 0
    lea rax, [rip+wa_info]
    mov [rsp+64], rax
    lea rax, [rip+wa_process]
    mov [rsp+72], rax
    call CreateProcessW
    mov esi, eax
    test eax, eax
    jnz .Lwa_started
    call GetLastError
    mov [rip+wa_error], eax
.Lwa_started:
    test rbx, rbx
    jnz .Lwa_keep
    mov rcx, [rip+wa_stdin]
    call CloseHandle
.Lwa_keep:
    mov rcx, [rip+wa_writer]
    call CloseHandle
    test esi, esi
    jz .Lwa_close_reader
    mov rcx, [rip+wa_process+8]
    call CloseHandle
    call GetTickCount
    mov [rip+wa_start], eax
    xor ebx, ebx
.Lwa_peek:
    test ebx, ebx
    jnz .Lwa_drain
    call GetTickCount
    sub eax, [rip+wa_start]
    cmp eax, WA_TIMEOUT_MS
    jb .Lwa_drain
    # The parent may have been descheduled while a child already exited.
    # Give a completed process the same final drain as the ordinary wait.
    mov rcx, [rip+wa_process]
    xor edx, edx
    call WaitForSingleObject
    cmp eax, 258
    je .Lwa_timeout
    test eax, eax
    jnz .Lwa_fail_io
    inc ebx
.Lwa_drain:
    mov rcx, [rip+wa_reader]
    xor edx, edx
    xor r8d, r8d
    xor r9d, r9d
    lea rax, [rip+wa_count]
    mov [rsp+32], rax
    mov qword ptr [rsp+40], 0
    call PeekNamedPipe
    test eax, eax
    jz .Lwa_pipe_end
    mov r8d, [rip+wa_count]
    test r8d, r8d
    jz .Lwa_idle
    mov eax, [rip+wa_length]
    mov edx, WA_CAP
    sub edx, eax
    cmp r8d, edx
    ja .Lwa_excess
    lea rdx, [rip+wa_buffer]
    add rdx, rax
    mov rcx, [rip+wa_reader]
    lea r9, [rip+wa_count]
    mov qword ptr [rsp+32], 0
    call ReadFile
    test eax, eax
    jz .Lwa_fail_io
    mov eax, [rip+wa_count]
    add [rip+wa_length], eax
    jmp .Lwa_peek
.Lwa_pipe_end:
    call GetLastError
    cmp eax, 109                             # ERROR_BROKEN_PIPE
    jne .Lwa_fail_code
.Lwa_idle:
    test ebx, ebx
    jnz .Lwa_complete
    mov rcx, [rip+wa_process]
    mov edx, 5
    call WaitForSingleObject
    cmp eax, 258
    je .Lwa_peek
    test eax, eax
    jnz .Lwa_fail_io
    inc ebx
    jmp .Lwa_peek
.Lwa_complete:
    mov rcx, [rip+wa_process]
    lea rdx, [rip+wa_code]
    call GetExitCodeProcess
    test eax, eax
    jnz .Lwa_close_process
.Lwa_fail_io:
    call GetLastError
    jmp .Lwa_fail_code
.Lwa_timeout:
    mov eax, 1460
    jmp .Lwa_fail_code
.Lwa_excess:
    mov eax, 122
.Lwa_fail_code:
    mov [rip+wa_error], eax
    mov rcx, [rip+wa_process]
    mov edx, 2
    call TerminateProcess
    mov rcx, [rip+wa_process]
    mov edx, 1000
    call WaitForSingleObject
.Lwa_close_process:
    mov rcx, [rip+wa_process]
    call CloseHandle
    jmp .Lwa_close_reader
.Lwa_pipe_error:
    call GetLastError
    mov [rip+wa_error], eax
    mov rcx, [rip+wa_writer]
    call CloseHandle
.Lwa_close_reader:
    mov rcx, [rip+wa_reader]
    call CloseHandle
    mov eax, [rip+wa_length]
    lea rdx, [rip+wa_buffer]
    mov byte ptr [rdx+rax], 0
    jmp .Lwa_return
.Lwa_too_long:
    mov eax, 206
    jmp .Lwa_store
.Lwa_error:
    call GetLastError
.Lwa_store:
    mov [rip+wa_error], eax
.Lwa_return:
    mov eax, [rip+wa_code]
    add rsp, 80
    pop rdi
    pop rsi
    pop rbx
    ret
