# SPDX-License-Identifier: Apache-2.0
# Independent bounded classical propositional decision on Lean 4.19 statements.
.intel_syntax noprefix
.include "olean_layout.inc"

.equ PD_DEPTH, 128
.equ PD_VISIT_LIMIT, 4096
.equ PD_NODE_LIMIT, 2048
.equ PD_VAR_LIMIT, 12
.equ PD_EVAL_LIMIT, 1000000
.equ PD_COUNT, PD_DEPTH * 8
.equ PD_VISITS, PD_COUNT + 8
.equ PD_EVALS, PD_VISITS + 4
.equ PD_VARS, PD_EVALS + 4
.equ PD_ASSIGN, PD_VARS + 8
.equ PD_NAMES, PD_ASSIGN + 8
.equ PD_NAME_CAP, 1024
.equ PD_NODES, PD_NAMES + PD_NAME_CAP
.equ PD_NODE_BYTES, 24
.equ PC_ROOT, PD_NODES + PD_NODE_LIMIT * PD_NODE_BYTES
.equ PC_MODE, PC_ROOT + 4
.equ PC_BUF, PC_MODE + 4
.equ PC_USED, PC_BUF + 8
.equ PC_FAILED, PC_USED + 8
.equ PC_MASKS, PC_FAILED + 4
.equ PC_STORE, PC_MASKS + 2 * (PD_NODE_LIMIT+1)
.equ PD_FRAME, ((PC_STORE+15) & -16) + 8
.equ PC_CAPACITY, 1024 * 1024

.equ PD_TRUE, 1
.equ PD_FALSE, 2
.equ PD_VAR, 3
.equ PD_NOT, 4
.equ PD_AND, 5
.equ PD_OR, 6
.equ PD_IFF, 7
.equ PD_IMP, 8
.equ PD_ALL, 9

.text
.globl mathlib_decide_prop
.type mathlib_decide_prop,@function
# (parsed view*, type file offset) -> 1 tautology, 0 otherwise/unsupported.
# The entire grammar is validated before evaluation. No proof or ExprData is
# consulted. All state is per-call stack storage, bounded independently of file.
mathlib_decide_prop:
    xor edx, edx
    jmp .Ldecide_start
.size mathlib_decide_prop,.-mathlib_decide_prop

.globl mathlib_certify_prop
.type mathlib_certify_prop,@function
# Same input. Print a complete Lean declaration on success (1).
# No certificate returns 0; an output or mapping error returns -1.
mathlib_certify_prop:
    mov edx, 1
.Ldecide_start:
    test rdi, rdi
    jz .Lzero
    add rsi, [rdi+VIEW_BASE]
    jc .Lzero
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp, PD_FRAME
    mov r12, rdi
    mov r13, rsp
    mov [r13+PC_MODE], edx
    mov qword ptr [r13+PD_COUNT], 0
    mov dword ptr [r13+PD_VISITS], PD_VISIT_LIMIT
    mov dword ptr [r13+PD_EVALS], PD_EVAL_LIMIT
    mov qword ptr [r13+PD_VARS], 0
    mov qword ptr [r13+PD_ASSIGN], 0
    xor r14d, r14d                   # number of binders in the lexical context
    mov r15d, PD_DEPTH
    call .Lparse
    test eax, eax
    jz .Lfinish
    mov [r13+PC_ROOT], eax
    mov edi, eax
    call .Leval
    cmp eax, 1
    sete al
    movzx eax, al
    test eax, eax
    jz .Lfinish
    cmp dword ptr [r13+PC_MODE], 0
    je .Lfinish
    call .Lpc_certificate
.Lfinish:
    add rsp, PD_FRAME
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret
.size mathlib_certify_prop,.-mathlib_certify_prop

