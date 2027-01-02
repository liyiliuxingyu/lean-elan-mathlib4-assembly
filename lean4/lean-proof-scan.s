# SPDX-License-Identifier: Apache-2.0
# Reconcile the two policies of lean-v5-depth and a separate Lean export.
# The input is an LPR1 header followed by three unchanged LF TSV streams.
# Byte identity matters for UTF-8 names. This tool audits reports, not proofs.
.intel_syntax noprefix
.equ LIMIT, 134217728
.equ LINE, 4096
.equ SLOTS, 65536
.section .bss
.balign 16
buffer:     .skip LIMIT+1
by_unit:    .skip 16*SLOTS
by_decl:    .skip 16*SLOTS
direct:     .skip 6*8
strict:     .skip 6*8
official:   .skip 6*8
cursor_d:   .quad 0
cursor_s:   .quad 0
cursor_o:   .quad 0
end_d:      .quad 0
end_s:      .quad 0
end_o:      .quad 0
unit_name:  .quad 0
saved_sp:   .quad 0
.balign 16
part:       .skip 16
counts:     .skip 16
units:      .long 0
target:     .long 0
fields_d:   .long 0
fields_s:   .long 0
answer:     .skip 3*LINE+256
.ifdef WIN64
argc:       .long 0
io_count:   .long 0
argv:       .quad 0
.data
.balign 8
reloc:      .quad buffer
.section .rdata,"dr"
.else
.section .rodata
.endif
usage:      .ascii "lean-proof-scan [zero-based-id] < Review.bin\n"
.equ USAGE_LEN,.-usage
bad:        .ascii "Invalid or inconsistent Lean reports.\n"
.equ BAD_LEN,.-bad
io_fail:    .ascii "Report I/O failed.\n"
.equ IO_LEN,.-io_fail
too_large:  .ascii "Report exceeds 128 MiB.\n"
.equ BIG_LEN,.-too_large
no_row:     .ascii "Declaration id out of range.\n"
.equ ROW_LEN,.-no_row
header:     .ascii "module\ttheorem\tassembly\tofficial_axioms\n"
.equ HEADER_LEN,.-header
unit:       .asciz "unit"
module:     .asciz "module"
yes:        .asciz "checked"
conditional:.asciz "conditional-propext"
other:      .asciz "unsupported"
propext:    .asciz "propext"
axiom:      .asciz "axiom"
type_phase: .asciz "type"
proof_phase:.asciz "proof"
suffix:     .asciz ".olean"
reasons:    .asciz "ambiguous","arguments","axiom","constructor","default-data","default-domain"
            .asciz "environment-limit","expression-limit","inductive","kernel","kernel-limit"
            .asciz "literal","metadata","opaque","quotient","recursor",""
s_units:    .asciz "modules="
s_count:    .asciz " declarations="
s_yes:      .asciz " checked="
s_cond:     .asciz " propext="
s_other:    .asciz " unsupported="
.text
.ifdef WIN64
.globl win_start
win_start:
    sub rsp, 56
    mov [rip+saved_sp], rsp
    call GetCommandLineW
    mov rcx, rax
    lea rdx, [rip+argc]
    call CommandLineToArgvW
    test rax, rax
    jz .Lusage
    mov [rip+argv], rax
    mov rbx, rax
    mov ebp, [rip+argc]
.else
.globl _start
_start:
    mov [rip+saved_sp], rsp
    mov ebp, [rsp]
    lea rbx, [rsp+8]
.endif
    cmp ebp, 1
    je .Linput
    cmp ebp, 2
    jne .Lusage
    mov rsi, [rbx+8]
    xor ecx, ecx
    xor edx, edx
1:
.ifdef WIN64
    movzx eax, word ptr [rsi]
    add rsi, 2
.else
    movzx eax, byte ptr [rsi]
    inc rsi
.endif
    test eax, eax
    jz 2f
    sub eax, '0'
    cmp eax, 9
    ja .Lusage
    inc ecx
    cmp ecx, 8
    ja .Lusage
    imul edx, edx, 10
    add edx, eax
    jmp 1b
