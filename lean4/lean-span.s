# SPDX-License-Identifier: Apache-2.0
# x86-64 file offsets for public functions in the LeanAsm module corpus.
# Both hosts inspect both formats. Never allocate executable memory or run
# any part of an input. Buffer an entire result before the first write.
.intel_syntax noprefix
.equ FILE_MAX, 8*1024*1024
.equ OUT_MAX, 8*1024*1024
.equ NAME_MAX, 4095
.equ FUNC_MAX, 4096
.section .bss
.balign 16
file_bytes:   .skip FILE_MAX+1
output:       .skip OUT_MAX
scratch:      .skip 32
digits:       .skip 24
query:        .skip NAME_MAX+1
.balign 8
sym_base:     .quad 0
str_base:     .quad 0
str_end:      .quad 0
sect_base:    .quad 0
sect_names:   .quad 0
sect_end:     .quad 0
sect_prefix:  .quad 0
format:       .quad 0
raw_start:    .quad 0
raw_limit:    .quad 0
text_name:    .quad 0
name_base:    .quad 0
name_limit:   .quad 0
name_size:    .long 0
query_size:   .long 0
mode:         .long 0
sect_count:   .long 0
sym_count:    .long 0
symtab_index: .long 0
sect_id:      .long 0
file_offset:  .long 0
func_size:    .long 0
nreloc:       .long 0
func_count:   .long 0
matched:      .long 0
total_size:   .long 0
bytes_read:   .long 0
.balign 8
used:         .skip 65536
rela_counts:  .skip 65536*4
hash_names:   .skip 8192*8
.ifdef WIN64
argc:       .long 0
.balign 8
argv:       .quad 0
.data
.balign 8
out_base:   .quad output
.section .rdata,"dr"
.else
.section .rodata
.endif
help:
    .ascii "LeanAsm  |  public functions in x86-64 Lean module objects\n"
    .ascii "  lean-span --table FILE.o        list code ranges as TSV\n"
    .ascii "  lean-span --find PART FILE.o    case-sensitive symbol search\n"
    .ascii "  lean-span --show NAME FILE.o    one exact range with a hex dump\n"
    .ascii "Offsets are file positions before linking. SHA-256 covers code bytes only.\n"
    .ascii "Use with the project's one-function-per-section COFF and ELF exports.\n"
    .ascii "Exit 0 found, 1 no match, 2 usage, 3 I/O, 4 format, 5 size limit.\n"
.equ HELP_SIZE, .-help
bad_io: .ascii "File I/O error.\n"
.equ IO_SIZE, .-bad_io
too_big: .ascii "Tool limit exceeded. Use the pinned LeanAsm module objects.\n"
.equ BIG_SIZE, .-too_big
bad_encoding: .ascii "Invalid or unsupported module object. No result produced.\n"
.equ BAD_SIZE, .-bad_encoding
no_match: .ascii "No matching public function.\n"
.equ MISS_SIZE, .-no_match
option_table:.asciz "--table"
option_help: .asciz "--help"
option_show: .asciz "--show"
option_find: .asciz "--find"
hex_table:   .ascii "0123456789abcdef"
title: .asciz "format\tsymbol\tsection\tsymbol_index\tfile_offset\tcode_bytes\trelocations\tsha256\n"
coff_label: .asciz "COFF\t"
elf_label:  .asciz "ELF64\t"
coff_text:  .ascii ".text$"
elf_text:   .ascii ".text."
.macro byteout c
    mov byte ptr [r15], \c
    inc r15
.endm
.macro putstr name
    lea rsi, [rip+\name]
    call .Lcopy
.endm
.macro field name
    mov eax, [rip+\name]
    call .Lnumber
.endm

.text
.ifdef WIN64
.globl win_start
win_start:
    sub rsp, 72                        # alignment, shadow and three stack args
    mov r15, [rip+out_base]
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
    lea r15, [rip+output]
    mov ebp, [rsp]
    lea rbx, [rsp+8]
.endif
    cmp ebp, 2
    jb .Lusage
    lea rdi, [rip+option_help]
    call .Loption
    je .Lhelp
    cmp ebp, 4
    je .Lfilter
    cmp ebp, 3
    jne .Lusage
    lea rdi, [rip+option_table]
    call .Loption
    jne .Lusage
    jmp .Lfile
.Lfilter:
    mov dword ptr [rip+mode], 1
    lea rdi, [rip+option_show]
    call .Loption
    je 1f
    mov dword ptr [rip+mode], 2
    lea rdi, [rip+option_find]
    call .Loption
    jne .Lusage
1:  mov rsi, [rbx+16]
    lea rdi, [rip+query]
    xor ecx, ecx
2:
.ifdef WIN64
    movzx eax, word ptr [rsi]
    add rsi, 2
.else
    movzx eax, byte ptr [rsi]
    inc rsi
.endif
    test eax, eax
    jz 3f
    cmp eax, 0x7f
    jae .Lusage
    cmp ecx, NAME_MAX
    jae .Lusage
    mov [rdi+rcx], al
    inc ecx
    jmp 2b
