# SPDX-License-Identifier: Apache-2.0
# Check the statement's sort independently of the proof and of ExprData.
# Forall domains, local applications and equality universes are checked explicitly.
.intel_syntax noprefix
.include "olean_layout.inc"

.equ DEPTH_LIMIT, 128
.equ VISIT_LIMIT, 4096
# Each byte in a simple type code denotes Prop (1) or a bound carrier
# (2 + its absolute binder slot). The lowest byte is the next argument,
# making A → B and A → B → Prop distinct from the result alone.
.equ PROP, 1
.equ CARRIER, -1
.equ TYPES, 0
.equ LEVELS, 4*DEPTH_LIMIT
.equ VISITS, LEVELS+4*DEPTH_LIMIT
.equ PARAM_COUNT, VISITS+4
.equ PARAMS, PARAM_COUNT+4
.equ PARAM_LIMIT, 16
.equ PARAM_WIDTH, 64
.equ PARAM_TEXT, PARAMS+8*PARAM_LIMIT
.equ NAME_BUF, PARAM_TEXT+PARAM_WIDTH*PARAM_LIMIT
.equ NAME_CAP, 1024
.equ FRAME, NAME_BUF+NAME_CAP

.text
.globl mathlib_replay_closed
.type mathlib_replay_closed,@function
# (parsed view, root file offset) -> 1 if a proposition in the closed fragment.
# Classify only with a finite expression depth, visit budget and binder stack.
# Unrecognized, oversized and malformed inputs all return 0.
mathlib_replay_closed:
    xor edx, edx
    jmp .Lclosed
.size mathlib_replay_closed,.-mathlib_replay_closed
.globl mathlib_replay_closed_decl
.type mathlib_replay_closed_decl,@function
# (view, type file offset, owning ConstantInfo file offset) -> 0 or 1.
mathlib_replay_closed_decl:
    test rdx, rdx
    jz .Lzero
.Lclosed:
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
    mov dword ptr [r13+PARAM_COUNT], 0
    mov dword ptr [r13+VISITS], VISIT_LIMIT
    test rdx, rdx                   # legacy API has no declaration universe binders
    jz .Lroot
    push rsi                        # preserve root and check its owning TheoremVal
    sub rsp, 8
    call .Lread_params
    add rsp, 8
    pop rsi
    test eax, eax
    jz .Lfinish
.Lroot:
    xor r14d, r14d                  # binders in scope
    mov r15d, DEPTH_LIMIT
    call .Lclassify
    cmp eax, 1                      # Sort 0 alone is a type, not a proposition
    sete al
    movzx eax, al
.Lfinish:
    add rsp, FRAME
    pop r15
    pop r14
    pop r13
    pop r12
    ret
.size mathlib_replay_closed_decl,.-mathlib_replay_closed_decl

# (rsi=serialized expression), return 0 unsupported, 1 proposition, 2 Sort 0, 3 other supported Sort.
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
    cmp dword ptr [r13+TYPES+rcx*4-4], PROP
    sete al
    movzx eax, al
    jmp .Ldone
.Lsort:
    mov rsi, [rbx+8]
    call .Llevel
    test eax, eax
    jz .Ldone
    mov edx, eax                    # universe of a bound carrier
    cmp eax, 1
    setne al
    movzx eax, al
    add eax, 2
    jmp .Ldone
.Lforall:
    call .Lbinder_name
    test eax, eax
    jz .Ldone
    mov rsi, [rbx+16]
    call .Lclassify
    cmp eax, 3
    je .Lbind_carrier
    test eax, eax
    jnz .Lbind_logical
    mov rsi, [rbx+16]
    call .Lsimple_type              # e.g. x : A, f : A → B, p : A → Prop
    test eax, eax
    jz .Ldone
    jmp .Lbind
.Lbind_logical:
    dec eax                         # proof -> 0, proposition variable -> PROP
    jmp .Lbind
.Lbind_carrier:
    mov [r13+LEVELS+r14*4], edx
    mov eax, CARRIER
.Lbind:
    mov [r13+TYPES+r14*4], eax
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
    # First try a local function whose result is Prop.
    mov rsi, [rbx+8]
    call .Llocal
    test eax, eax
    jnz .Llocal_predicate
    mov rsi, [rbx+8]
    call .Lexpr
    test rax, rax
    jz .Ldone
    cmp byte ptr [rax+7], 5
    jne .Lreject
    mov rbp, [rax+16]               # second-last argument
    mov rsi, [rax+8]
    call .Lexpr
    test rax, rax
    jz .Ldone
    cmp byte ptr [rax+7], 5
    je .Lequality
    cmp byte ptr [rax+7], 4
    jne .Lreject
    call .Lconstant
    cmp eax, 2                      # And, Or, Iff
    jne .Lreject
    mov rsi, rbp
    call .Lclassify
    cmp eax, 1
    jne .Lreject
    mov rsi, [rbx+16]
    call .Lclassify
    jmp .Lmust_be_prop
.Llocal_predicate:
    mov ecx, eax
    shr ecx, 8
    cmp ecx, PROP
    jne .Lreject
    movzx edx, al
    mov rsi, [rbx+16]
    call .Lmatches
    jmp .Ldone
