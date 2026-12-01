# SPDX-License-Identifier: Apache-2.0
# Isolated recognizer/ownership checks. Heap-Nat cases use the official oracle.
.intel_syntax noprefix
.macro node label, tag, fields:vararg
.balign 8
\label:
    .long 0
    .word 0
    .byte 2, \tag
    .quad \fields
    .quad 0
.endm
.section .data
node .Lname_a, 1, 1
node .Lname_equal_a, 1, 1
node .Lname_b, 1, 2
node .Lconst, 4, .Lname_a, 1
node .Lfvar, 1, .Lname_a
node .Lsort, 3, 1
node .Lapp1, 5, .Lconst, .Lsort
node .Lapp2, 5, .Lapp1, .Lsort
node .Lmetadata, 10, 1, .Lapp1
node .Lmiddle, 5, .Lmetadata, .Lsort
node .Louter, 10, 1, .Lapp2
node .Lapp_fvar, 5, .Lfvar, .Lsort
node .Lconst_b, 4, .Lname_b, 1

.section .data.rel.ro
.balign 8
.Lqueries: .quad .Lname_a, .Lname_equal_a, .Lname_b
# Root, matching symbolic name value, ordinary arity, metadata-skipping arity.
.Lcases:
    .quad .Lconst,    1,  0,  0
    .quad .Lfvar,     1, -1, -1
    .quad .Lsort,     0, -1, -1
    .quad .Lapp1,     1,  1,  1
    .quad .Lapp2,     1,  2,  2
    .quad .Lmiddle,   1, -1,  2
    .quad .Louter,    1, -1,  2
    .quad .Lapp_fvar, 0, -1, -1
    .quad .Lconst_b,  2,  0,  0
.Lcases_end:
.macro operation name
    .quad l_Lean_Expr_\name, l_Lean_Expr_\name\()___boxed
.endm
.Lops:
operation isConstOf
operation isFVarOf
operation isAppOf
operation isAppOfArity
operation isAppOfArity_x27

.section .rodata
.Lrc_modes: .long 10,0,1,-2
.bss
.balign 8
.Lroot: .skip 8
.Lquery: .skip 8
.Lcold_count: .skip 8

.text
.globl _start
.type _start, @function
_start:
    lea r12, [rip + .Lcases]
.Lcase:
    xor r13d, r13d
.Lquery_case:
    xor r14d, r14d
.Larity_case:
    xor r15d, r15d
.Lop:
    call .Lexpected
    mov ebx, eax
    test r15d, 1
    jz .Lresult_ready
    lea rbx, [rbx*2 + 1]
.Lresult_ready:
    xor ebp, ebp
.Lownership:
    lea rax, [rip + .Lqueries]
    mov rsi, [rax + r13*8]
    mov rdi, [r12]
    mov [rip + .Lroot], rdi
    mov [rip + .Lquery], rsi
    lea rax, [rip + .Lrc_modes]
    mov eax, [rax + rbp*4]
    mov [rdi], eax
    mov [rsi], eax
    mov qword ptr [rip + .Lcold_count], 0
    lea rdx, [r14*2 + 1]
    lea rax, [rip + .Lops]
    call [rax + r15*8]
    test r15d, 1
    jnz .Lfull_result
    movzx eax, al
.Lfull_result:
    cmp rax, rbx
    jne .Lfail

    lea rax, [rip + .Lrc_modes]
    mov ecx, [rax + rbp*4]
    xor edx, edx
    test r15d, 1
    jz .Lrc_expected
    cmp ecx, 1
    jg .Lshared
    test ecx, ecx
    jz .Lrc_expected
    mov edx, 2                         # Name then Expr take the cold path.
    jmp .Lrc_expected
.Lshared:
    dec ecx
.Lrc_expected:
    mov rdi, [rip + .Lroot]
    mov rsi, [rip + .Lquery]
    cmp [rdi], ecx
    jne .Lfail
    cmp [rsi], ecx
    jne .Lfail
    cmp [rip + .Lcold_count], rdx
    jne .Lfail
    inc ebp
    cmp ebp, 4
    jb .Lownership
    inc r15d
    cmp r15d, 10
    jb .Lop
    inc r14d
    cmp r14d, 5
    jb .Larity_case
    inc r13d
    cmp r13d, 3
    jb .Lquery_case
    add r12, 32
    lea rax, [rip + .Lcases_end]
    cmp r12, rax
    jb .Lcase
    xor edi, edi
    jmp .Lexit
.Lfail:
    mov edi, 1
.Lexit:
    mov eax, 60
    syscall
.size _start, . - _start

.Lexpected:
    mov ecx, r15d
    shr ecx, 1
    mov rdi, [r12]
    xor eax, eax
    cmp ecx, 2
    jae .Lapplication_expected
    mov dl, 4
    test ecx, ecx
    jz .Lleaf_tag
    mov dl, 1
.Lleaf_tag:
    cmp [rdi + 7], dl
    jne .Lexpected_done
    jmp .Lname_expected
.Lapplication_expected:
    mov rdx, [r12 + 16]
    cmp ecx, 4
    jne .Lselected_arity
    mov rdx, [r12 + 24]
.Lselected_arity:
    test rdx, rdx
    js .Lexpected_done
    cmp ecx, 2
    je .Lname_expected
    cmp rdx, r14
    jne .Lexpected_done
.Lname_expected:
    lea rdx, [rip + .Lqueries]
    mov rdx, [rdx + r13*8]
    mov rdx, [rdx + 8]
    cmp rdx, [r12 + 8]
    sete al
.Lexpected_done:
    ret

.globl lean_name_eq
.type lean_name_eq, @function
lean_name_eq:
    mov rax, rsp
    and eax, 15
    cmp eax, 8
    jne .Lfail
    mov rax, [rdi + 8]
    cmp rax, [rsi + 8]
    sete al
    movzx eax, al
    xor edi, edi
    xor esi, esi
    xor ecx, ecx
    xor edx, edx
    ret
.size lean_name_eq, . - lean_name_eq

.globl lean_dec_ref_cold
.type lean_dec_ref_cold, @function
lean_dec_ref_cold:
    mov rax, rsp
    and eax, 15
    cmp eax, 8
    jne .Lfail
    cmp qword ptr [rip + .Lcold_count], 0
    jne .Lsecond_release
    cmp rdi, [rip + .Lquery]
    jne .Lfail
    jmp .Lreleased
.Lsecond_release:
    cmp rdi, [rip + .Lroot]
    jne .Lfail
.Lreleased:
    inc qword ptr [rip + .Lcold_count]
    mov eax, 0xdeadbeef
    xor edi, edi
    xor esi, esi
    xor ecx, ecx
    xor edx, edx
    ret
.size lean_dec_ref_cold, . - lean_dec_ref_cold

.globl lean_nat_big_eq
.globl lean_nat_big_sub
lean_nat_big_eq:
lean_nat_big_sub:
    jmp .Lfail
.section .note.GNU-stack,"",@progbits
