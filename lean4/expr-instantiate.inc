# SPDX-License-Identifier: Apache-2.0
# Borrowed arguments. The pointer to the selected substitution window remains
# live for the whole walk. Ascending slots target #0,#1,... unless reversed.
.section .rodata
.Lrange_error: .asciz "invalid range for Expr.instantiateRange"
.Lreverse_error: .asciz "invalid range for Expr.instantiateRevRange"
.text
.globl lean_expr_instantiate1
.type lean_expr_instantiate1,@function
lean_expr_instantiate1:
    .cfi_startproc
    push rsi                          # single-slot window, no Lean array allocation
    .cfi_adjust_cfa_offset 8
    mov r8, rsp
    mov edx, 1
    mov ecx, INSTANTIATE
    xor esi, esi
    call .Lwalk
    add rsp, 8
    .cfi_adjust_cfa_offset -8
    ret
    .cfi_endproc
.size lean_expr_instantiate1,.-lean_expr_instantiate1

# Internal borrowed window for a field open over two parameters. RSI
# replaces loose #0 and RDX replaces #1, including under nested binders.
.globl asm_expr_instantiate_pair
.type asm_expr_instantiate_pair,@function
asm_expr_instantiate_pair:
    .cfi_startproc
    sub rsp,24
    .cfi_adjust_cfa_offset 24
    mov [rsp],rsi
    mov [rsp+8],rdx
    mov r8,rsp
    mov edx,2
    mov ecx,INSTANTIATE
    xor esi,esi
    call .Lwalk
    add rsp,24
    .cfi_adjust_cfa_offset -24
    ret
    .cfi_endproc
.size asm_expr_instantiate_pair,.-asm_expr_instantiate_pair

# Three borrowed replacements under all binders. RSI, RDX and RCX
# substitute loose #0, #1 and #2 in one capture-avoiding traversal.
.globl asm_expr_instantiate_triple
.type asm_expr_instantiate_triple,@function
asm_expr_instantiate_triple:
    .cfi_startproc
    sub rsp,24
    .cfi_adjust_cfa_offset 24
    mov [rsp],rsi
    mov [rsp+8],rdx
    mov [rsp+16],rcx
    mov r8,rsp
    mov edx,3
    mov ecx,INSTANTIATE
    xor esi,esi
    call .Lwalk
    add rsp,24
    .cfi_adjust_cfa_offset -24
    ret
    .cfi_endproc
.size asm_expr_instantiate_triple,.-asm_expr_instantiate_triple

.macro instantiate_array entry, operation
.globl \entry
.type \entry,@function
\entry:
    mov edx, \operation
    mov r8, rsi
    mov rsi, [rsi+8]
    lea r8, [r8+24]
    jmp .Lwindow
.size \entry,.-\entry
.endm
instantiate_array lean_expr_instantiate, INSTANTIATE
instantiate_array lean_expr_instantiate_rev, REVERSE

.macro instantiate_range entry, operation, message
.globl \entry
.type \entry,@function
\entry:
    mov rax, rsi
    and rax, rdx
    test al, 1                        # both bounds must be immediate Nat values
    jz .Linvalid_\@
    shr rsi, 1
    shr rdx, 1
    cmp rsi, rdx
    ja .Linvalid_\@
    cmp rdx, [rcx+8]
    ja .Linvalid_\@
    lea r8, [rcx+rsi*8+24]
    sub rdx, rsi
    mov rsi, rdx
    mov edx, \operation
    jmp .Lwindow
.Linvalid_\@:
    lea rdi, [rip+\message]
    jmp lean_internal_panic@PLT
.size \entry,.-\entry
.endm
instantiate_range lean_expr_instantiate_range, INSTANTIATE, .Lrange_error
instantiate_range lean_expr_instantiate_rev_range, REVERSE, .Lreverse_error

.Lwindow:
    # The v4.19 reverse API still visits open terms for an empty window.
    # Preserve that distinction for object identity and heartbeat accounting.
    cmp edx, REVERSE
    je .Lstart_substitution
    test rsi, rsi
    jz .Lretain
.Lstart_substitution:
    mov ecx, edx
    mov rdx, rsi
    xor esi, esi
    jmp .Lwalk

.macro instantiate_boxed name, native, range=0
.globl l_Lean_Expr_\name\()___boxed
.type l_Lean_Expr_\name\()___boxed,@function
l_Lean_Expr_\name\()___boxed:
    .cfi_startproc
    sub rsp, 40
    .cfi_adjust_cfa_offset 40
    mov [rsp], rdi
    mov [rsp+8], rsi
.if \range
    mov [rsp+16], rdx
    mov [rsp+24], rcx
.endif
    call \native
    mov [rsp+32], rax
.if \range
    mov rdi, [rsp+24]
    call .Ldrop
    # Both Nat arguments are immediate on every non-panicking return.
.else
    mov rdi, [rsp+8]
    call .Ldrop
.endif
    mov rdi, [rsp]
    call .Ldrop
    mov rax, [rsp+32]
    add rsp, 40
    .cfi_adjust_cfa_offset -40
    ret
    .cfi_endproc
.size l_Lean_Expr_\name\()___boxed,.-l_Lean_Expr_\name\()___boxed
.endm
instantiate_boxed instantiate1, lean_expr_instantiate1
instantiate_boxed instantiate, lean_expr_instantiate
instantiate_boxed instantiateRev, lean_expr_instantiate_rev
instantiate_boxed instantiateRange, lean_expr_instantiate_range, 1
instantiate_boxed instantiateRevRange, lean_expr_instantiate_rev_range, 1
