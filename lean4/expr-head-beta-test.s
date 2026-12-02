# SPDX-License-Identifier: Apache-2.0
.intel_syntax noprefix
.data
.p2align 3
# Only the inspected slots are material to this standalone layout model.
.macro node label, tag, a=0, b=0, c=0, d=0
\label:
    .long 0; .word 0; .byte 4,\tag
    .quad \a, \b, \c, \d
.endm
node .Lvar,       0, 1
node .Lsort,      3, 1
node .Llambda,    6, 1, .Lsort, .Lvar
node .Lforall,    7, 1, .Lsort, .Llambda
node .Lproj,     11, 1, 1, .Llambda
node .LmetaLam,  10, 1, .Llambda
node .LletLam,    8, 1, .Lsort, .Lvar, .Llambda
node .LletVar,    8, 1, .Llambda, .Llambda, .Lvar
node .LletMeta,   8, 1, .Lsort, .Lvar, .LmetaLam
node .LmetaLet,  10, 1, .LletMeta
node .LlamArg,    5, .Lvar, .Llambda
node .LappLam,    5, .Llambda, .Lvar
node .LmetaApp,  10, 1, .LappLam
node .LappMeta,   5, .LmetaLam, .Lvar
node .LappMetaLet,5, .LmetaLet, .Llambda
node .LappApp,    5, .LappMetaLet, .Lvar
node .LappHidden, 5, .LmetaApp, .Llambda

.section .data.rel.ro
.p2align 3
# Bits 0,1 are isHeadBetaTargetFn for zeta false,true. Bits 2,3 are isHeadBetaTarget.
.Lcases:
    .quad .Lvar,0, .Lsort,0, .Llambda,3, .Lforall,0, .Lproj,0
    .quad .LmetaLam,3, .LletLam,2, .LletVar,0, .LletMeta,2, .LmetaLet,2
    .quad .LlamArg,0, .LappLam,12, .LmetaApp,0, .LappMeta,12
    .quad .LappMetaLet,8, .LappApp,8, .LappHidden,0
.Lcases_end:
.Lmode: .long 3,0,1,-2
.bss
.p2align 3
.Ldeep: .skip 4096*40
.Lreleased: .skip 8
.text
.globl _start
.type _start,@function
_start:
    lea r12, [rip+.Lcases]
.Lcase:
    mov r13, [r12]
    mov r14d, [r12+8]
    xor ebp, ebp
.Lmode_loop:
    lea rax, [rip+.Lmode]
    mov r15d, [rax+rbp*4]
    xor ebx, ebx
.Loperation:
    mov [r13],r15d
    mov qword ptr [rip+.Lreleased],0
    mov edi,ebx
    and edi,1
    mov rsi,r13
    cmp ebx,2
    jb .Lcall_fn
    xchg rdi,rsi
    call l_Lean_Expr_isHeadBetaTarget
    jmp .Lborrowed
.Lcall_fn:
    call l_Lean_Expr_isHeadBetaTargetFn
.Lborrowed:
    bt r14d,ebx
    setc dl
    cmp al,dl
    jne .Lfail
    cmp [r13],r15d
    jne .Lfail
    cmp qword ptr [rip+.Lreleased],0
    jne .Lfail
    mov edi,ebx
    and edi,1
    lea edi,[rdi+rdi+1]
    mov rsi,r13
    cmp ebx,2
    jb .Lcall_fn_box
    xchg rdi,rsi
    call l_Lean_Expr_isHeadBetaTarget___boxed
    jmp .Lowned
.Lcall_fn_box:
    call l_Lean_Expr_isHeadBetaTargetFn___boxed
.Lowned:
    bt r14d,ebx
    setc dl
    movzx edx,dl
    lea edx,[rdx+rdx+1]
    cmp rax,rdx
    jne .Lfail
    mov edx,r15d
    xor ecx,ecx
    cmp edx,1
    jg .Lshared
    test edx,edx
    jz .Lcount
    mov rcx,r13                   # Last and multithreaded owners use the runtime.
    jmp .Lcount
.Lshared:
    dec edx
.Lcount:
    cmp [rip+.Lreleased],rcx
    jne .Lfail
    cmp [r13],edx
    jne .Lfail
    inc ebx
    cmp ebx,4
    jb .Loperation
    inc ebp
    cmp ebp,4
    jb .Lmode_loop
    add r12,16
    lea rax,[rip+.Lcases_end]
    cmp r12,rax
    jb .Lcase

    # Build 2,048 alternating letE/mdata wrappers and 2,048 applications.
    lea rsi,[rip+.Llambda]
    lea rdx,[rip+.Ldeep]
    xor ecx,ecx
.Lwrap:
    mov byte ptr [rdx+7],10
    mov [rdx+16],rsi
    test ecx,1
    jz .Lnext
    mov byte ptr [rdx+7],8
    mov [rdx+32],rsi
.Lnext:
    mov rsi,rdx
    add rdx,40
    inc ecx
    cmp ecx,2048
    jb .Lwrap
.Lapplication:
    mov byte ptr [rdx+7],5
    mov [rdx+8],rsi
    mov rsi,rdx
    add rdx,40
    inc ecx
    cmp ecx,4096
    jb .Lapplication
    mov r13,rsi
    mov rdi,r13
    xor esi,esi
    call l_Lean_Expr_isHeadBetaTarget
    test al,al
    jnz .Lfail
    mov rdi,r13
    mov esi,1
    call l_Lean_Expr_isHeadBetaTarget
    cmp al,1
    jne .Lfail
    xor edi,edi
    jmp .Lexit
.Lfail:
    mov edi,1
.Lexit:
    mov eax,60
    syscall
.size _start,.-_start
.globl lean_dec_ref_cold
.type lean_dec_ref_cold,@function
lean_dec_ref_cold:
    cmp qword ptr [rip+.Lreleased],0
    jne .Lfail
    mov [rip+.Lreleased],rdi
    ret
.size lean_dec_ref_cold,.-lean_dec_ref_cold
.section .note.GNU-stack,"",@progbits