# Parse a serialized expression to a one-based Boolean node ID, or zero.
# r12=view, r13=workspace, r14=binders, r15=remaining depth.
.Lparse:
    test r15d, r15d
    jz .Lzero
    push rbx
    push rbp
    push r14
    sub rsp, 16
    dec r15d
    call .Lexpr
    test rax, rax
    jz .Lparse_done
    mov rbx, rax
    movzx eax, byte ptr [rbx+7]
    cmp eax, 7
    je .Lforall
    cmp eax, 5
    je .Lapplication
    cmp eax, 4
    je .Latom
    cmp eax, 0
    jne .Lreject                      # Sort 0 is allowed only as binder domain
    mov rax, [rbx+8]
    test al, 1                        # bounded de Bruijn index must be boxed Nat
    jz .Lreject
    shr rax, 1
    cmp rax, r14
    jae .Lreject
    mov rcx, r14
    sub rcx, rax
    mov rsi, [r13+rcx*8-8]
    test rsi, rsi
    js .Lreject                       # a proof hypothesis is not a proposition
    mov edi, PD_VAR
    xor edx, edx
    call .Lnode
    jmp .Lparse_done
.Latom:
    mov rax, rbx
    call .Lconstant
    cmp eax, PD_FALSE
    ja .Lreject                       # unapplied connectives are not formulas
    test eax, eax
    jz .Lreject
    mov edi, eax
    xor esi, esi
    xor edx, edx
    call .Lnode
    jmp .Lparse_done
.Lforall:
    cmp byte ptr [rbx+40], 3
    ja .Lreject
    cmp r14d, PD_DEPTH
    jae .Lreject
    mov rsi, [rbx+8]
    cmp rsi, 1
    je .Ldomain
    mov rax, rbx
    sub rax, [r12+VIEW_MAPPING]
    add rax, [r12+VIEW_BASE]
    cmp rsi, rax
    jae .Lreject
    mov rdi, r12
    lea rdx, [r13+PD_NAMES]
    mov ecx, PD_NAME_CAP
    call mathlib_olean_name_format
    test eax, eax
    js .Lreject
.Ldomain:
    mov rsi, [rbx+16]
    mov rdx, rbx
    call .Lprior_expr
    test rax, rax
    jz .Lreject
    cmp byte ptr [rax+7], 3
    jne .Limplication
    cmp qword ptr [rax+8], 1          # exactly Prop = Sort Level.zero
    jne .Lreject
    mov rax, [r13+PD_VARS]
    cmp eax, PD_VAR_LIMIT
    jae .Lreject
    mov [rsp], rax
    inc qword ptr [r13+PD_VARS]
    mov [r13+r14*8], rax
    inc r14
    mov rsi, [rbx+24]
    mov rdx, rbx
    call .Lparse_child
    test eax, eax
    jz .Lparse_done
    mov esi, eax
    mov rdx, [rsp]
    mov edi, PD_ALL
    call .Lnode
    jmp .Lparse_done
.Limplication:
    mov rsi, [rbx+16]
    mov rdx, rbx
    call .Lparse_child
    test eax, eax
    jz .Lparse_done
    mov [rsp], rax
    mov qword ptr [r13+r14*8], -1     # reject every formula use of this proof
    inc r14
    mov rsi, [rbx+24]
    mov rdx, rbx
    call .Lparse_child
    test eax, eax
    jz .Lparse_done
    mov edx, eax
    mov rsi, [rsp]
    mov edi, PD_IMP
    call .Lnode
    jmp .Lparse_done
.Lapplication:
    mov rsi, [rbx+8]
    mov rdx, rbx
    call .Lprior_expr
    test rax, rax
    jz .Lreject
    cmp byte ptr [rax+7], 4
    je .Lnegation
    cmp byte ptr [rax+7], 5
    jne .Lreject
    mov rbp, rax                     # inner app of a binary connective
    mov rsi, [rbp+8]
    mov rdx, rbp
    call .Lprior_expr
    test rax, rax
    jz .Lreject
    cmp byte ptr [rax+7], 4
    jne .Lreject
    call .Lconstant
    cmp eax, PD_AND
    jb .Lreject
    cmp eax, PD_IFF
    ja .Lreject
    mov [rsp+8], rax
    mov rsi, [rbp+16]
    mov rdx, rbp
    call .Lparse_child
    test eax, eax
    jz .Lparse_done
    mov [rsp], rax
    mov rsi, [rbx+16]
    mov rdx, rbx
    call .Lparse_child
    test eax, eax
    jz .Lparse_done
    mov edx, eax
    mov rsi, [rsp]
    mov rdi, [rsp+8]
    call .Lnode
    jmp .Lparse_done
