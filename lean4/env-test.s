# SPDX-License-Identifier: Apache-2.0
# Freestanding checks for the borrowed, prevalidated asm_core_check_env ABI.
# Three distinct Expr.const keys deliberately have identical names and levels.
.intel_syntax noprefix
.equ D,     0
.equ V,     8
.equ F,    16
.equ FTY,  24
.equ C,    32
.equ U,    40
.equ PROP, 48
.equ APP,  56
.equ LAM,  64
.equ PI,   72
.equ OPEN, 80
.equ DEP,  88
.equ SLOTS,12
.bss
.balign 8
.Lslots: .skip SLOTS*8
.Lrefs:  .skip SLOTS*4
.text

.macro key slot
    mov edi,1
    mov esi,1
    call lean_expr_mk_const
    mov [r12+\slot],rax
.endm
.macro sort level
    mov edi,1
.rept \level
    call lean_level_mk_succ
    mov rdi,rax
.endr
    call lean_expr_mk_sort
.endm
.macro arrow slot
    sort 1
    mov r15,rax
    sort 1
    mov rdx,rax
    mov rsi,r15
    mov edi,1
    xor ecx,ecx
    call lean_expr_mk_forall
    mov [r12+\slot],rax
.endm
.macro check term,expected,count,answer,table=r12
    mov rdi,[r12+\term]
    mov rsi,[r12+\expected]
    mov rdx,\table
    mov rcx,\count
    call asm_core_check_env
    cmp eax,\answer
    jne .Lfail
.endm
.macro no_env
    mov rdi,[r12+C]
    call asm_core_infer
    test rax,rax
    jnz .Lfail
    mov rdi,[r12+C]
    mov rsi,[r12+U]
    call asm_core_check
    test eax,eax
    jnz .Lfail
.endm

.globl _start
_start:
    lea r12,[rip+.Lslots]
    lea rbp,[rip+.Lrefs]
    mov r13d,1000
.Lround:
    key D
    sort 2
    mov [r12+V],rax
    key F
    arrow FTY
    key C
    sort 1
    mov [r12+U],rax
    sort 0
    mov [r12+PROP],rax
    mov rdi,[r12+F]
    call lean_inc
    mov rdi,[r12+C]
    call lean_inc
    mov rdi,[r12+F]
    mov rsi,[r12+C]
    call lean_expr_mk_app
    mov [r12+APP],rax
    mov rdi,[r12+C]
    call lean_inc
    sort 1
    mov rsi,rax
    mov edi,1
    mov rdx,[r12+C]
    mov ecx,1
    call lean_expr_mk_lambda
    mov [r12+LAM],rax
    arrow PI
    mov edi,1
    call lean_expr_mk_bvar
    mov [r12+OPEN],rax
    mov rdi,rax
    call lean_inc
    sort 1
    mov edi,1
    mov rsi,rax
    mov rdx,[r12+OPEN]
    xor ecx,ecx
    call lean_expr_mk_forall
    mov [r12+DEP],rax

    xor r14d,r14d
.Lsnapshot:
    test r13b,1
    jz .Lsave
    mov rdi,[r12+r14*8]
    call lean_mark_mt
.Lsave:
    mov rax,[r12+r14*8]
    mov eax,[rax]
    mov [rbp+r14*4],eax
    inc r14d
    cmp r14d,SLOTS
    jb .Lsnapshot

    no_env
    check C,U,3,1
    check C,U,2,0
    check C,V,3,0
    check D,V,3,1
    check D,U,3,0
    check C,U,3,0,0
    check C,U,0,0
    check C,U,-1,0
    check C,U,1,0,-13
    check PROP,U,0,1,0
    check APP,U,3,1
    check APP,U,2,0
    check LAM,PI,3,1
    check LAM,PI,2,0
    # A loose type must not capture the local x and falsely validate
    # (fun (x : Type) => C) : (forall x : Type, x).
    mov r15,[r12+U]
    mov rax,[r12+OPEN]
    mov [r12+U],rax
    check C,V,3,0
    check LAM,PI,3,0
    check LAM,DEP,3,0
    mov [r12+U],r15
    no_env

    xor r14d,r14d
.Lcompare:
    mov rax,[r12+r14*8]
    mov eax,[rax]
    cmp eax,[rbp+r14*4]
    jne .Lfail
    inc r14d
    cmp r14d,SLOTS
    jb .Lcompare
.Lrelease:
    dec r14d
    mov rdi,[r12+r14*8]
    call lean_dec
    test r14d,r14d
    jnz .Lrelease
    call asm_live_objects
    test rax,rax
    jnz .Lfail
    dec r13d
    jnz .Lround
    xor edi,edi
    jmp .Lexit
.Lfail:
    mov edi,1
.Lexit:
    mov eax,60
    syscall
.section .note.GNU-stack,"",@progbits