3:  test ecx, ecx
    jz .Lusage
    mov [rip+query_size], ecx
    add rbx, 8
.Lfile:
# Read a named file without modifying it. A final extra byte distinguishes
# a full buffer from an oversized file. Reads can complete in short pieces.
.ifdef WIN64
    mov rcx, [rbx+16]
    mov edx, 0x80000000
    mov r8d, 7
    xor r9d, r9d
    mov qword ptr [rsp+32], 3          # OPEN_EXISTING
    mov qword ptr [rsp+40], 128
    mov qword ptr [rsp+48], 0
    call CreateFileW
.else
    mov eax, 257                       # openat(AT_FDCWD, path, O_RDONLY)
    mov edi, -100
    mov rsi, [rbx+16]
    xor edx, edx
    xor r10d, r10d
    syscall
.endif
.ifdef WIN64
    cmp rax, -1
    je .Lio
.else
    test rax, rax
    js .Lio
.endif
    mov rbx, rax
    lea r12, [rip+file_bytes]
    mov r13, r12
    mov ebp, FILE_MAX+1
.Lread:
.ifdef WIN64
    mov rcx, rbx
    mov rdx, r13
    mov r8d, ebp
    lea r9, [rip+bytes_read]
    mov qword ptr [rsp+32], 0
    call ReadFile
    test eax, eax
    jz .Lio
    mov eax, [rip+bytes_read]
.else
    xor eax, eax
    mov rdi, rbx
    mov rsi, r13
    mov edx, ebp
    syscall
    cmp rax, -4
    je .Lread
.endif
    test rax, rax
    js .Lio
    jz .Lclose
    add r13, rax
    sub rbp, rax
    jnz .Lread
    jmp .Lsize
.Lclose:
.ifdef WIN64
    mov rcx, rbx
    call CloseHandle
    test eax, eax
    jz .Lio
.else
    mov eax, 3
    mov rdi, rbx
    syscall
    test rax, rax
    js .Lio
.endif
    mov r14, rsp
    putstr title
    mov rax, r13
    sub rax, r12
    cmp eax, 64
    jb .Lbad
    cmp word ptr [r12], 0x8664
    je .Lcoff
    cmp dword ptr [r12], 0x464c457f
    je .Lelf
.Lbad:
    mov rsp, r14
    jmp .Linvalid
.Llarge:
    mov rsp, r14
    jmp .Lsize
.Lcomplete:
    cmp dword ptr [rip+func_count], 0
    je .Lbad
    cmp dword ptr [rip+matched], 0
    je .Lmiss
    lea r12, [rip+output]
    mov r13, r15
    sub r13, r12
    xor r14d, r14d
    mov edi, 1
    jmp .Loutput
.Lmiss:
    lea r12, [rip+no_match]
    mov r13d, MISS_SIZE
    mov r14d, 1
    jmp .Lfailure

.include "lean4/span-coff.inc"
.include "lean4/span-elf.inc"
.include "lean4/span-output.inc"

.Loption:
    mov rsi, [rbx+8]
1:  movzx edx, byte ptr [rdi]
    inc rdi
.ifdef WIN64
    movzx eax, word ptr [rsi]
    add rsi, 2
.else
    movzx eax, byte ptr [rsi]
    inc rsi
.endif
    cmp eax, edx
    jne 2f
    test eax, eax
    jnz 1b
2:  ret

.Lcopy:
    lodsb
    test al, al
    jz 1f
    mov [r15], al
    inc r15
    jmp .Lcopy
1:  ret
.Lnumber:
    lea rsi, [rip+digits+16]
    mov ecx, 10
1:  xor edx, edx
    div ecx
    add dl, 48
    dec rsi
    mov [rsi], dl
    test eax, eax
    jnz 1b
    lea rax, [rip+digits+16]
2:  mov dl, [rsi]
    inc rsi
    mov [r15], dl
    inc r15
    cmp rsi, rax
    jne 2b
    ret

.Lhelp:
    cmp ebp, 2
    jne .Lusage
    lea r12, [rip+help]
    mov r13d, HELP_SIZE
    xor r14d, r14d
    mov edi, 1
    jmp .Loutput
.Lusage:
    lea r12, [rip+help]
    mov r13d, HELP_SIZE
    mov r14d, 2
    jmp .Lfailure
.Lio:
    lea r12, [rip+bad_io]
    mov r13d, IO_SIZE
    mov r14d, 3
    jmp .Lfailure
.Linvalid:
    lea r12, [rip+bad_encoding]
    mov r13d, BAD_SIZE
    mov r14d, 4
    jmp .Lfailure
.Lsize:
    lea r12, [rip+too_big]
    mov r13d, BIG_SIZE
    mov r14d, 5
    jmp .Lfailure
.Lfailure:
    mov edi, 2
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
    lea r9, [rip+bytes_read]
    mov qword ptr [rsp+32], 0
    call WriteFile
    test eax, eax
    jz .Lerror
    mov eax, [rip+bytes_read]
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
    jz .Lexit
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
    mov edi, r14d
    mov eax, 60
    syscall
.section .note.GNU-stack,"",@progbits
.endif
