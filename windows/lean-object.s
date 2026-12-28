# SPDX-License-Identifier: Apache-2.0
# Decode a trusted Lean x86-64 COFF module into a new Intel-syntax source.
# No CRT, LLVM or child process. The original file is never executed.
.intel_syntax noprefix
.equ LEANASM_COFF,1
.equ RC_PORTABLE,1
.equ RC_LISTING,1

.bss
.balign 8
object_input:  .skip 8
object_output: .skip 8
written:       .skip 4
got_left:      .skip 4
object_argc:   .skip 4
object_image:  .skip 4
object_listing: .skip 4

.section .rdata,"dr"
object_help:
    .ascii "Usage: lean-object.exe INPUT.o NEW.s   (use - for standard output)\r\n"
    .ascii "       lean-object.exe --listing INPUT.o NEW.txt   (offsets, code and relocations)\r\n"
    .ascii "       lean-object.exe --image INPUT.o NEW.s   (fixed COFF or ELF image)\r\n"
    .asciz "Trusted x64 objects only. Reassemble and compare before use.\r\n"
object_list: .short 45,45,108,105,115,116,105,110,103,0
object_list_ok: .asciz "Wrote a listing for reading. Use ordinary mode for reassembly.\r\n"
object_img: .short 45,45,105,109,97,103,101,0
object_option: .short 45,45,104,101,108,112,0
object_img_bad: .asciz "Cannot recover image. Expected a supported x64 COFF or ELF object.\r\n"
object_ok: .asciz "Wrote Intel assembly. Reassembly has not been checked.\r\n"

.text
.globl win_start
win_start:
    and rsp,-16
    sub rsp,64
    cld
    call GetCommandLineW
    mov rcx,rax
    lea rdx,[rip+object_argc]
    call CommandLineToArgvW
    lea rsi,[rip+object_help]
    test rax,rax
    jz .Lerror
    cmp dword ptr [rip+object_argc],4
    jne 2f
    mov rdi,[rax+8]
    lea rsi,[rip+object_img]
    mov ecx,8
    repe cmpsw
    jne .Ltry_list
    mov dword ptr [rip+object_image],1
    jmp .Loption
.Ltry_list:
    mov rdi,[rax+8]
    lea rsi,[rip+object_list]
    mov ecx,10
    repe cmpsw
    lea rsi,[rip+object_help]
    jne .Lerror
    mov dword ptr [rip+object_listing],1
.Loption:
    add rax,8
    jmp 1f
2:  cmp dword ptr [rip+object_argc],3
    je 1f
    cmp dword ptr [rip+object_argc],2
    jne .Lerror
    mov rdi,[rax+8]
    lea rsi,[rip+object_option]
    mov ecx,7
    repe cmpsw
    lea rsi,[rip+object_help]
    jne .Lerror
    jmp .Lprint_ok
1:  mov rcx,[rax+8]
    mov [rip+object_input],rcx
    mov rcx,[rax+16]
    mov [rip+object_output],rcx
    jmp .Lrecover

.Lsuccess:
    lea rsi,[rip+object_ok]
    cmp dword ptr [rip+object_listing],0
    je .Lprint_ok
    lea rsi,[rip+object_list_ok]
.Lprint_ok:
    mov ecx,-11
    call .Lsay
.Lquiet_success:
    xor ecx,ecx
    call ExitProcess

.Lerror:
    and rsp,-16
    sub rsp,32
    mov ecx,-12
    call .Lsay
    mov ecx,1
    call ExitProcess

.Lsay:
    sub rsp,56
    call GetStdHandle
    mov rcx,rax
    mov rdx,rsi
    xor r8d,r8d
1:  cmp byte ptr [rsi+r8],0
    je 2f
    inc r8d
    jmp 1b
2:  lea r9,[rip+written]
    mov qword ptr [rsp+32],0
    call WriteFile
    add rsp,56
    ret

.Lopen_read:
    sub rsp,56
    mov edx,0x80000000
    mov r8d,1
    xor r9d,r9d
    mov qword ptr [rsp+32],3
    mov qword ptr [rsp+40],128
    mov qword ptr [rsp+48],0
    call CreateFileW
    cmp rax,-1
    je .Lrc_bad
    mov rbx,rax
    mov rcx,rax
    call GetFileType
    cmp eax,1
    jne .Lrc_bad
    mov rax,rbx
    add rsp,56
    ret

.include "lean4/amd64-decode.inc"
.include "recover.inc"
.include "listing.inc"
.include "lean4/image-dump.inc"