2:  test ecx, ecx
    jz .Lusage
    inc edx
    mov [rip+target], edx
.Linput:
    xor r12d, r12d
    lea r13, [rip+buffer]
.ifdef WIN64
    mov ecx, -10
    call GetStdHandle
    mov r14, rax
.endif
.Lread:
    mov edx, LIMIT+1
    sub edx, r12d
    jbe .Lbig
    mov eax, 1048576
    cmp edx, eax
    cmova edx, eax
.ifdef WIN64
    mov r8d, edx
    mov rcx, r14
    lea rdx, [r13+r12]
    lea r9, [rip+io_count]
    mov qword ptr [rsp+32], 0
    call ReadFile
    test eax, eax
    jnz 1f
    call GetLastError
    cmp eax, 109
    je .Lloaded
    jmp .Lio
1:  mov eax, [rip+io_count]
.else
    xor edi, edi
    xor eax, eax
    lea rsi, [r13+r12]
    syscall
    cmp rax, -4
    je .Lread
    test rax, rax
    js .Lio
.endif
    test eax, eax
    jz .Lloaded
    add r12d, eax
    jmp .Lread
.Lloaded:
    cmp r12d, 16+HEADER_LEN
    jb .Lbad
    cmp dword ptr [r13], 0x3152504c
    jne .Lbad
    mov eax, [r13+4]
    mov edx, [r13+8]
    mov ecx, [r13+12]
    cmp ecx, HEADER_LEN
    jb .Lbad
    lea rsi, [r13+16]
    mov [rip+cursor_d], rsi
    add rsi, rax
    mov [rip+end_d], rsi
    mov [rip+cursor_s], rsi
    add rsi, rdx
    mov [rip+end_s], rsi
    lea rdi, [rsi+rcx]
    mov [rip+end_o], rdi
    add r12, r13
    cmp r12, rdi
    jne .Lbad
    mov ecx, HEADER_LEN
    lea rdi, [rip+header]
    repe cmpsb
    jne .Lbad
    mov [rip+cursor_o], rsi
    lea r15, [rip+answer]
    call reconcile
    mov rsp, [rip+saved_sp]
    lea r12, [rip+answer]
    mov r13, r15
    sub r13, r12
    xor r14d, r14d
    mov edi, 1
    jmp .Loutput

.macro fail label,msg,length,rc
\label:
    mov rsp, [rip+saved_sp]
    lea r12, [rip+\msg]
    mov r13d, \length
    mov r14d, \rc
    mov edi, 2
    jmp .Loutput
.endm
fail .Lusage,usage,USAGE_LEN,2
fail .Lbad,bad,BAD_LEN,4
fail .Lio,io_fail,IO_LEN,3
fail .Lbig,too_large,BIG_LEN,5
fail .Lmissing,no_row,ROW_LEN,6
.Loutput:
.ifdef WIN64
    mov ecx, -10
    sub ecx, edi
    call GetStdHandle
    mov rbx, rax
.Lwrite:
    mov rcx, rbx
    mov rdx, r12
    mov r8d, r13d
    lea r9, [rip+io_count]
    mov qword ptr [rsp+32], 0
    call WriteFile
    test eax, eax
    jz .Lerror
    mov eax, [rip+io_count]
.else
.Lwrite:
    mov eax, 1
    mov rsi, r12
    mov rdx, r13
    syscall
    cmp rax, -4
    je .Lwrite
.endif
    test rax, rax
    jle .Lerror
    add r12, rax
    sub r13, rax
    ja .Lwrite
    je .Lexit
.Lerror:
    mov r14d, 3
.Lexit:
.ifdef WIN64
    mov rcx, [rip+argv]
    test rcx, rcx
    jz 1f
    call LocalFree
1:  mov ecx, r14d
    call ExitProcess
.else
    mov eax, 60
    mov edi, r14d
    syscall
.endif

.include "lean4/proof-scan.inc"
.ifndef WIN64
.section .note.GNU-stack,"",@progbits
.endif