.Lnegation:
    call .Lconstant
    cmp eax, PD_NOT
    jne .Lreject
    mov rsi, [rbx+16]
    mov rdx, rbx
    call .Lparse_child
    test eax, eax
    jz .Lparse_done
    mov esi, eax
    xor edx, edx
    mov edi, PD_NOT
    call .Lnode
    jmp .Lparse_done
.Lreject:
    xor eax, eax
.Lparse_done:
    inc r15d
    add rsp, 16
    pop r14
    pop rbp
    pop rbx
    ret

# Child expressions must precede their owning constructor in compacted images.
# rsi=serialized child, rdx=physical parent; preserve the lexical context.
.Lparse_child:
    mov rax, rdx
    sub rax, [r12+VIEW_MAPPING]
    add rax, [r12+VIEW_BASE]
    cmp rsi, rax
    jae .Lzero
    jmp .Lparse
.Lprior_expr:
    mov rax, rdx
    sub rax, [r12+VIEW_MAPPING]
    add rax, [r12+VIEW_BASE]
    cmp rsi, rax
    jae .Lzero
    jmp .Lexpr

# Validate the constructor size, tag, object count and complete byte span.
.Lexpr:
    sub dword ptr [r13+PD_VISITS], 1
    js .Lzero
    mov rdi, r12
    mov edx, 8
    sub rsp, 8
    call mathlib_olean_object
    add rsp, 8
    test rax, rax
    jz .Lzero
    movzx edx, byte ptr [rax+7]
    cmp edx, 7
    ja .Lzero
    lea rcx, [rip+.Lheaders]
    mov edx, [rcx+rdx*4]
    test edx, edx
    jz .Lzero
    cmp edx, [rax+4]
    jne .Lzero
    movzx edx, dx
    jmp mathlib_olean_object

# Monomorphic, one-component logical constants only. Return the Boolean opcode.
.Lconstant:
    cmp qword ptr [rax+16], 1
    jne .Lzero
    mov r9, rax
    sub r9, [r12+VIEW_MAPPING]
    add r9, [r12+VIEW_BASE]
    mov rsi, [rax+8]
    cmp rsi, r9
    jae .Lzero
    mov rdi, r12
    mov edx, 32
    sub rsp, 8
    call mathlib_olean_object
    add rsp, 8
    test rax, rax
    jz .Lzero
    cmp dword ptr [rax+4], 0x01020020
    jne .Lzero
    cmp qword ptr [rax+8], 1
    jne .Lzero
    mov r9, rax
    sub r9, [r12+VIEW_MAPPING]
    add r9, [r12+VIEW_BASE]
    mov rsi, [rax+16]
    cmp rsi, r9
    jae .Lzero
    mov rdi, r12
    mov edx, 32
    sub rsp, 8
    call mathlib_olean_object
    add rsp, 8
    test rax, rax
    jz .Lzero
    cmp word ptr [rax+6], 249 << 8
    jne .Lzero
    mov rcx, [rax+8]
    cmp rcx, 3
    jb .Lzero
    cmp rcx, 6
    ja .Lzero
    cmp rcx, [rax+16]
    jne .Lzero
    lea rdx, [rcx-1]
    cmp rdx, [rax+24]
    jne .Lzero
    lea r8, [rax+32]
    sub rax, [r12+VIEW_MAPPING]
    add rax, 32
    add rax, rcx
    jc .Lzero
    cmp rax, [r12+VIEW_SIZE]
    ja .Lzero
    cmp byte ptr [r8+rcx-1], 0
    jne .Lzero
    cmp ecx, 5
    je .Ltrue
    cmp ecx, 6
    je .Lfalse
    cmp ecx, 3
    je .Lor
    mov eax, PD_AND
    cmp dword ptr [r8], 0x00646e41
    je .Lreturn
    mov eax, PD_IFF
    cmp dword ptr [r8], 0x00666649
    je .Lreturn
    mov eax, PD_NOT
    cmp dword ptr [r8], 0x00746f4e
    je .Lreturn
    jmp .Lzero
