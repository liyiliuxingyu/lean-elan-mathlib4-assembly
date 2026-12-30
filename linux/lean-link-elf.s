# SPDX-License-Identifier: Apache-2.0
# Native static ELF64 linker for the project's x86-64 assembly programs.
# Both hosts consume the same System V objects. Use trusted inputs.
.intel_syntax noprefix
.equ LE_FILES, 256
.equ LE_INPUT, 33554432
.equ LE_OUTPUT, 33554432
.equ LE_DATA, 1073741824
.equ LE_BASE, 0x400000
.equ LE_SECS, 128
.equ LE_SYMBOLS, 524288
.equ LE_HASH, 65536
.equ LE_FIXES, 1048576

# Per-input record and its per-section map.
.equ F_BUF, 0
.equ F_SIZE, 8
.equ F_SEC, 16
.equ F_COUNT, 24
.equ F_NAMES, 32
.equ F_STRLEN, 40
.equ F_SYMS, 48
.equ F_SYMNO, 56
.equ F_NSYM, 60
.equ F_STR, 64
.equ F_NSTR, 72
.equ F_MAP, 80
.equ F_VALS, 88
.equ F_LIMIT, 96
.equ F_MASK, 100
.equ F_PATH, 104
.equ F_MERGE_NO, 112
.equ F_GOT, 116
.equ F_PREFIX, 120
.equ F_BYTES, 128
.equ M_GROUP, 0
.equ M_OFF, 4
.equ M_HOST, 8
.equ M_SIZE, 16

# Output section descriptors. Zero size suppresses the section.
.equ G_SIZE, 0
.equ G_ALIGN, 4
.equ G_FILE, 8
.equ G_VMA, 12
.equ G_TYPE, 16
.equ G_FLAGS, 20
.equ G_NAME, 24
.equ G_ID, 28
.equ G_BYTES, 32
.equ NOTE, 1
.equ CODE, 2
.equ CONST, 3
.equ FRAME, 4
.equ TLSZERO, 5
.equ DATA, 6
.equ ZERO, 7
.equ STRINGS, 8

.bss
.balign 16
.Lle_files:  .skip F_BYTES*LE_FILES
.Lle_maps:   .skip LE_FILES*LE_SECS*M_SIZE
.Lle_values: .skip LE_SYMBOLS*8
.Lle_index:  .skip LE_HASH*16
.Lle_mark:   .skip LE_OUTPUT/8+8
.Lle_groups: .skip 9*G_BYTES
.Lle_next:   .quad 0
.Lle_target: .quad 0
.Lle_enter:  .quad 0
.Lle_digest: .quad 0
.Lle_count:  .long 0
.Lle_creating: .long 0
.Lle_nsyms:  .long 0
.Lle_global: .long 0
.Lle_nfix:   .long 0
.Lle_entry:  .long 0
.Lle_size:   .long 0
.Lle_phnum:  .long 0
.Lle_shnum:  .long 0
.Lle_shoff:  .long 0
.Lle_stats:  .skip 160
.Lle_hash:   .skip 32
.Lle_names:  .skip 128
.balign 16
.Lle_input:  .skip LE_INPUT
.Lle_image:  .skip LE_OUTPUT

.section .rodata
.Lle_help: .asciz "--help"
.Lle_want: .asciz "--expect"
.Lle_raw:  .asciz "--entry"
.Lle_lib:    .asciz "--archive"
.Lle_libsum: .asciz "--archive-expect"
.Lle_usage:
    .ascii "LeanAsm | native x86-64 ELF linker for static assembly tools\n"
    .ascii "  lean-link-elf --entry ENTRY NEW-FILE INPUT.o ...\n"
    .ascii "  lean-link-elf --expect SHA256 ENTRY NEW-FILE INPUT.o ...\n"
    .ascii "  lean-link-elf --archive NEW.a INPUT.o ...\n"
    .ascii "  lean-link-elf --archive-expect SHA256 NEW.a INPUT.o ...\n"
    .ascii "  Group: --group PREFIX INPUT.o ... --end-group (- for no prefix).\n"
    .ascii "Use trusted ELF64 little-endian AMD64 objects. Optional final GNU archive, no CRT.\n"
    .asciz "Up to 256 objects. A new output name is required. Target: Linux x86-64.\n"
.Lle_filemsg: .asciz "Cannot read a complete regular input file.\n"
.Lle_badmsg:  .asciz "Invalid or unsupported x86-64 ELF object.\n"
.Lle_dupe:    .asciz "Duplicate global definition.\n"
.Lle_undef:   .asciz "Undefined symbol or no valid entry in .text.\n"
.Lle_relam:   .asciz "Invalid, overlapping or unsupported relocation.\n"
.Lle_space:   .asciz "Input, section, symbol, relocation or image limit exceeded.\n"
.Lle_nomatch: .asciz "Output digest differs. No file created.\n"
.Lle_newfile: .asciz "Cannot create or write a new output file.\n"
.Lle_chars:   .ascii "0123456789abcdef"
.Lle_ok:      .asciz "Linked static x86-64 ELF.\n"

