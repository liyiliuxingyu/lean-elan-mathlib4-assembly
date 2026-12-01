# SPDX-License-Identifier: Apache-2.0
# Standalone shape-predicate and ownership checks, using synthetic valid layouts.
.intel_syntax noprefix
.equ N_OPS, 18
.section .data.rel.ro
.p2align 3
.Lops:
.macro operation name
    .quad l_Lean_Expr_\name, l_Lean_Expr_\name\()___boxed
.endm
operation isSort
operation isType
operation isType0
operation isProp
operation isBVar
operation isMVar
operation isFVar
operation isApp
operation isProj
operation isConst
operation isForall
operation isLambda
operation isBinding
operation isLet
operation isMData
operation isLit
operation isRawNatLit
operation isStringLit
.Llevels:
    .quad 1, .Lsucc_zero, .Lsucc_succ_zero, .Lparam, .Lmax, .Lmvar
.Lsucc_zero:      .long 0; .word 0; .byte 1,1; .quad 1; .quad 0
.Lsucc_succ_zero: .long 0; .word 0; .byte 1,1; .quad .Lsucc_zero; .quad 0
.Lparam:          .long 0; .word 0; .byte 1,4; .quad 1; .quad 0
.Lmax:            .long 0; .word 0; .byte 2,2; .quad 1,1; .quad 0
.Lmvar:           .long 0; .word 0; .byte 1,5; .quad 1; .quad 0
.Lnat:            .long 0; .word 0; .byte 1,0; .quad 1
.Lstring:         .long 0; .word 0; .byte 1,1; .quad 1
.section .rodata
.Ltag_by_op: .byte 3,255,255,255,0,2,1,5,11,4,7,6,254,8,10,9,253,253
.Lrc_modes: .long 10,0,1,-2
.bss
.p2align 3
.Lobject: .skip 64
.Lcold_count: .skip 8
.Lmode: .skip 8

.text
.globl _start
.type _start, @function
_start:
    lea r12, [rip + .Lobject]
    xor r13d, r13d                         # Expr tag
.Ltag:
    mov [r12 + 7], r13b
    xor r14d, r14d                         # universe or literal variation
.Lvariation:
    lea rax, [rip + .Llevels]
    mov rax, [rax + r14*8]
    cmp r13d, 9
    jne .Lchild_ready
    lea rax, [rip + .Lnat]
    test r14d, 1
    jz .Lchild_ready
    lea rax, [rip + .Lstring]
.Lchild_ready:
    mov [r12 + 8], rax
    xor ebp, ebp
.Loperation:
    call .Lexpected
    mov ebx, eax
    mov qword ptr [rip + .Lmode], 0
.Lmode_loop:
    lea rax, [rip + .Lrc_modes]
    mov rcx, [rip + .Lmode]
    mov r15d, [rax + rcx*4]
    mov [r12], r15d
    mov qword ptr [rip + .Lcold_count], 0
    mov rax, rbp
    shl rax, 4
    lea rdx, [rip + .Lops]
    mov rdi, r12
    call [rdx + rax]
    movzx eax, al
    cmp eax, ebx
    jne .Lfail
    cmp [r12], r15d                         # borrowed function leaves RC intact
    jne .Lfail
    cmp qword ptr [rip + .Lcold_count], 0
    jne .Lfail

    mov rax, rbp
    shl rax, 4
    lea rdx, [rip + .Lops]
    mov rdi, r12
    call [rdx + rax + 8]
    lea rdx, [rbx*2 + 1]
    cmp rax, rdx
    jne .Lfail
    cmp r15d, 1
    jg .Lshared_rc
    test r15d, r15d
    jz .Lstatic_rc
    cmp qword ptr [rip + .Lcold_count], 1
    jne .Lfail
    jmp .Lnext_mode
.Lshared_rc:
    dec r15d
.Lstatic_rc:
    cmp [r12], r15d
    jne .Lfail
    cmp qword ptr [rip + .Lcold_count], 0
    jne .Lfail
.Lnext_mode:
    inc qword ptr [rip + .Lmode]
    cmp qword ptr [rip + .Lmode], 4
    jb .Lmode_loop
    inc ebp
    cmp ebp, N_OPS
    jb .Loperation
    inc r14d
    cmp r14d, 6
    jb .Lvariation
    inc r13d
    cmp r13d, 12
    jb .Ltag
    xor edi, edi
    jmp .Lexit
.Lfail:
    mov edi, 1
.Lexit:
    mov eax, 60
    syscall
.size _start, . - _start

# Compute truth from the documented constructor cases independently of the calls.
.Lexpected:
    xor eax, eax
    lea rdx, [rip + .Ltag_by_op]
    movzx edx, byte ptr [rdx + rbp]
    cmp edx, 12
    jae .Lspecial
    cmp r13d, edx
    sete al
    ret
.Lspecial:
    cmp ebp, 12
    je .Lbinding
    cmp ebp, 16
    jae .Lliteral
    cmp r13d, 3
    jne .Lexpected_done
    cmp ebp, 1
    je .Ltype
    cmp ebp, 2
    je .Ltype0
    test r14d, r14d
    sete al
    ret
.Ltype:
    cmp r14d, 1
    je .Ltrue
    cmp r14d, 2
    sete al
    ret
.Ltype0:
    cmp r14d, 1
    sete al
    ret
.Lbinding:
    cmp r13d, 6
    je .Ltrue
    cmp r13d, 7
    sete al
    ret
.Lliteral:
    cmp r13d, 9
    jne .Lexpected_done
    mov eax, r14d
    xor eax, ebp
    xor eax, 1
    and eax, 1
    ret
.Ltrue:
    mov eax, 1
.Lexpected_done:
    ret

.globl lean_dec_ref_cold
.type lean_dec_ref_cold, @function
lean_dec_ref_cold:
    cmp rdi, r12
    jne .Lfail
    mov rax, rsp
    and eax, 15
    cmp eax, 8
    jne .Lfail
    inc qword ptr [rip + .Lcold_count]
    mov eax, 0xdeadbeef
    xor ecx, ecx
    xor edx, edx
    xor edi, edi
    xor esi, esi
    ret
.size lean_dec_ref_cold, . - lean_dec_ref_cold
.section .note.GNU-stack,"",@progbits
