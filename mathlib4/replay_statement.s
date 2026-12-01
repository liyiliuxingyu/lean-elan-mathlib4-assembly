# SPDX-License-Identifier: Apache-2.0
# Check the statement's sort independently of the proof and of ExprData.
# Context entries distinguish variables p : Prop from hypotheses h : p.
.intel_syntax noprefix
.include "olean_layout.inc"

.equ DEPTH_LIMIT, 128
.equ VISIT_LIMIT, 4096
.equ VISITS, DEPTH_LIMIT
.equ NAME_BUF, VISITS+8
.equ NAME_CAP, 1024
.equ FRAME, NAME_BUF+NAME_CAP

.text
.globl mathlib_replay_closed
.type mathlib_replay_closed,@function
# (parsed view, root file offset) -> 1 if a proposition in the closed fragment.
# Classify only with a finite expression depth, visit budget and binder stack.
# Unrecognized, oversized and malformed inputs all return 0.
mathlib_replay_closed:
    test rdi, rdi
    jz .Lzero
    add rsi, [rdi+VIEW_BASE]
    jc .Lzero
    push r12
    push r13
    push r14
    push r15
    sub rsp, FRAME                  # 8 mod 16; stack aligned for calls
    mov r12, rdi
    mov r13, rsp
    mov dword ptr [r13+VISITS], VISIT_LIMIT
    xor r14d, r14d                  # binders in scope
    mov r15d, DEPTH_LIMIT
    call .Lclassify
    cmp eax, 1                      # Sort 0 alone is a type, not a proposition
    sete al
    movzx eax, al
    add rsp, FRAME
    pop r15
    pop r14
    pop r13
    pop r12
    ret
.size mathlib_replay_closed,.-mathlib_replay_closed

# (rsi=serialized expression), return 0 unsupported, 1 proposition, 2 Sort 0.
# r12=view, r13=context and shared budget, r14=binder count, r15=depth left.
.Lclassify:
    test r15d, r15d
    jz .Lzero
    push rbx
    push rbp
    push r14
    dec r15d
    call .Lexpr
    test rax, rax
    jz .Ldone
    mov rbx, rax
    movzx eax, byte ptr [rbx+7]
    cmp eax, 7
    je .Lforall
    cmp eax, 5
    je .Lapplication
    cmp eax, 4
    je .Latom
    cmp eax, 3
    je .Lsort

    # Expr.bvar. For a logical variable index i, entry (depth-1-i)
    # must be a proposition variable, not a proof of another proposition.
    mov rax, [rbx+8]
    test al, 1
    jz .Lreject
    shr rax, 1
    cmp rax, r14
    jae .Lreject
    mov rcx, r14
    sub rcx, rax
    movzx eax, byte ptr [r13+rcx-1]
    jmp .Ldone
.Lsort:
    cmp qword ptr [rbx+8], 1        # Level.zero is lean_box(0)
    jne .Lreject
    mov eax, 2
    jmp .Ldone
.Lforall:
    cmp byte ptr [rbx+40], 3        # BinderInfo.default..instImplicit
    ja .Lreject
    cmp r14d, DEPTH_LIMIT
    jae .Lreject
    # The binder's display name is not used to resolve de Bruijn indices.
    # Still check that its serialized Name is structurally readable.
    mov rsi, [rbx+8]
    cmp rsi, 1
    je .Ldomain
    mov rdi, r12
    lea rdx, [r13+NAME_BUF]
    mov ecx, NAME_CAP
    call mathlib_olean_name_format
    test eax, eax
    js .Lreject
.Ldomain:
    mov rsi, [rbx+16]
    call .Lclassify
    test eax, eax
    jz .Ldone
    cmp eax, 2
    sete byte ptr [r13+r14]         # only a Sort 0 domain binds a proposition
    inc r14
    mov rsi, [rbx+24]
    call .Lclassify
    jmp .Lmust_be_prop
.Latom:
    mov rax, rbx
    call .Lconstant
    cmp eax, 1                      # True or False
    sete al
    movzx eax, al
    jmp .Ldone
.Lapplication:
    # Only ((And p) q), ((Or p) q), and ((Iff p) q) are propositions.
    mov rsi, [rbx+8]
    call .Lexpr
    test rax, rax
    jz .Ldone
    cmp byte ptr [rax+7], 5
    jne .Lreject
    mov rbp, [rax+16]               # p
    mov rsi, [rax+8]
    call .Lexpr
    test rax, rax
    jz .Ldone
    cmp byte ptr [rax+7], 4
    jne .Lreject
    call .Lconstant
    cmp eax, 2                      # binary connective
    jne .Lreject
    mov rsi, rbp
    call .Lclassify
    cmp eax, 1
    jne .Lreject
    mov rsi, [rbx+16]               # q
    call .Lclassify
.Lmust_be_prop:
    cmp eax, 1
    sete al
    movzx eax, al
    jmp .Ldone
.Lreject:
    xor eax, eax
.Ldone:
    inc r15d
    pop r14
    pop rbp
    pop rbx
    ret

# Recognize the single-component, monomorphic constants by their actual bytes.
# rax=checked Expr.const; return 1 atom, 2 binary connective, or 0.
.Lconstant:
    cmp qword ptr [rax+16], 1       # [] universe arguments
    jne .Lzero
    mov rsi, [rax+8]
    mov rdi, r12
    mov edx, 32
    sub rsp, 8
    call mathlib_olean_object
    add rsp, 8
    test rax, rax
    jz .Lzero
    cmp dword ptr [rax+4], 0x01020020   # Name.str, two fields, 32 bytes
    jne .Lzero
    cmp qword ptr [rax+8], 1        # anonymous prefix
    jne .Lzero
    mov rsi, [rax+16]
    mov rdi, r12
    mov edx, 32
    sub rsp, 8
    call mathlib_olean_object
    add rsp, 8
    test rax, rax
    jz .Lzero
    cmp word ptr [rax+6], 249 << 8  # LeanString
    jne .Lzero
    mov rcx, [rax+8]                # byte length including trailing NUL
    cmp rcx, 3
    jb .Lzero
    cmp rcx, 6
    ja .Lzero
    cmp rcx, [rax+16]               # exact compacted string capacity
    jne .Lzero
    lea rdx, [rcx-1]
    cmp rdx, [rax+24]               # ASCII character count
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
    mov eax, 2
    cmp ecx, 3
    je .Lor
    cmp dword ptr [r8], 0x00646e41  # "And" NUL
    je .Lreturn
    cmp dword ptr [r8], 0x00666649  # "Iff" NUL
    je .Lreturn
    jmp .Lzero
.Lor:
    cmp word ptr [r8], 0x724f       # "Or"
    je .Lreturn
    jmp .Lzero
.Ltrue:
    cmp dword ptr [r8], 0x65757254  # "True"
    sete al
    movzx eax, al
    ret
.Lfalse:
    cmp dword ptr [r8], 0x736c6146  # "Fals"
    jne .Lzero
    cmp byte ptr [r8+4], 'e'
    sete al
    movzx eax, al
    ret

# Validate tag, fixed serialized size, field count and full byte span together.
# Dispatch only sees one of the five constructors in this table.
.Lexpr:
    sub dword ptr [r13+VISITS], 1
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
    movzx edx, dx                   # expected object size
    jmp mathlib_olean_object
.Lzero:
    xor eax, eax
.Lreturn:
    ret

.section .rodata
.balign 4
.Lheaders: .long 0x00010018,0,0,0x03010018,0x04020020,0x05020020,0,0x07030030
.section .note.GNU-stack,"",@progbits