.text
.globl _start
_start:
    cld
    mov r13, [rsp]
    cmp r13, 2
    jb .Lle_args
    mov rsi, [rsp+16]
    lea rdi, [rip+.Lle_help]
    call .Lle_equal
    je .Lle_show
    cmp r13, 4
    jb .Lle_args
    lea r14, [rsp+24]
    mov rsi, [rsp+16]
    lea rdi, [rip+.Lle_lib]
    call .Lle_equal
    je .Lle_library_options
    cmp r13, 5
    jb .Lle_args
    mov rsi, [rsp+16]
    lea rdi, [rip+.Lle_raw]
    call .Lle_equal
    je .Lle_options
    mov rsi, [rsp+16]
    lea rdi, [rip+.Lle_libsum]
    call .Lle_equal
    jne 1f
    mov dword ptr [rip+.Lle_creating], 1
    jmp .Lle_hash_input
1:  cmp r13, 6
    jb .Lle_args
    mov rsi, [rsp+16]
    lea rdi, [rip+.Lle_want]
    call .Lle_equal
    jne .Lle_args
.Lle_hash_input:
    mov rsi, [r14]
    mov [rip+.Lle_digest], rsi
    mov ecx, 64
1:  lodsb
    sub al, '0'
    cmp al, 9
    jbe 2f
    sub al, 'a'-'0'
    cmp al, 5
    ja .Lle_args
2:  dec ecx
    jnz 1b
    cmp byte ptr [rsi], 0
    jne .Lle_args
    add r14, 8
    dec r13
.Lle_options:
    cmp dword ptr [rip+.Lle_creating], 0
    jne .Lle_library_options
    sub r13, 4
    cmp r13, 4*LE_FILES
    ja .Lle_limit
    mov rdi, [r14]
    cmp byte ptr [rdi], 0
    je .Lle_args
    mov [rip+.Lle_enter], rdi
    add r14, 8
    jmp .Lle_set_target
.Lle_library_options:
    mov dword ptr [rip+.Lle_creating], 1
    sub r13, 3
    cmp r13, LE_FILES
    ja .Lle_limit
.Lle_set_target:
    mov rdi, [r14]
    cmp byte ptr [rdi], 0
    je .Lle_args
    mov [rip+.Lle_target], rdi
    add r14, 8
    lea r12, [rip+.Lle_files]
    lea r15, [rip+.Lle_maps]
    lea rax, [rip+.Lle_input]
    mov [rip+.Lle_next], rax
.Lle_load:
    mov rsi, [r14]
    lea rdi, [rip+.Lle_group]
    call .Lle_equal
    je .Lle_open_group
    mov rsi, [r14]
    lea rdi, [rip+.Lle_ungroup]
    call .Lle_equal
    je .Lle_close_group
    inc dword ptr [rip+.Lle_count]
    cmp dword ptr [rip+.Lle_count], LE_FILES
    ja .Lle_limit
    mov rax, [r14]
    mov [r12+F_PATH], rax
    mov [r12+F_MAP], r15
    call .Lle_read
    mov rax, [r12+F_BUF]
    mov rdx, 0x0a3e686372613c21
    cmp [rax], rdx
    jne 1f
    cmp r13d, 1
    jne .Lle_bad_ar
    cmp dword ptr [rip+.Lle_creating], 0
    jne .Lle_bad_ar
    cmp qword ptr [rip+.Lle_begin_file], 0
    jne .Lle_group_error
    call .Lle_archive
    jmp .Lle_loaded
1:  call .Lle_parse
    call .Lle_prefix_file
    add r12, F_BYTES
    add r15, LE_SECS*M_SIZE
.Lle_next_arg:
    add r14, 8
    dec r13d
    jnz .Lle_load
.Lle_loaded:
    cmp qword ptr [rip+.Lle_begin_file], 0
    jne .Lle_group_error
    cmp dword ptr [rip+.Lle_creating], 0
    jne .Lle_make_archive
    call .Lle_layout
    lea r12, [rip+.Lle_files]
    mov r13d, [rip+.Lle_count]
1:  call .Lle_define
    add r12, F_BYTES
    dec r13d
    jnz 1b
    cmp dword ptr [rip+.Lle_entry], 0
    je .Lle_missing
    lea r12, [rip+.Lle_files]
    mov r13d, [rip+.Lle_count]
1:  call .Lle_resolve
    call .Lle_relocate
    add r12, F_BYTES
    dec r13d
    jnz 1b
    cmp dword ptr [rip+.Lle_to_fix], 0
    jne .Lle_invalid_rela
    call .Lle_headers
.Lle_ready:
    mov rbx, [rip+.Lle_digest]
    test rbx, rbx
    jz .Lle_create
    lea rdi, [rip+.Lle_image]
    mov esi, [rip+.Lle_size]
    lea rdx, [rip+.Lle_hash]
    call mathlib_sha256
    lea rsi, [rip+.Lle_hash]
    lea rdi, [rip+.Lle_chars]
    mov ecx, 32
