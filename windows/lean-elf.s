# SPDX-License-Identifier: Apache-2.0
# Host a pair of private SysV assembly routines in a native Win64 command.
# Only the frontend uses Windows APIs. No execution of the input object.
.intel_syntax noprefix
.equ LEANASM_ELF_TOOLS,1
.equ RC_LISTING,1
.include "linux/elf-assemble.inc"
.include "linux/recover-elf.inc"
.include "linux/listing.inc"

.bss
.balign 4
elf_decode:     .skip 4
object_listing: .skip 4

.section .rdata,"dr"
asm_help:
    .ascii "Usage: lean-elf.exe --recover INPUT.o NEW.s\r\n"
    .ascii "       lean-elf.exe --listing INPUT.o NEW.txt\r\n"
    .ascii "       lean-elf.exe INPUT.s NEW.o\r\n"
    .ascii "       lean-elf.exe --check INPUT.s REFERENCE.o\r\n"
    .asciz "Trusted Lean x86-64 ELF objects and canonical sources only.\r\n"
asm_written: .asciz "Wrote x86-64 ELF object.\r\n"
asm_match:   .asciz "MATCH: identical ELF object, all bytes.\r\n"
asm_diff:    .asciz "MISMATCH: assembled ELF differs from the reference.\r\n"
elf_recover: .short 45,45,114,101,99,111,118,101,114,0
elf_list:    .short 45,45,108,105,115,116,105,110,103,0
elf_bad:     .asciz "Cannot recover this ELF object. No output file was created.\r\n"
elf_source:  .asciz "Wrote assembly. Use --check to compare with the original.\r\n"
elf_report:  .asciz "Wrote a listing. Use --recover for assembly source.\r\n"

.text
.Lelf_option:
    mov rdi,[rax+8]
    lea rsi,[rip+elf_recover]
    mov ecx,10
    repe cmpsw
    je 1f
    mov rdi,[rax+8]
    lea rsi,[rip+elf_list]
    mov ecx,10
    repe cmpsw
    jne .Lusage
    mov dword ptr [rip+object_listing],1
1:  mov dword ptr [rip+elf_decode],1
    jmp .Lgot_option

# The exclusive output is opened only after a full successful decode.
# Give the decoder its own marks array, one byte per byte of input.
.Lelf_decode:
    mov r12,rax
    mov r13,rdx
    mov r15,rdx
    cmp dword ptr [rip+object_listing],0
    je 1f
    shl r15,2
1:  shl r15,5
    add r15,65536
    mov edx,536870912
    cmp r15,rdx
    cmova r15,rdx
    lea rdx,[r13+r15]
    call .Lalloc
    mov r8,rax
    lea r14,[rax+r13]
    mov rdi,r12
    mov rsi,r13
    mov rdx,r14
    mov rcx,r15
    call lean_elf_recover_x64
    cmp rax,-2
    je .Lfull
    lea rsi,[rip+elf_bad]
    test rax,rax
    jle .Lerror
    jmp .Lwrite_result
.Lelf_wrote:
    lea rsi,[rip+elf_source]
    cmp dword ptr [rip+object_listing],0
    je .Lprint_ok
    lea rsi,[rip+elf_report]
    jmp .Lprint_ok

.include "windows/lean-assemble.s"