.Lequality:
    # Eq.{u} A lhs rhs requires A : Sort u and both terms of type A.
    push qword ptr [rax+16]         # carrier
    sub rsp, 8
    mov rsi, [rax+8]
    call .Lexpr
    test rax, rax
    jz .Leq_fail
    cmp byte ptr [rax+7], 4
    jne .Leq_fail
    mov [rsp], rax
    call .Lshort_name
    cmp eax, 3                      # exact, unqualified Eq
    jne .Leq_fail
    mov rax, [rsp]
    mov rsi, [rax+16]
    mov rdi, r12
    mov edx, 24
    call mathlib_olean_object
    test rax, rax
    jz .Leq_fail
    cmp dword ptr [rax+4], 0x01020018
    jne .Leq_fail
    cmp qword ptr [rax+16], 1       # exactly one universe
    jne .Leq_fail
    mov rsi, [rax+8]
    call .Llevel
    test eax, eax
    jz .Leq_fail
    mov [rsp], eax
    mov rsi, [rsp+8]
    call .Lsimple_type
    test eax, eax
    jz .Leq_fail
    cmp eax, DEPTH_LIMIT+1          # equality on functions is outside this grammar
    ja .Leq_fail
    mov edx, 2                      # Prop : Sort 1 (encoded universe 2)
    cmp eax, PROP
    je .Leq_level
    mov edx, [r13+LEVELS+rax*4-8]   # level declared at the carrier binder
.Leq_level:
    cmp edx, [rsp]
    jne .Leq_fail
    mov [rsp], eax
    mov edx, eax
    mov rsi, rbp
    call .Lmatches
    test eax, eax
    jz .Leq_fail
    mov edx, [rsp]
    mov rsi, [rbx+16]
    call .Lmatches
    add rsp, 16
    jmp .Ldone
.Leq_fail:
    add rsp, 16
    jmp .Lreject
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

# Validate a forall binder's name and binder metadata. RBX is the checked Expr.
.Lbinder_name:
    cmp byte ptr [rbx+40], 3
    ja .Lzero
    cmp r14d, DEPTH_LIMIT
    jae .Lzero
    mov rsi, [rbx+8]
    mov eax, 1
    cmp rsi, rax
    je .Lreturn
    mov rdi, r12
    lea rdx, [r13+NAME_BUF]
    mov ecx, NAME_CAP
    sub rsp, 8
    call mathlib_olean_name_format
    add rsp, 8
    test eax, eax
    setns al
    movzx eax, al
    ret

# Simple type expression: Prop, a bound carrier, or a nondependent arrow
# between simple types. Only base types can be argument domains. The current
# arrow binder counts when resolving de Bruijn indices in its codomain.
.Lsimple_type:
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
    cmp byte ptr [rax+7], 3
    je .Lsimple_prop
    cmp byte ptr [rax+7], 7
    je .Larrow
    cmp byte ptr [rax+7], 0
    jne .Lreject
    call .Lslot
    test eax, eax
    jz .Ldone
    cmp dword ptr [r13+TYPES+rax*4-4], CARRIER
    jne .Lreject
    inc eax                         # carrier ID = zero-based slot + 2
    jmp .Ldone
.Lsimple_prop:
    cmp qword ptr [rbx+8], 1
    sete al
    movzx eax, al
    jmp .Ldone
.Larrow:
    call .Lbinder_name
    test eax, eax
    jz .Ldone
    mov rsi, [rbx+16]
    call .Lsimple_type
    test eax, eax
    jz .Ldone
    cmp eax, 255
    ja .Lreject                     # higher-order arguments are outside the fragment
    mov ebp, eax
    mov dword ptr [r13+TYPES+r14*4], 0
    inc r14d
    mov rsi, [rbx+24]
    call .Lsimple_type
    test eax, eax
    jz .Ldone
    cmp eax, 0xffffff
    ja .Lreject
    shl eax, 8
    or eax, ebp
    jmp .Ldone

# Infer the type of a term headed by a local variable. Each application
# consumes one simple argument. Carrier declarations and proof binders have
# no simple term type and cannot be used as data or as predicates.
.Llocal:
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
    cmp byte ptr [rax+7], 5
    je .Lapply_local
    cmp byte ptr [rax+7], 0
    jne .Lreject
    call .Lslot
    test eax, eax
    jz .Ldone
    mov eax, [r13+TYPES+rax*4-4]
    cmp eax, CARRIER
    je .Lreject
    jmp .Ldone
.Lapply_local:
    mov rsi, [rbx+8]
    call .Llocal
    movzx edx, al
    shr eax, 8
    jz .Ldone
    mov ebp, eax
    mov rsi, [rbx+16]
    call .Lmatches
    test eax, eax
    jz .Ldone
    mov eax, ebp
    jmp .Ldone
.Lmatches:
    cmp edx, PROP
    jne .Lmatch_local
    sub rsp, 8
    call .Lclassify
    add rsp, 8
    cmp eax, 1
    sete al
    movzx eax, al
    ret
