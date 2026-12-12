# SPDX-License-Identifier: Apache-2.0
# Tiny persistent layout fixtures. Constructors used on the tested paths write
# one-node scratch results, all other unexpected runtime calls fail the test.
.intel_syntax noprefix
.section .data
.balign 8
.macro bvar name, idx
\name:
    .long 0
    .word 0
    .byte 1,0
    .quad 2*\idx+1, (\idx+1)<<44
.endm
bvar .Lx, 0
bvar .Ly, 1
bvar .Lz, 2
bvar .Lhigh, 8
.Lsort:
    .long 0
    .word 0
    .byte 1,3
    .quad 1,0
.Lbinder:
    .long 0
    .word 0
    .byte 3,6
    .quad 1, .Lsort, .Ly, 1<<44, 2
.Lid:
    .long 0
    .word 0
    .byte 3,6
    .quad 1, .Lsort, .Lx, 0, 1
.Llet:
    .long 0
    .word 0
    .byte 4,8
    .quad 1, .Lsort, .Lid, .Lx, 0, 0
.Lapp:
    .long 0
    .word 0
    .byte 2,5
    .quad .Lid, .Lhigh, 9<<44
.Larr:
    .quad 0, 3, 3, .Lhigh, .Lz, .Lx
.Lone:
    .quad 0, 1, 1, .Lhigh
.Lscratch:
    .space 64
.Llambda:
    .space 48
.text
.globl _start
_start:
    # Forward and reverse slices choose different terms from the same window.
    lea rdi, [rip+.Lx]
    mov esi, 3
    mov edx, 7
    lea rcx, [rip+.Larr]
    call lean_expr_instantiate_range
    lea rcx, [rip+.Lz]
    cmp rax, rcx
    jne .Lfail
    lea rdi, [rip+.Lx]
    mov esi, 3
    mov edx, 7
    lea rcx, [rip+.Larr]
    call l_Lean_Expr_instantiateRevRange___boxed
    lea rcx, [rip+.Lx]
    cmp rax, rcx
    jne .Lfail
    # A variable above all three slots shifts down from #8 to #5.
    lea rdi, [rip+.Lhigh]
    lea rsi, [rip+.Larr]
    call lean_expr_instantiate
    cmp qword ptr [rax+8], 11
    jne .Lfail
    # (fun _ => #1)[#2] must now contain #3, without capturing the binder.
    lea rdi, [rip+.Lbinder]
    lea rsi, [rip+.Lz]
    call lean_expr_instantiate1
    mov rcx, [rax+24]
    cmp qword ptr [rcx+8], 7
    jne .Lfail
    # Applying the identity function yields exactly the argument object.
    lea rdi, [rip+.Lapp]
    call l_Lean_Expr_headBeta
    lea rcx, [rip+.Lhigh]
    cmp rax, rcx
    jne .Lfail
    # A let-bound identity head becomes reducible with useZeta enabled.
    lea rdi, [rip+.Llet]
    lea rsi, [rip+.Lone]
    mov edx, 1
    xor ecx, ecx
    call l_Lean_Expr_betaRev
    lea rcx, [rip+.Lhigh]
    cmp rax, rcx
    jne .Lfail
    xor edi, edi
    jmp .Lexit
.globl lean_mk_array
lean_mk_array:
    cmp edi, 3
    jne .Lfail
    lea rax, [rip+.Lone]
    ret
.globl lean_expr_mk_bvar
lean_expr_mk_bvar:
    lea rax, [rip+.Lscratch]
    mov [rax+8], rdi
    ret
.globl lean_expr_mk_lambda
lean_expr_mk_lambda:
    lea rax, [rip+.Llambda]
    mov [rax+24], rdx
    ret
.macro unexpected routine
.globl \routine
\routine:
.endm
unexpected lean_copy_expand_array
unexpected lean_big_uint64_to_nat
unexpected lean_dec_ref_cold
unexpected lean_expr_mk_app
unexpected lean_expr_mk_forall
unexpected lean_expr_mk_let
unexpected lean_expr_mk_mdata
unexpected lean_expr_mk_proj
unexpected lean_inc_ref_cold
unexpected lean_internal_panic
unexpected lean_internal_panic_out_of_memory
unexpected lean_nat_big_add
unexpected lean_nat_big_sub
.Lfail:
    mov edi, 1
.Lexit:
    mov eax, 60
    syscall
.section .note.GNU-stack,"",@progbits