.Ltrue:
    cmp dword ptr [r8], 0x65757254
    jne .Lzero
    mov eax, PD_TRUE
    ret
.Lfalse:
    cmp dword ptr [r8], 0x736c6146
    jne .Lzero
    cmp byte ptr [r8+4], 'e'
    jne .Lzero
    mov eax, PD_FALSE
    ret
.Lor:
    cmp word ptr [r8], 0x724f
    jne .Lzero
    mov eax, PD_OR
    ret

# Append a typed Boolean node. Children are already validated one-based IDs.
.Lnode:
    mov rax, [r13+PD_COUNT]
    cmp eax, PD_NODE_LIMIT
    jae .Lzero
    lea rcx, [rax+rax*2]
    lea rcx, [r13+rcx*8+PD_NODES]
    mov [rcx], rdi
    mov [rcx+8], rsi
    mov [rcx+16], rdx
    inc rax
    mov [r13+PD_COUNT], rax
    ret

# Exact Boolean evaluation of the fully validated AST. Return -1 on limits.
# Every Prop quantifier is evaluated at false and true, including nested ones.
.Leval:
    test r15d, r15d
    jz .Leval_limit
    sub dword ptr [r13+PD_EVALS], 1
    js .Leval_limit
    push rbx
    push rbp
    sub rsp, 24
    dec r15d
    dec edi
    lea rbx, [rdi+rdi*2]
    lea rbx, [r13+rbx*8+PD_NODES]
    mov eax, [rbx]
    cmp eax, PD_TRUE
    je .Leval_true
    cmp eax, PD_FALSE
    je .Leval_false
    cmp eax, PD_VAR
    je .Leval_var
    cmp eax, PD_ALL
    je .Leval_all
    mov rdi, [rbx+8]
    call .Leval
    test eax, eax
    js .Leval_done
    cmp qword ptr [rbx], PD_NOT
    je .Leval_not
    mov ebp, eax
    mov rdi, [rbx+16]
    call .Leval
    test eax, eax
    js .Leval_done
    cmp qword ptr [rbx], PD_AND
    je .Leval_and
    cmp qword ptr [rbx], PD_OR
    je .Leval_or
    cmp qword ptr [rbx], PD_IFF
    je .Leval_iff
    xor ebp, 1                       # implication = not antecedent or consequent
.Leval_or:
    or eax, ebp
    jmp .Leval_done
.Leval_and:
    and eax, ebp
    jmp .Leval_done
.Leval_iff:
    xor eax, ebp
.Leval_not:
    xor eax, 1
    jmp .Leval_done
.Leval_all:
    mov rax, [r13+PD_ASSIGN]
    mov [rsp], rax
    mov rcx, [rbx+16]
    btr rax, rcx
    mov [r13+PD_ASSIGN], rax
    mov rdi, [rbx+8]
    call .Leval
    test eax, eax
    js .Leval_restore
    mov ebp, eax
    mov rax, [r13+PD_ASSIGN]
    mov rcx, [rbx+16]
    bts rax, rcx
    mov [r13+PD_ASSIGN], rax
    mov rdi, [rbx+8]
    call .Leval
    test eax, eax
    js .Leval_restore
    and eax, ebp
.Leval_restore:
    mov rdx, [rsp]
    mov [r13+PD_ASSIGN], rdx
    jmp .Leval_done
.Leval_var:
    mov rcx, [rbx+8]
    mov rax, [r13+PD_ASSIGN]
    bt rax, rcx
    setc al
    movzx eax, al
    jmp .Leval_done
.Leval_true:
    mov eax, 1
    jmp .Leval_done
.Leval_false:
    xor eax, eax
.Leval_done:
    inc r15d
    add rsp, 24
    pop rbp
    pop rbx
    ret
.Leval_limit:
    mov eax, -1
    ret
.Lzero:
    xor eax, eax
.Lreturn:
    ret

.section .rodata
.balign 4
.Lheaders: .long 0x00010018,0,0,0x03010018,0x04020020,0x05020020,0,0x07030030
.include "prop_certificate.inc"
.section .note.GNU-stack,"",@progbits