.Lmatch_local:
    push rdx
    call .Llocal
    pop rdx
    cmp eax, edx
    sete al
    movzx eax, al
    ret

# RAX points to a checked Expr.bvar. Return one plus the absolute binder slot.
.Lslot:
    mov rax, [rax+8]
    test al, 1
    jz .Lzero
    shr rax, 1
    cmp rax, r14
    jae .Lzero
    mov ecx, r14d
    sub ecx, eax
    mov eax, ecx
    ret

# Normalize a bounded chain of successors over 0 or a declared universe
# parameter. Canonical codes retain both the parameter identity and exact
# successor count. Level metavariables, max, imax and cycles are rejected.
.Llevel:
    push rbx
    mov ebx, 1
.Llevel_next:
    cmp rsi, 1
    je .Llevel_value
    mov rdi, r12
    mov edx, 24
    call mathlib_olean_object
    test rax, rax
    jz .Llevel_return
    mov rsi, [rax+8]
    cmp dword ptr [rax+4], 0x04010018
    je .Llevel_param
    cmp dword ptr [rax+4], 0x01010018
    jne .Llevel_invalid
    inc ebx
    cmp ebx, 32
    jbe .Llevel_next
.Llevel_invalid:
    xor eax, eax
    jmp .Llevel_return
.Llevel_param:
    xor ecx, ecx
.Llevel_find:
    cmp ecx, [r13+PARAM_COUNT]
    jae .Llevel_invalid
    cmp rsi, [r13+PARAMS+rcx*8]
    je .Llevel_bound
    inc ecx
    jmp .Llevel_find
.Llevel_bound:
    inc ecx
    shl ecx, 8
    or ebx, ecx
.Llevel_value:
    mov eax, ebx
.Llevel_return:
    pop rbx
    ret

# Read the actual ConstantInfo.thmInfo → TheoremVal → ConstantVal associated
# with this result. Check root ownership, bounded list shape, distinct readable
# parameter names, and store the exact serialized Names admitted by Level.param.
# rdx = ConstantInfo offset, rsi = serialized root pointer.
.Lread_params:
    push rbx
    push rbp
    push r14
    mov rbp, rsi
    mov rsi, rdx
    add rsi, [r12+VIEW_BASE]
    jc .Lparams_bad
    mov rdi, r12
    mov edx, 16
    call mathlib_olean_object
    test rax, rax
    jz .Lparams_end
    cmp dword ptr [rax+4], 0x02010010
    jne .Lparams_bad
    mov rsi, [rax+8]
    mov edx, 32
    call mathlib_olean_object
    test rax, rax
    jz .Lparams_end
    cmp dword ptr [rax+4], 0x00030020
    jne .Lparams_bad
    mov rsi, [rax+8]
    mov edx, 32
    call mathlib_olean_object
    test rax, rax
    jz .Lparams_end
    cmp dword ptr [rax+4], 0x00030020
    jne .Lparams_bad
    cmp rbp, [rax+24]
    jne .Lparams_bad
    mov rsi, [rax+16]
    xor ebx, ebx
.Lparams_cons:
    cmp rsi, 1
    je .Lparams_ok
    cmp ebx, PARAM_LIMIT
    jae .Lparams_bad
    mov rdi, r12
    mov edx, 24
    call mathlib_olean_object
    test rax, rax
    jz .Lparams_end
    cmp dword ptr [rax+4], 0x01020018
    jne .Lparams_bad
    mov rbp, [rax+16]
    mov rsi, [rax+8]
    cmp rsi, 1
    je .Lparams_bad
    mov [r13+PARAMS+rbx*8], rsi
    mov r14d, ebx
    shl r14d, 6
    lea r14, [r13+PARAM_TEXT+r14]
    mov rdi, r12
    mov rdx, r14
    mov ecx, PARAM_WIDTH
    call mathlib_olean_name_format
    test eax, eax
    js .Lparams_bad
    lea r8d, [eax+1]
    lea r9, [r13+PARAM_TEXT]
.Lparams_distinct:
    cmp r9, r14
    je .Lparams_save
    mov rdi, r9
    mov rsi, r14
    mov ecx, r8d
    repe cmpsb
    je .Lparams_bad
    add r9, PARAM_WIDTH
    jmp .Lparams_distinct
.Lparams_save:
    inc ebx
    mov rsi, rbp
    jmp .Lparams_cons
.Lparams_ok:
    mov [r13+PARAM_COUNT], ebx
    mov eax, 1
    jmp .Lparams_end
.Lparams_bad:
    xor eax, eax
.Lparams_end:
    pop r14
    pop rbp
    pop rbx
    ret

# Recognize the single-component, monomorphic constants by their actual bytes.
# rax=checked Expr.const; return 1 atom, 2 binary connective, or 0.
.Lconstant:
    cmp qword ptr [rax+16], 1       # [] universe arguments
    jne .Lzero
.Lshort_name:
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
    cmp word ptr [r8], 0x7145       # "Eq"
    jne .Ltry_or
    mov eax, 3
    ret
.Ltry_or:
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
