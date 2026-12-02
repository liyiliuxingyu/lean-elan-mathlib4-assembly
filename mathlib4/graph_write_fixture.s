# SPDX-License-Identifier: Apache-2.0
# Many completed rows followed by a >64KiB row or a malformed final node.
.intel_syntax noprefix
.include "olean_layout.inc"
.ifndef GRAPH_FAULT
.set GRAPH_FAULT, 0
.endif
.equ BASE, 0x53b000000000
.equ GRAPH_NODES, 6000
.equ LONG_NAME_BYTES, 70000
.section .rodata
.balign 8
.Limage: .zero 96
.macro header bytes, fields, tag
    .long 0
    .word \bytes
    .byte \fields,\tag
.endm
.macro ref label
    .quad BASE + \label - .Limage
.endm
.LtrueText:
    header 1,0,249
    .quad 5,5,4
    .asciz "True"
.zero 3
.LtrueName:
    header 32,2,1
    .quad 1
    ref .LtrueText
    .quad 0
.Ltype:
    header 32,2,4
    ref .LtrueName
    .quad 1,0
.LlongText:
    header 1,0,249
    .quad LONG_NAME_BYTES+1
    .if GRAPH_FAULT == 2
        .quad LONG_NAME_BYTES+9
    .else
        .quad LONG_NAME_BYTES+1
    .endif
    .quad LONG_NAME_BYTES
    .fill LONG_NAME_BYTES,1,'a'
    .byte 0
.zero 7
.LlongName:
    header 32,2,1
    .quad 1
    ref .LlongText
    .quad 0
.Lleaf:
    .if GRAPH_FAULT == 1
        header 32,2,99
    .else
        header 32,2,4
    .endif
    ref .LlongName
    .quad 1,0
.Lchain:
    header 32,2,5
    ref .Lleaf
    ref .Ltype
    .quad 0
.rept GRAPH_NODES-1
1:  header 32,2,5
    .quad BASE+1b-32-.Limage
    ref .Ltype
    .quad 0
.endr
.Lend:
.equ type_id,.Ltype-.Limage
.equ leaf_id,.Lleaf-.Limage
.equ proof_id,.Lend-.Limage-32
.balign 8
.Lview:
    .quad .Limage,.Lend-.Limage,BASE
    .zero VIEW_BYTES-24

.altmacro
# Values are macro arguments so their decimal form is assembled independently
# of the production decimal formatter and output buffer.
.macro rootRows tid,pid
    .ascii "type\t\tid\nproof\t\pid\nexpr\t\tid\tconst\tTrue\t0\n"
.endm
.macro appRow id,fn,arg
    .ascii "expr\t\id\tapp\t\fn\t\arg\n"
.endm
.macro expected section,with_leaf
    .pushsection \section,"a",@progbits
    rootRows %type_id,%proof_id
    .set row_i,GRAPH_NODES-1
    .rept GRAPH_NODES
        .set row_id,.Lchain-.Limage+row_i*32
        .if row_i
            .set row_fn,row_id-32
        .else
            .set row_fn,leaf_id
        .endif
        appRow %row_id,%row_fn,%type_id
        .set row_i,row_i-1
    .endr
    .if \with_leaf
        .ascii "expr\t"
        leafId %leaf_id
        .fill LONG_NAME_BYTES,1,'a'
        .ascii "\t0\n"
    .endif
    .popsection
.endm
.macro leafId id
    .ascii "\id\tconst\t"
.endm
expected .graph_write_prefix,0
expected .graph_write_expected,1
.noaltmacro

.text
.globl _start
.type _start,@function
_start:
    lea rdi,[rip+.Lview]
    mov esi,type_id
    mov edx,proof_id
    call mathlib_olean_dump_term
    mov edi,eax
    mov eax,60
    syscall
.size _start,.-_start
.section .note.GNU-stack,"",@progbits
