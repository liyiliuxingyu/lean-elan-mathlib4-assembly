# SPDX-License-Identifier: Apache-2.0
# Win64 command for retrieving approved .s, .o and .txt files directly from ZIP.
# Native x64, UTF-16 paths. The shared parser uses a private SysV calling convention.
.intel_syntax noprefix
.include "lean4/module-index.inc"
.section .rodata
mw_help: .short 45,45,104,101,108,112,0
mw_find: .short 45,45,102,105,110,100,0
mw_all: .short 45,45,118,101,114,105,102,121,45,97,108,108,0
mw_verify: .short 45,45,118,101,114,105,102,121,0
mw_extract: .short 45,45,101,120,116,114,97,99,116,0
mw_theorem: .short 45,45,116,104,101,111,114,101,109,0
mw_proofs: .short 45,45,112,114,111,111,102,115,0
mw_prefix: .short 45,45,112,114,101,102,105,120,0
mw_src: .short 67,111,100,101,46,115,0
mw_obj: .short 77,111,100,117,108,101,46,111,0
mw_list: .short 76,105,115,116,105,110,103,46,116,120,116,0

.bss
.balign 8
mw_handle: .skip 8
mw_folder: .skip 8
mw_count:  .skip 4
mw_actual: .skip 4

.text
.globl win_start
win_start:
    cld
    and rsp,-16
    sub rsp,64
    call GetCommandLineW
    mov rcx,rax
    lea rdx,[rip+mw_count]
    call CommandLineToArgvW
    test rax,rax
    jz ma_fail
    mov r12,rax
    mov ecx,[rip+mw_count]
    cmp ecx,2
    jne .Lmw_options
    mov rsi,[r12+8]
    lea rdi,[rip+mw_help]
    mov ecx,7
    repe cmpsw
    jne ma_fail
    lea rdi,[rip+ma_intro]
    mov esi,OFFSET MA_INTRO_N
    call ma_print
    jmp ma_ok
.Lmw_options:
    cmp ecx,3
    jne 1f
    mov rsi,[r12+8]
    lea rdi,[rip+mw_all]
    mov ecx,13
    repe cmpsw
    jne ma_fail
    mov dword ptr [rip+ma_mode],4
    jmp .Lmw_open
1:  cmp ecx,5
    je .Lmw_extract
    cmp ecx,4
    jne ma_fail
    mov eax,1
    mov rsi,[r12+8]
    lea rdi,[rip+mw_find]
    mov ecx,7
    repe cmpsw
    je .Lmw_input
    mov eax,5
    mov rsi,[r12+8]
    lea rdi,[rip+mw_theorem]
    mov ecx,10
    repe cmpsw
    je .Lmw_input
    mov eax,6
    mov rsi,[r12+8]
    lea rdi,[rip+mw_proofs]
    mov ecx,9
    repe cmpsw
    je .Lmw_input
    mov eax,7
    mov rsi,[r12+8]
    lea rdi,[rip+mw_prefix]
    mov ecx,9
    repe cmpsw
    je .Lmw_input
    mov eax,2
    mov rsi,[r12+8]
    lea rdi,[rip+mw_verify]
    mov ecx,9
    repe cmpsw
    jne ma_fail
    jmp .Lmw_input
.Lmw_extract:
    mov rsi,[r12+8]
    lea rdi,[rip+mw_extract]
    mov ecx,10
    repe cmpsw
    jne ma_fail
    mov rax,[r12+32]
    mov [rip+mw_folder],rax
    mov eax,3
.Lmw_input:
    mov [rip+ma_mode],eax
    mov ecx,65001
    mov edx,128
    mov r8,[r12+24]
    mov r9d,-1
    lea rax,[rip+ma_query]
    mov [rsp+32],rax
    mov qword ptr [rsp+40],1024
    mov qword ptr [rsp+48],0
    mov qword ptr [rsp+56],0
    call WideCharToMultiByte
    test eax,eax
    jz ma_fail