1:  movzx eax, byte ptr [rsi]
    mov edx, eax
    shr edx, 4
    and eax, 15
    mov dl, [rdi+rdx]
    mov al, [rdi+rax]
    cmp dl, [rbx]
    jne .Lle_hash_bad
    cmp al, [rbx+1]
    jne .Lle_hash_bad
    inc rsi
    add rbx, 2
    dec ecx
    jnz 1b
.Lle_create:
    mov rdi, [rip+.Lle_target]
    mov esi, 0x800c1                 # O_EXCL | O_CREAT | O_WRONLY | O_CLOEXEC
    mov edx, 493                     # 0755, subject to umask
    cmp dword ptr [rip+.Lle_creating], 0
    je 1f
    mov edx, 420                     # 0644 for libraries
1:  mov eax, 2
    syscall
    test rax, rax
    js .Lle_failed
    mov edi, eax
    lea rsi, [rip+.Lle_image]
    mov edx, [rip+.Lle_size]
    call .Lle_write
    mov eax, 3
    syscall
    test rax, rax
    js .Lle_failed
    lea rsi, [rip+.Lle_ok]
    cmp dword ptr [rip+.Lle_creating], 0
    je .Lle_done
    lea rsi, [rip+.Lle_lib_ok]
    jmp .Lle_done
.Lle_show:
    cmp r13, 2
    jne .Lle_args
    lea rsi, [rip+.Lle_usage]
.Lle_done:
    mov edi, 1
    xor ebx, ebx
    jmp .Lle_message
.Lle_args:
    lea rsi, [rip+.Lle_usage]
    jmp .Lle_fail
.Lle_input_error:
    lea rsi, [rip+.Lle_filemsg]
    jmp .Lle_fail
.Lle_bad:
    lea rsi, [rip+.Lle_badmsg]
    jmp .Lle_fail
.Lle_duplicate:
    lea rsi, [rip+.Lle_dupe]
    jmp .Lle_fail
.Lle_missing:
    lea rsi, [rip+.Lle_undef]
    jmp .Lle_fail
.Lle_invalid_rela:
    lea rsi, [rip+.Lle_relam]
    jmp .Lle_fail
.Lle_limit:
    lea rsi, [rip+.Lle_space]
    jmp .Lle_fail
.Lle_hash_bad:
    lea rsi, [rip+.Lle_nomatch]
    jmp .Lle_fail
.Lle_failed:
    lea rsi, [rip+.Lle_newfile]
.Lle_fail:
    mov edi, 2
    mov ebx, 2
.Lle_message:
    xor edx, edx
1:  cmp byte ptr [rsi+rdx], 0
    je 2f
    inc edx
    jmp 1b
2:  call .Lle_write
    mov edi, ebx
.Lle_exit:
    mov eax, 60
    syscall
    ud2
.Lle_write:
    mov eax, 1
    syscall
    cmp rax, -4
    je .Lle_write
    test rax, rax
    jle .Lle_io_error
    add rsi, rax
    sub rdx, rax
    jnz .Lle_write
    ret
.Lle_io_error:
    mov edi, 2
    jmp .Lle_exit
.Lle_equal:
    mov al, [rdi]
    cmp al, [rsi]
    jne 1f
    inc rdi
    inc rsi
    test al, al
    jnz .Lle_equal
1:  ret

# One bounded copy per file. Retain offsets and sizes separately from all
# output addresses. Parsing never changes incoming headers or symbols.
.Lle_read:
    mov rdi, [r12+F_PATH]
    mov esi, 0x80800
    xor edx, edx
    mov eax, 2
    syscall
    cmp rax, -4
    je .Lle_read
    test rax, rax
    js .Lle_input_error
    mov ebx, eax
    mov edi, eax
    lea rsi, [rip+.Lle_stats]
    mov eax, 5
    syscall
    test rax, rax
    js .Lle_input_error
    mov eax, [rsi+24]
    and eax, 0xf000
    cmp eax, 0x8000
    jne .Lle_input_error
    mov rdx, [rsi+48]
    cmp rdx, 64
    jl .Lle_input_error
    mov [r12+F_SIZE], rdx
    mov rsi, [rip+.Lle_next]
    mov [r12+F_BUF], rsi
    lea rax, [rip+.Lle_input+LE_INPUT]
    sub rax, rsi
    cmp rdx, rax
    ja .Lle_limit
    mov edi, ebx
1:  xor eax, eax
    syscall
    cmp rax, -4
    je 1b
    test rax, rax
    jle .Lle_input_error
    add rsi, rax
    sub rdx, rax
    jnz 1b
    add rsi, 7
    and rsi, -8
    mov [rip+.Lle_next], rsi
    mov eax, 3
    syscall
    test eax, eax
    js .Lle_input_error
    ret

.include "linux/elf-link-input.inc"
.include "linux/elf-link-group.inc"
.include "linux/elf-link-archive.inc"
.include "linux/elf-link-library.inc"
.include "linux/elf-link-merge.inc"
.include "linux/elf-link-frame.inc"
.include "linux/elf-link-layout.inc"
.include "linux/elf-link-symbols.inc"
.include "linux/elf-link-relocs.inc"
.include "linux/elf-link-output.inc"
.section .note.GNU-stack,"",@progbits
