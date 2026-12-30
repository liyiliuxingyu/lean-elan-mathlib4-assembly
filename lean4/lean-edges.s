# SPDX-License-Identifier: Apache-2.0
# Read Lean 4.39 private compacted modules directly, without libLean.
# Input is a trusted local toolchain snapshot. Never execute module code.
.intel_syntax noprefix
.equ MOD_LIMIT, 16384
.equ ARC_LIMIT, 1048576
.equ KEY_LIMIT, 1048576
.equ ROW_LIMIT, 2097152
.equ EDGE_LIMIT, 67108864
.equ LABEL_LIMIT, 134217728
.equ VD_GRAPH, 1
.equ VD_LIST, 2
.equ VD_SHOW, 3
.bss
.balign 8
.Lvp_imports: .quad 0
.Lvp_total:   .quad 0
.Lvp_public:  .byte 0
.Lvd_mode:    .byte 0
.balign 8
.Lvd_root:    .quad 0
.Lvd_cli:     .quad 0
.Lvd_left:    .quad 0
.Lvd_arg:     .quad 0

.include "v5_regions.inc"
.include "v5_records.inc"
.include "v5_stream.inc"
.section .rodata
.Lvd_help_arg: .asciz "--help"
.Lvd_graph_arg:.asciz "--graph"
.Lvd_modules_arg: .asciz "--modules"
.Lvd_show_arg: .asciz "--refs"
.Lvd_help:
    .ascii "LeanAsm  |  Direct dependencies from private Lean 4.39 data\n"
    .ascii "  lean-edges --modules LIB MODULE...       list imports in load order\n"
    .ascii "  lean-edges --graph LIB MODULE... > NEW.bin\n"
    .ascii "  lean-edges --refs FILE.olean NAME        list direct references\n"
    .ascii "LIB is the lib/lean directory. Use complete trusted local module files.\n"
    .asciz "Redirect binary output with cmd.exe or a POSIX shell.\n"
.Lvd_bad: .asciz "Malformed or unsupported Lean 4.39 data.\n"
.Lvd_limit: .asciz "Lean graph size or memory limit exceeded.\n"
.Lvd_open_error: .asciz "Cannot read a required module file.\n"
.Lvd_write_error: .asciz "Cannot write the result.\n"
.Lvd_invalid_name: .asciz "Unsupported module name or path.\n"
.Lvd_cycle: .asciz "Cycle in the module imports.\n"
.Lvd_missing: .asciz "Unresolved constant in the module closure.\n"
.Lvd_conflict: .asciz "Unexpected duplicate declaration in the module closure.\n"
.Lvd_absent: .asciz "No matching declaration in this module.\n"
.Lvd_in: .asciz "Module: "
.text
.globl _start
_start:
    cld
    mov rax, [rsp]
    cmp rax, 2
    jb .Lvd_usage
    mov rsi, [rsp+16]
    lea rdi, [rip+.Lvd_help_arg]
    call .Lvd_equal
    je .Lvd_usage_help
    cmp qword ptr [rsp], 4
    jb .Lvd_usage
    mov rsi, [rsp+16]
    lea rdi, [rip+.Lvd_show_arg]
    call .Lvd_equal
    je .Lvd_single
    mov byte ptr [rip+.Lvd_mode], VD_LIST
    mov rsi, [rsp+16]
    lea rdi, [rip+.Lvd_modules_arg]
    call .Lvd_equal
    je .Lvd_args
    mov rsi, [rsp+16]
    lea rdi, [rip+.Lvd_graph_arg]
    call .Lvd_equal
    jne .Lvd_usage
    mov byte ptr [rip+.Lvd_mode], VD_GRAPH
.ifdef WIN64
    mov eax, 0x505
    syscall
    test eax, eax
    jnz .Lvd_usage
.else
    mov eax, 16
    mov edi, 1
    mov esi, 0x5401
    lea rdx, [rip+.Lvp_stat]
    syscall
    test eax, eax
    jz .Lvd_usage
.endif
.Lvd_args:
    mov rax, [rsp+24]
    cmp byte ptr [rax], 0
    je .Lvd_usage
    mov [rip+.Lvd_root], rax
    lea rax, [rsp+32]
    mov [rip+.Lvd_cli], rax
    mov rax, [rsp]
    sub rax, 3
    mov [rip+.Lvd_left], rax
    mov byte ptr [rip+.Lvp_public], 1
.Lvd_arg_loop:
    mov rax, [rip+.Lvd_cli]
    mov rsi, [rax]
    call .Lvd_intern_module
    call .Lvd_discover
    add qword ptr [rip+.Lvd_cli], 8
    dec qword ptr [rip+.Lvd_left]
    jnz .Lvd_arg_loop
    mov byte ptr [rip+.Lvp_public], 0
    cmp byte ptr [rip+.Lvd_mode], VD_LIST
    je .Lvd_order_report
    jmp .Lvd_graph
.Lvd_single:
    cmp qword ptr [rsp], 4
    jne .Lvd_usage
    mov byte ptr [rip+.Lvd_mode], VD_SHOW
    mov rax, [rsp+32]
    cmp byte ptr [rax], 0
    je .Lvd_usage
    mov [rip+.Lvd_arg], rax
    mov rdi, [rsp+24]
    call .Lvp_load
    jmp .Lvd_show
.Lvd_equal:
    mov al, [rsi]
    cmp al, [rdi]
    jne 1f
    inc rsi
    inc rdi
    test al, al
    jnz .Lvd_equal
1:  ret

.include "lean4/edges-imports.inc"
.include "lean4/edges-direct.inc"

.Lvd_usage_help:
    cmp qword ptr [rsp], 2
    jne .Lvd_usage
    vp_emit .Lvd_help
.Lvd_complete:
    call .Lvp_flush
    xor edi, edi
    jmp .Lvd_exit
.Lvd_usage:
    lea rsi, [rip+.Lvd_help]
    jmp .Lvd_arg_error
.Lvd_bad_path:
    lea rsi, [rip+.Lvd_invalid_name]
    jmp .Lvd_arg_error
.Lvd_nospace:
    lea rsi, [rip+.Lvd_limit]
    jmp .Lvp_fatal
.Lvd_loop:
    lea rsi, [rip+.Lvd_cycle]
    jmp .Lvp_fatal
.Lvd_unknown:
    lea rsi, [rip+.Lvd_missing]
    jmp .Lvp_fatal
.Lvd_duplicate:
    lea rsi, [rip+.Lvd_conflict]
    jmp .Lvp_fatal
.Lvp_bad:
    lea rsi, [rip+.Lvd_bad]
    jmp .Lvp_fatal
.Lvp_file_error:
    lea rsi, [rip+.Lvd_open_error]
.Lvp_fatal:
    call .Lvd_stderr
    cmp byte ptr [rip+.Lvp_path], 0
    je .Lvd_err
    lea rsi, [rip+.Lvd_in]
    call .Lvd_stderr
    lea rsi, [rip+.Lvp_path]
    call .Lvd_stderr
    lea rsi, [rip+.Lvp_stop]
    jmp .Lvd_arg_error
.Lvp_write_error:
    lea rsi, [rip+.Lvd_write_error]
.Lvd_arg_error:
    call .Lvd_stderr
.Lvd_err:
    mov edi, 2
.Lvd_exit:
    mov eax, 60
    syscall
    ud2
.Lvd_stderr:
    xor edx, edx
1:  cmp byte ptr [rsi+rdx], 0
    je 2f
    inc edx
    jmp 1b
2:  mov edi, 2
    jmp catalog_write
.section .note.GNU-stack,"",@progbits