.Lmw_open:
    mov rcx,[r12+16]
    mov edx,0x80000000
    mov r8d,1
    xor r9d,r9d
    mov qword ptr [rsp+32],3
    mov qword ptr [rsp+40],0x10000080
    mov qword ptr [rsp+48],0
    call CreateFileW
    cmp rax,-1
    je ma_fail
    mov [rip+mw_handle],rax
    mov rcx,rax
    call GetFileType
    cmp eax,1
    jne ma_fail
    mov rcx,[rip+mw_handle]
    lea rdx,[rip+ma_size]
    call GetFileSizeEx
    test eax,eax
    jz ma_fail
    jmp ma_process

ma_read_at:
    push r12
    sub rsp,48
    mov r12,rdx
    mov rcx,[rip+mw_handle]
    mov rdx,rdi
    xor r8d,r8d
    xor r9d,r9d
    call SetFilePointerEx
    test eax,eax
    jz ma_fail
    mov rcx,[rip+mw_handle]
    mov rdx,r12
    mov r8d,esi
    lea r9,[rip+mw_actual]
    mov qword ptr [rsp+32],0
    call ReadFile
    test eax,eax
    jz ma_fail
    cmp [rip+mw_actual],esi
    jne ma_fail
    add rsp,48
    pop r12
    ret

ma_alloc:
    sub rsp,40
    xor ecx,ecx
    mov edx,edi
    mov r8d,0x3000
    mov r9d,4
    call VirtualAlloc
    test rax,rax
    jz ma_fail
    add rsp,40
    ret

ma_print:
    sub rsp,56
    mov ecx,-11
    call GetStdHandle
    mov rcx,rax
    mov rdx,rdi
    mov r8d,esi
    lea r9,[rip+mw_actual]
    mov qword ptr [rsp+32],0
    call WriteFile
    test eax,eax
    jz ma_fail
    cmp [rip+mw_actual],esi
    jne ma_fail
    add rsp,56
    ret

.macro mw_save name,n
    lea rcx,[rip+\name]
    mov edx,0x40000000
    xor r8d,r8d
    xor r9d,r9d
    mov qword ptr [rsp+32],1          # CREATE_NEW
    mov qword ptr [rsp+40],128
    mov qword ptr [rsp+48],0
    call CreateFileW
    cmp rax,-1
    je ma_fail
    mov r12,rax
    mov rcx,rax
    mov rdx,[rip+ma_data+8*\n]
    mov r8d,[rip+ma_bytes+4*\n]
    lea r9,[rip+mw_actual]
    mov qword ptr [rsp+32],0
    call WriteFile
    test eax,eax
    jz ma_fail
    mov eax,[rip+mw_actual]
    cmp eax,[rip+ma_bytes+4*\n]
    jne ma_fail
    mov rcx,r12
    call CloseHandle
    test eax,eax
    jz ma_fail
.endm
ma_save:
    push r12
    sub rsp,64
    mov rcx,[rip+mw_folder]
    xor edx,edx
    call CreateDirectoryW
    test eax,eax
    jz ma_fail
    mov rcx,[rip+mw_folder]
    call SetCurrentDirectoryW
    test eax,eax
    jz ma_fail
    mw_save mw_src,0
    mw_save mw_obj,1
    mw_save mw_list,2
    add rsp,64
    pop r12
    ret

ma_fail:
    lea rdi,[rip+ma_problem]
    mov esi,OFFSET MA_PROBLEM_N
mp_invalid:
    mov ebx,1
    jmp .Lmw_error
mp_not_found:
    mov ebx,2
.Lmw_error:
    and rsp,-16
    sub rsp,48
    mov ecx,-12
    call GetStdHandle
    mov rcx,rax
    mov rdx,rdi
    mov r8d,esi
    lea r9,[rip+mw_actual]
    mov qword ptr [rsp+32],0
    call WriteFile
    mov ecx,ebx
    call ExitProcess
    ud2
ma_ok:
    and rsp,-16
    sub rsp,32
    xor ecx,ecx
    call ExitProcess
    ud2
