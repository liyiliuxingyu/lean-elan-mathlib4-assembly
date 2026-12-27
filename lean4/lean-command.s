# SPDX-License-Identifier: Apache-2.0
# One image. Enter each statically linked frontend with the original System V
# startup stack and a single optional input path. No exec or PATH resolution.
.intel_syntax noprefix
.section .rodata
.Lhelp: .asciz "--help"
.Lversion: .asciz "--version"
.Lcompile: .asciz "--compile-u64"
.Lobject: .asciz "--compile-u64-o"
.Lprogram: .asciz "--compile-u64-exe"
.set program_len,.-.Lprogram
.Llink: .asciz "--link-u64-o"
.set link_len,.-.Llink
.Lassemble: .asciz "--assemble-u64"
.set assemble_len,.-.Lassemble
.Ldisasm: .asciz "--disassemble-u64-o"
.set disasm_len,.-.Ldisasm
.Lusage:
    .ascii "usage: lean [--compile-u64] [FILE|-]\n"
    .ascii "  --compile-u64-exe INPUT OUTPUT: standalone console image (- for a pipe)\n"
    .ascii "  --link-u64-o INPUT OUTPUT: link a checked UInt64 object (- for a pipe)\n"
    .ascii "  theorem files: propositional and tactic subset\n"
    .ascii "  example and def files: dependent core subset\n"
    .ascii "  --compile-u64: emit x86-64 GNU assembly for UInt64 definitions\n"
    .ascii "  --assemble-u64 INPUT OUTPUT: assemble canonical UInt64 text (- for a pipe)\n"
    .ascii "  --disassemble-u64-o INPUT: recover assembly from a direct --compile-u64-o file\n"
.ifdef WIN64
    .ascii "  --compile-u64-o INPUT OUTPUT: write a new Win64 COFF object (- for a pipe)\n"
.else
    .ascii "  --compile-u64-o INPUT OUTPUT: write a new Linux ELF64 object (- for a pipe)\n"
.endif
.set help_len,.-.Lusage
.Labout:
.ifdef WIN64
    .ascii "lean-asm (partial Lean 4.19.0 port, Windows x86-64)\n"
.else
    .ascii "lean-asm (partial Lean 4.19.0 port, Linux x86-64)\n"
.endif
.set version_len,.-.Labout
.text
.globl _start
_start:
    cld
    cmp qword ptr [rsp],1
    je lean_check_start
    mov rdx,[rsp+16]
    cmp byte ptr [rdx],45
    jne lean_check_start
    cmp byte ptr [rdx+1],45
    jne lean_check_start
    mov rsi,rdx
    lea rdi,[rip+.Lcompile]
    mov ecx,14
    repe cmpsb
    je .Lcompile_mode
    mov rsi,rdx
    lea rdi,[rip+.Lobject]
    mov ecx,16
    repe cmpsb
    je .Lobject_mode
    mov rsi,rdx
    lea rdi,[rip+.Lprogram]
    mov ecx,program_len
    repe cmpsb
    je .Lprogram_mode
    mov rsi,rdx
    lea rdi,[rip+.Llink]
    mov ecx,link_len
    repe cmpsb
    je .Llink_mode
    mov rsi,rdx
    lea rdi,[rip+.Lassemble]
    mov ecx,assemble_len
    repe cmpsb
    je .Lassemble_mode
    mov rsi,rdx
    lea rdi,[rip+.Ldisasm]
    mov ecx,disasm_len
    repe cmpsb
    je .Ldisasm_mode
    cmp qword ptr [rsp],2
    jne .Lbad
    mov rsi,rdx
    lea rdi,[rip+.Lversion]
    mov ecx,10
    repe cmpsb
    je .Lversion_mode
    mov rsi,rdx
    lea rdi,[rip+.Lhelp]
    mov ecx,7
    repe cmpsb
    jne .Lbad
    mov edi,1
    xor r8d,r8d
    jmp .Lusage_mode
.Lassemble_mode:
    cmp qword ptr [rsp],4
    jne .Lbad
    mov rdi,[rsp+24]
    mov rsi,[rsp+32]
    jmp u64_assemble_native
.Ldisasm_mode:
    cmp qword ptr [rsp],3
    jne .Lbad
    mov rdi,[rsp+24]
    jmp u64_disassemble_native
.Llink_mode:
    cmp qword ptr [rsp],4
    jne .Lbad
    mov rax,[rsp+32]
    mov [rip+u64_native_program_path],rax
    mov rdi,[rsp+24]
    jmp u64_disassemble_native
.Lprogram_mode:
    cmp qword ptr [rsp],4
    jne .Lbad
    mov rax,[rsp+32]
    mov [rip+u64_native_program_path],rax
.Lobject_mode:
    cmp qword ptr [rsp],4
    jne .Lbad
    mov rax,[rsp+32]
    mov [rip+u64_native_object_path],rax
    dec qword ptr [rsp]
.Lcompile_mode:
    cmp qword ptr [rsp],3
    ja .Lbad
    dec qword ptr [rsp]
    mov rax,[rsp+24]
    mov [rsp+16],rax
    mov qword ptr [rsp+24],0
    jmp u64__start
.Lversion_mode:
    mov edi,1
    xor r8d,r8d
    lea rsi,[rip+.Labout]
    mov edx,version_len
    jmp .Loutput
.Lbad:
    mov edi,2
    mov r8d,2
.Lusage_mode:
    lea rsi,[rip+.Lusage]
    mov edx,help_len
.Loutput:
    mov eax,1
    syscall
    cmp rax,-4
    je .Loutput
    test rax,rax
    jle .Lwrite_error
    add rsi,rax
    sub rdx,rax
    jnz .Loutput
    mov edi,r8d
    jmp .Lexit
.Lwrite_error:
    mov edi,2
.Lexit:
    mov eax,60
    syscall
.section .note.GNU-stack,"",@progbits
