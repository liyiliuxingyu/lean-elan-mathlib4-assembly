# SPDX-License-Identifier: Apache-2.0
# Lean 4.39 transitive axiom sets and witness paths. SysV register convention
# between local routines. Windows API calls and Linux syscalls are isolated.
.intel_syntax noprefix
.equ MAX_ROWS, 2097152
.equ MAX_EDGES, 67108864
.equ MAX_LABELS, 134217728
.equ MAX_FILE, 24 + MAX_ROWS*16 + MAX_EDGES*4 + MAX_LABELS
.equ NAME_CAP, 4096
.equ BUFFER, 1048576
.equ DIGEST, 0
.equ MASKS, 1
.equ TABLE, 2
.equ FIND, 3
.equ SHOW, 4
.equ WITNESS, 5
.equ ROUTES, 6

.bss
.balign 16
out_text:   .skip BUFFER
digest:     .skip 32
key:        .skip NAME_CAP
query:      .skip NAME_CAP
flag:       .skip NAME_CAP
ax_ids:     .skip 128*4
saved_sp:   .skip 8
bytes:      .skip 8
records:    .skip 8
refs:       .skip 8
strings:    .skip 8
masks:      .skip 8
dfs_data:   .skip 8
frames:     .skip 8
active:     .skip 8
nodes:      .skip 4
total:      .skip 4
nax:        .skip 4
mode:       .skip 4
wanted:     .skip 4
found:      .skip 4
.ifdef WIN64
argc:       .skip 4
count:      .skip 4
.balign 8
argv:       .skip 8
wide:       .skip BUFFER*2
.data
.balign 8
out_base:   .quad out_text
.section .rdata,"dr"
.else
.section .rodata
.endif
hex:        .ascii "0123456789abcdef"
types:      .ascii "atdocirq"
opt_help:   .asciz "--help"
opt_digest: .asciz "--digest"
opt_masks:  .asciz "--masks"
opt_table:  .asciz "--table"
opt_find:   .asciz "--find"
opt_show:   .asciz "--show"
opt_path:   .asciz "--path"
opt_routes: .asciz "--routes"
head:       .asciz "id\tmodule\ttheorem\taxioms\n"
trace:      .asciz "step\tvertex\tkind\tdeclaration\n"
usage:
    .ascii "LeanAsm  |  axiom dependencies in a Lean 4.39 graph\n"
    .ascii "  lean-axioms --find TEXT FILE      search theorem or module names\n"
    .ascii "  lean-axioms --show ID FILE        print one theorem (0-based row ID)\n"
    .ascii "  lean-axioms --path ID AXIOM FILE  shortest direct-reference path\n"
    .ascii "  lean-axioms --routes AXIOM FILE   raw shortest next hops, all records\n"
    .ascii "  lean-axioms --table FILE          all theorem rows, UTF-8 TSV\n"
    .ascii "  lean-axioms --digest FILE         SHA-256 of all result masks\n"
    .ascii "  lean-axioms --masks FILE          raw little-endian 128-bit masks\n"
    .ascii "Empty axiom field means no reachable axiom. This is not a proof checker.\n"
    .ascii "Exit 0 success, 1 absent, 2 usage, 3 I/O, 4 invalid graph, 5 limit.\n"
.equ USAGE_LEN, .-usage
missing: .ascii "No matching theorem or dependency path.\n"
.equ MISSING_LEN, .-missing
error_io: .ascii "File or output error.\n"
.equ IO_LEN, .-error_io
invalid: .ascii "Malformed axiom graph.\n"
.equ INVALID_LEN, .-invalid
limit: .ascii "Axiom graph or resource limit exceeded.\n"
.equ LIMIT_LEN, .-limit

.text
.ifdef WIN64
.globl win_start
win_start:
    sub rsp, 72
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
    lea rbx, [rsp+8]
    mov ebp, [rsp]
.endif
    cld
    cmp ebp, 2
    jb .Lusage
    mov rsi, [rbx+8]
    lea rdi, [rip+flag]
    call .Largument
.macro option name, count, op, dest
    lea rsi, [rip+flag]
    lea rdi, [rip+\name]
    call .Lequal
    jne 1f
    cmp ebp, \count
    jne .Lusage
    mov dword ptr [rip+mode], \op
    jmp \dest
1:
.endm
    option opt_help, 2, 0, .Lhelp
    option opt_digest, 3, DIGEST, .Lload
    option opt_masks, 3, MASKS, .Lload
    option opt_table, 3, TABLE, .Lload
    option opt_find, 4, FIND, .Lquery
    option opt_show, 4, SHOW, .Lid
    option opt_path, 5, WITNESS, .Lid
    option opt_routes, 4, ROUTES, .Lquery
    jmp .Lusage
.Lid:
    mov rsi, [rbx+16]
    lea rdi, [rip+key]
    call .Largument
    lea rsi, [rip+key]
    xor edx, edx
1:  movzx eax, byte ptr [rsi]
    sub eax, '0'
    cmp eax, 9
    ja .Lusage
    imul edx, edx, 10
    add edx, eax
    cmp edx, MAX_ROWS
    jae .Lusage
    inc rsi
    cmp byte ptr [rsi], 0
    jne 1b
    mov [rip+wanted], edx
    cmp ebp, 4
    je .Lload
.Lquery:
    mov rsi, [rbx+rbp*8-16]
    lea rdi, [rip+query]
    call .Largument
.Lload:
    mov rsi, [rbx+rbp*8-8]
    call .Lread_graph
    call .Lvalidate
    call .Lcollect
    jmp .Lresults

# Compare two terminated strings. ZF means equal.
.Lequal:
    mov al, [rsi]
    cmp al, [rdi]
    jne 1f
    inc rdi
    inc rsi
    test al, al
    jnz .Lequal
1:  ret

.include "lean4/axioms-graph.inc"
.include "lean4/axioms-query.inc"
.include "lean4/axioms-routes.inc"
.include "lean4/axioms-io.inc"
.ifndef WIN64
.section .note.GNU-stack,"",@progbits
.endif
