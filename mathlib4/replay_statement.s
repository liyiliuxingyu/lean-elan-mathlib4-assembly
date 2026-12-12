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
.equ NAT, DEPTH_LIMIT+2
.equ BOOL, NAT+1
.equ INT, BOOL+1
.equ FIRST_APPLIED, INT+1
.equ APPLIED_LIMIT, 96

# Signature table entry classes. The first three keep the original logic ABI.
.equ ATOM, 1
.equ CONNECTIVE, 2
.equ EQUALITY, 3
.equ BASE_TYPE, 4
.equ FIXED_TERM, 5
.equ TYPE_CONSTRUCTOR, 6
.equ SPECIAL_TERM, 7
.equ DECIDABLE, 8
.equ DECIDABLE_EQ, 9
.equ OF_NAT, 10
.equ NAT_INSTANCE, 11
.equ SORT_PREDICATE, 12
.equ EXISTENTIAL, 13
.equ FIXED_INSTANCE, 14
.equ HOMOGENEOUS_OP, 15
.equ PRODUCT, 16
.equ PRODUCT_MK, 17
.equ SUBTYPE, 18
.equ FAMILY_MK, 19
.equ PAIR_TYPE, 32
.equ SUB_TYPE, 33
.equ EXISTS_PROOF, 34
.equ PRED_PROOF, 35

.equ LIST, 1
.equ OPTION, 2
.equ LIST_CONS, 3
.equ OPTION_SOME, 4
.equ LIST_LENGTH, 5
.equ IDENTITY, 6
.equ CLASS_ADD, 7
.equ CLASS_SUB, 8
.equ CLASS_MUL, 9
.equ CLASS_LT, 10
.equ CLASS_LE, 11
# Keep homogeneous HAdd/HSub/HMul dictionaries distinct from Add/Sub/Mul.
.equ HCLASS_OFFSET, 8
.equ RELATION_OFFSET, 16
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
.equ APPLIED_COUNT, NAME_BUF+NAME_CAP
.equ APPLIED_TYPES, APPLIED_COUNT+16
.equ FRAME, APPLIED_TYPES+8*APPLIED_LIMIT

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
    mov dword ptr [r13+APPLIED_COUNT], 0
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

    test eax, eax                   # Expr.lit is data, never a proposition
    jnz .Lreject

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
    call .Lsimple_type              # e.g. x : A, f : A → B, xs : List A
    test eax, eax
    jnz .Lbind
    mov rsi, [rbx+16]
    call .Ldecision_domain
    test eax, eax
    jz .Ldone
    xor eax, eax                    # binder is well-typed, unused as evidence
    jmp .Lbind
.Lbind_logical:
    dec eax                         # proposition variable -> PROP
    jnz .Lbind
    # Keep evidence for predicate applications and existential statements.
    mov rsi, [rbx+16]
    call .Lexpr
    test rax, rax
    jz .Lreject
    cmp byte ptr [rax+7], 5
    jne .Lunused_proof
    mov rsi, [rbx+16]
    call .Lsimple_type
    jmp .Lbind
.Lunused_proof:
    xor eax, eax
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
    cmp byte ptr [rax+7], 4
    je .Lunary_predicate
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
    push rax
    sub rsp, 8
    call .Lshort_name
    add rsp, 8
    pop rdx                         # original Expr.const
    cmp eax, EXISTENTIAL
    je .Lexists
    cmp qword ptr [rdx+16], 1       # And, Or, Iff have no universe arguments
    jne .Lreject
    cmp eax, CONNECTIVE
    jne .Lreject
    mov rsi, rbp
    call .Lclassify
    cmp eax, 1
    jne .Lreject
    mov rsi, [rbx+16]
    call .Lclassify
    jmp .Lmust_be_prop
.Lunary_predicate:
    mov rbp, rax
    call .Lshort_name
    cmp eax, SORT_PREDICATE         # Nonempty or Subsingleton
    jne .Lreject
    mov rax, rbp
    mov rsi, [rbx+16]
    call .Lpredicate_domain
    test eax, eax
    setnz al
    movzx eax, al
    jmp .Ldone
.Lexists:
    # @Exists.{u} A p requires A : Sort u and p : A → Prop.
    mov rax, rdx
    mov rsi, rbp
    call .Lpredicate_domain
    test eax, eax
    jz .Ldone
    cmp eax, -1
    je .Lproof_exists
    mov ebp, eax                    # checked type code for A
    mov rsi, [rbx+16]
    call .Lexpr
    test rax, rax
    jz .Ldone
    cmp byte ptr [rax+7], 6
    je .Lexists_lambda
    mov rsi, [rbx+16]
    call .Llocal                    # a predicate variable or a checked partial application
    or ebp, PROP<<8
    cmp eax, ebp
    sete al
    movzx eax, al
    jmp .Ldone
.Lexists_lambda:
    mov rbx, rax
    call .Lbinder_name
    test eax, eax
    jz .Ldone
    mov rsi, [rbx+16]
    call .Lsimple_type
    cmp eax, ebp
    jne .Lreject
.Llambda_body:
    mov [r13+TYPES+r14*4], ebp
    inc r14d
    mov rsi, [rbx+24]
    call .Lclassify
    jmp .Lmust_be_prop
.Lproof_exists:
    # Exists.{0} p (fun _ : p => q). The domain and the lambda annotation
    # share a checked Expr in this scope. The new proof occupies a binder
    # slot but cannot be used in place of a proposition or a data term.
    mov rsi, [rbx+16]
    call .Lexpr
    test rax, rax
    jz .Ldone
    cmp byte ptr [rax+7], 6
    jne .Lreject
    cmp [rax+16], rbp
    jne .Lreject
    mov rbx, rax
    call .Lbinder_name
    test eax, eax
    jz .Ldone
    xor ebp, ebp
    jmp .Llambda_body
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
    cmp eax, EQUALITY               # Eq and Ne share this parameter signature
    jne .Leq_fail
    mov rax, [rsp]
    mov rsi, [rsp+8]
    call .Lcarrier_at_level
    test eax, eax
    jz .Leq_fail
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

# Simple type expression: Prop, a bound carrier, a core data type, or an arrow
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
    cmp byte ptr [rax+7], 4
    je .Lsimple_constant
    cmp byte ptr [rax+7], 5
    je .Lsimple_container
    cmp byte ptr [rax+7], 0
    jne .Lreject
    call .Lslot
    test eax, eax
    jz .Ldone
    cmp dword ptr [r13+TYPES+rax*4-4], CARRIER
    jne .Lreject
    inc eax                         # carrier ID = zero-based slot + 2
    jmp .Ldone
.Lsimple_constant:
    call .Lconstant
    cmp eax, BASE_TYPE
    jne .Lreject
    mov eax, edx
    jmp .Ldone
.Lsimple_container:
    mov rsi, [rbx+8]
    call .Lexpr
    test rax, rax
    jz .Ldone
    cmp byte ptr [rax+7], 0
    je .Lpredicate_evidence
    cmp byte ptr [rax+7], 5
    je .Lbinary_type
    cmp byte ptr [rax+7], 4
    jne .Lreject
    mov rbp, rax
    call .Lshort_name
    cmp eax, TYPE_CONSTRUCTOR
    jne .Lreject
    mov rax, rbp
    mov rsi, [rbx+16]
    call .Lspecialize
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

# Infer the simple type of a local term, literal or supported Init name. An application
# consumes one simple argument. Evidence has a distinct type key where
# supported. Carrier declarations and untracked proofs cannot serve as terms.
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
    cmp byte ptr [rax+7], 4
    je .Lfixed_term
    cmp byte ptr [rax+7], 9
    je .Lnat_literal
    cmp byte ptr [rax+7], 0
    jne .Lreject
    call .Lslot
    test eax, eax
    jz .Ldone
    mov eax, [r13+TYPES+rax*4-4]
    cmp eax, CARRIER
    je .Lreject
    jmp .Ldone
.Lfixed_term:
    call .Lconstant
    cmp eax, FIXED_INSTANCE
    je .Lfixed_instance
    cmp eax, FIXED_TERM
    jne .Lreject
    mov eax, edx
    jmp .Ldone
.Lfixed_instance:
    movzx eax, dl                   # Nat or Int
    mov ecx, edx
    shr ecx, 8                      # dictionary constructor
    mov edx, 2                      # Sort 1
    call .Lintern
    jmp .Ldone
.Lnat_literal:
    mov rsi, [rbx+8]
    mov edx, 16
    mov rdi, r12
    call mathlib_olean_object
    test rax, rax
    jz .Ldone
    cmp dword ptr [rax+4], 0x00010010   # Literal.natVal
    jne .Lreject
    test byte ptr [rax+8], 1            # bounded fragment: an immediate Nat
    jz .Lreject
    mov eax, NAT
    jmp .Ldone
.Lapply_local:
    mov rsi, [rbx+8]
    call .Llocal
    test eax, eax
    jz .Lapply_special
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
.Lapply_special:
    mov rsi, [rbx+8]
    call .Lexpr
    test rax, rax
    jz .Ldone
    cmp byte ptr [rax+7], 5
    je .Ltry_three_args
    cmp byte ptr [rax+7], 4
    jne .Lreject
    mov rbp, rax
    call .Lshort_name
    cmp eax, SPECIAL_TERM
    jne .Lreject
    mov rax, rbp
    mov rsi, [rbx+16]
    call .Lspecialize
    jmp .Ldone
.Ltry_three_args:
    call .Lthree_args               # rbx=whole application, rax=its function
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

# RAX is an Expr.const. Read its sole, well-formed universe argument.
.Lone_level:
    mov rsi, [rax+16]
    mov rdi, r12
    mov edx, 24
    sub rsp, 8
    call mathlib_olean_object
    add rsp, 8
    test rax, rax
    jz .Lreturn
    cmp dword ptr [rax+4], 0x01020018
    jne .Lzero
    cmp qword ptr [rax+16], 1
    jne .Lzero
    mov rsi, [rax+8]
    jmp .Llevel

# Predicates accepting Sort u also allow a proposition as their domain at
# universe zero. Return -1 for this case, 0 on failure, or a simple type code.
.Lpredicate_domain:
    push rsi
    call .Lone_level
    pop rsi
    cmp eax, 1                      # the encoded Level.zero
    jne .Lcheck_carrier
    sub rsp, 8
    call .Lclassify
    add rsp, 8
    cmp eax, 1
    jne .Lzero
    mov eax, -1
    ret

# RAX=constant, RSI=raw carrier expression. Require exactly one declared
# universe argument, and check the carrier's inferred sort against it.
.Lcarrier_at_level:
    push rsi
    call .Lone_level
    pop rsi
.Lcheck_carrier:
    test eax, eax
    jz .Lreturn
    push rax
    call .Lsimple_type
    call .Ltype_level               # 0 for an unsupported carrier
    pop rcx
    cmp edx, ecx
    jne .Lzero
    ret

# EAX is a simple type code. Return its encoded universe in EDX or zero for
# an unsupported type (e.g. an arrow). Preserve EAX for term checking.
.Ltype_level:
    mov edx, 2                      # Prop, Nat, Bool and Int have type Sort 1
    cmp eax, PROP
    je .Lreturn
    cmp eax, NAT
    jb .Lbound_level
    cmp eax, INT
    jbe .Lreturn
    lea ecx, [eax-FIRST_APPLIED]
    xor edx, edx
    cmp ecx, [r13+APPLIED_COUNT]
    jae .Lreturn
    mov edx, [r13+APPLIED_TYPES+rcx*8+4]
    ret
.Lbound_level:
    xor edx, edx
    cmp eax, 2
    jb .Lreturn
    mov edx, [r13+LEVELS+rax*4-8]
    ret

# RAX=checked head, RSI=raw element type, EDX=operator. Instantiate one
# explicitly supplied base type. List/Option require A : Sort (succ u),
# whereas id.{u} requires A : Sort u.
.Lspecialize:
    push rbx
    push rbp
    push r14
    mov ebx, edx
    mov rbp, rsi
    call .Lone_level
    test eax, eax
    jz .Lspecialize_done
    cmp ebx, IDENTITY
    je .Lcheck_element
    inc eax
.Lcheck_element:
    push rax
    sub rsp, 8
    mov rsi, rbp
    call .Lsimple_type
    add rsp, 8
    pop rbp
    test eax, eax
    jz .Lspecialize_done
    call .Ltype_level
    cmp edx, ebp
    jne .Lspecialize_bad
    mov r14d, eax                   # element type code
    cmp ebx, IDENTITY
    je .Lidentity_type
    ja .Lclass_application
    mov ecx, LIST
    cmp ebx, OPTION
    je .Loption_key
    cmp ebx, OPTION_SOME
    jne .Lmake_key
.Loption_key:
    mov ecx, OPTION
.Lmake_key:
    call .Lintern
    test eax, eax
    jz .Lspecialize_done
    cmp ebx, LIST_LENGTH
    je .Llength_type
    cmp ebx, LIST_CONS
    je .Lcons_type
    cmp ebx, OPTION_SOME
    jne .Lspecialize_done           # List, List.nil, Option, Option.none
    jmp .Lidentity_type             # A → Option A
.Lcons_type:
    mov edx, eax
    shl eax, 8
    or eax, edx                     # List A → List A
.Lidentity_type:
    shl eax, 8
    or eax, r14d
    jmp .Lspecialize_done
.Llength_type:
    or eax, NAT<<8                  # List A → Nat
    jmp .Lspecialize_done
.Lclass_application:
    mov ecx, ebx
    cmp ebx, CLASS_LT+RELATION_OFFSET
    jae .Lrelation
    call .Lintern
    test eax, eax
    jz .Lspecialize_done
    cmp ebx, CLASS_ADD+HCLASS_OFFSET
    jb .Lspecialize_done            # Add A / Mul A / Sub A / LT A / LE A
    # instHAdd A : Add A → HAdd A A A, similarly for subtraction and product.
    mov ebp, eax
    lea ecx, [rbx-HCLASS_OFFSET]
    mov eax, r14d
    call .Lintern
    test eax, eax
    jz .Lspecialize_done
    shl ebp, 8
    or eax, ebp
    jmp .Lspecialize_done
.Lrelation:
    sub ecx, RELATION_OFFSET
    call .Lintern
    test eax, eax
    jz .Lspecialize_done
    imul r14d, r14d, 0x010100
    or eax, r14d
    or eax, PROP<<24                # LE A → A → A → Prop or LT A → A → A → Prop
    jmp .Lspecialize_done
.Lspecialize_bad:
    xor eax, eax
.Lspecialize_done:
    pop r14
    pop rbp
    pop rbx
    ret

# Intern (universe EDX, constructor ECX, element type EAX), preserving EDX.
# Both inferred and explicitly written dictionary types share these keys.
.Lintern:
    mov r8d, edx
    shl r8, 32
    shl ecx, 8
    or ecx, eax
    or r8, rcx
    xor ecx, ecx
.Lfind_type:
    cmp ecx, [r13+APPLIED_COUNT]
    jae .Lnew_type
    cmp [r13+APPLIED_TYPES+rcx*8], r8
    je .Lfound_type
    inc ecx
    jmp .Lfind_type
.Lnew_type:
    cmp ecx, APPLIED_LIMIT
    jae .Lzero
    mov [r13+APPLIED_TYPES+rcx*8], r8
    inc dword ptr [r13+APPLIED_COUNT]
.Lfound_type:
    lea eax, [rcx+FIRST_APPLIED]
    ret

# Accept a Decidable P or DecidableEq A declaration as a binder domain.
# Its value is never treated as a proof or as a freely exchangeable instance.
.Ldecision_domain:
    push rbx
    push rbp
    sub rsp, 8
    call .Lexpr
    test rax, rax
    jz .Ldecision_done
    cmp byte ptr [rax+7], 5
    jne .Ldecision_bad
    mov rbx, [rax+16]
    mov rsi, [rax+8]
    call .Lexpr
    test rax, rax
    jz .Ldecision_done
    cmp byte ptr [rax+7], 4
    jne .Ldecision_bad
    mov rbp, rax
    call .Lshort_name
    cmp eax, DECIDABLE_EQ
    je .Ldecision_eq
    cmp eax, DECIDABLE
    jne .Ldecision_bad
    cmp qword ptr [rbp+16], 1
    jne .Ldecision_bad
    mov rsi, rbx
    call .Lclassify
    cmp eax, 1
    sete al
    movzx eax, al
    jmp .Ldecision_done
.Ldecision_eq:
    mov rax, rbp
    mov rsi, rbx
    mov edx, IDENTITY               # DecidableEq.{u} accepts an A : Sort u
    call .Lspecialize
    jmp .Ldecision_done
.Ldecision_bad:
    xor eax, eax
.Ldecision_done:
    add rsp, 8
    pop rbp
    pop rbx
    ret

# Specialize an Init operator which consumes three explicit parameters.
.Lthree_args:
    push rbp
    sub rsp, 16
    mov rbp, [rax+16]               # n
    mov rsi, [rax+8]
    call .Lexpr
    test rax, rax
    jz .Lof_done
    cmp byte ptr [rax+7], 4
    je .Lprod_mk
    cmp byte ptr [rax+7], 5
    jne .Lof_bad
    mov rsi, [rax+8]
    mov rax, [rax+16]
    mov [rsp], rax                  # explicit carrier
    call .Lexpr
    test rax, rax
    jz .Lof_done
    cmp byte ptr [rax+7], 4
    jne .Lof_bad
    mov [rsp+8], rax
    call .Lshort_name
    cmp eax, FAMILY_MK
    je .Lfamily_mk
    cmp eax, HOMOGENEOUS_OP
    je .Lhomogeneous
    cmp eax, OF_NAT
    jne .Lof_bad
    # OfNat.ofNat.{0} A n (inst n) for A = Nat or Int. The index n must
    # be the same expression in the same scope, and must have type Nat.
    mov rax, [rsp+8]
    call .Lone_level
    cmp eax, 1
    jne .Lof_bad
    mov rsi, [rsp]
    call .Lsimple_type
    cmp eax, NAT
    je .Lnumeric
    cmp eax, INT
    jne .Lof_bad
.Lnumeric:
    mov [rsp], eax
    mov rsi, [rbx+16]               # the dictionary
    call .Lexpr
    test rax, rax
    jz .Lof_done
    cmp byte ptr [rax+7], 5
    jne .Lof_bad
    cmp rbp, [rax+16]
    jne .Lof_bad
    mov rsi, [rax+8]
    call .Lexpr
    test rax, rax
    jz .Lof_done
    cmp byte ptr [rax+7], 4
    jne .Lof_bad
    call .Lconstant
    cmp eax, NAT_INSTANCE
    jne .Lof_bad
    cmp edx, [rsp]
    jne .Lof_bad
    mov rsi, rbp
    mov edx, NAT
    call .Lmatches
    test eax, eax
    jz .Lof_done
    mov eax, [rsp]
    jmp .Lof_done
.Lhomogeneous:
    # @HAdd.hAdd.{u,u,u} A A A : HAdd A A A → A → A → A.
    # All three carrier occurrences must share one expression. Compare all
    # universe codes independently even for equal but separately stored levels.
    cmp rbp, [rsp]
    jne .Lof_bad
    cmp rbp, [rbx+16]
    jne .Lof_bad
    mov [rsp], edx                  # carrier remains in RBP
    mov rax, [rsp+8]
    call .Lthree_levels
    test eax, eax
    jz .Lof_done
    inc eax                        # A : Type u
    mov rsi, rbp
    call .Lcheck_carrier
    test eax, eax
    jz .Lof_done
    mov ebp, eax
    mov ecx, [rsp]
    call .Lintern
    test eax, eax
    jz .Lof_done
    imul ebp, ebp, 0x01010100
    or eax, ebp
    jmp .Lof_done
.Lof_bad:
    xor eax, eax
.Lof_done:
    add rsp, 16
    pop rbp
    ret

.include "statement21.inc"

# A homogeneous application consumes precisely three identical universe levels.
.Lthree_levels:
    push rbx
    push rbp
    push r14
    mov rbx, [rax+16]
    mov ebp, 3
    xor r14d, r14d
.Lnext_level:
    mov rdi, r12
    mov rsi, rbx
    mov edx, 24
    call mathlib_olean_object
    test rax, rax
    jz .Lthree_return
    cmp dword ptr [rax+4], 0x01020018
    jne .Lthree_bad
    mov rbx, [rax+16]
    mov rsi, [rax+8]
    call .Llevel
    test eax, eax
    jz .Lthree_return
    test r14d, r14d
    cmovz r14d, eax
    cmp r14d, eax
    jne .Lthree_bad
    dec ebp
    jnz .Lnext_level
    cmp rbx, 1
    je .Lthree_return
.Lthree_bad:
    xor eax, eax
.Lthree_return:
    pop r14
    pop rbp
    pop rbx
    ret

# Match exact Name components in the pinned Init signature. Component lengths,
# ASCII character counts, capacities, spans and terminators are checked before
# comparing bytes. A dotted string component cannot impersonate a namespace.
.Lconstant:
    cmp qword ptr [rax+16], 1
    jne .Lzero
.Lshort_name:
    push rbx
    push rbp
    push r14
    mov rsi, [rax+8]
    lea rbx, [r13+NAME_BUF+64]
    mov r14d, 2                     # every listed name has at most two components
.Lsig_part:
    mov rdi, r12
    mov edx, 32
    call mathlib_olean_object
    test rax, rax
    jz .Lsig_done
    cmp dword ptr [rax+4], 0x01020020
    jne .Lsig_bad
    mov rbp, [rax+8]
    mov rsi, [rax+16]
    call mathlib_olean_object
    test rax, rax
    jz .Lsig_done
    cmp word ptr [rax+6], 249<<8
    jne .Lsig_bad
    mov rcx, [rax+8]
    cmp rcx, 2
    jb .Lsig_bad
    cmp rcx, 32
    ja .Lsig_bad
    cmp rcx, [rax+16]
    jne .Lsig_bad
    lea rdx, [rcx-1]
    cmp rdx, [rax+24]
    jne .Lsig_bad
    lea edx, [ecx+32]
    call mathlib_olean_object
    test rax, rax
    jz .Lsig_done
    mov rcx, [rax+8]
    cmp byte ptr [rax+rcx+31], 0
    jne .Lsig_bad
    dec ecx
.Lsig_copy:
    mov dl, [rax+rcx+31]
    cmp dl, '.'
    je .Lsig_bad
    dec rbx
    mov [rbx], dl
    dec ecx
    jnz .Lsig_copy
    cmp rbp, 1
    je .Lsig_search
    dec r14d
    jz .Lsig_bad
    dec rbx
    mov byte ptr [rbx], '.'
    mov rsi, rbp
    jmp .Lsig_part
.Lsig_search:
    lea r8, [r13+NAME_BUF+64]
    sub r8, rbx
    lea r9, [rip+.Lsignatures]
    lea r10, [rip+.Lsignature_end]
.Lsig_next:
    cmp r9, r10
    je .Lsig_bad
    cmp r8d, [r9+4]
    jne .Lsig_advance
    movsxd rdi, dword ptr [r9]
    add rdi, r9
    mov rsi, rbx
    mov ecx, r8d
    repe cmpsb
    je .Lsig_hit
.Lsig_advance:
    add r9, 16
    jmp .Lsig_next
.Lsig_hit:
    mov eax, [r9+8]
    mov edx, [r9+12]
    jmp .Lsig_done
.Lsig_bad:
    xor eax, eax
.Lsig_done:
    pop r14
    pop rbp
    pop rbx
    ret

.pushsection .rodata
.balign 4
.Lsignatures:
.macro sig name, kind, value=0
    .pushsection .rodata.str1.1,"aMS",@progbits,1
1:  .asciz "\name"
2:  .popsection
    .long 1b-., 2b-1b-1, \kind, \value
.endm
sig True, ATOM
sig False, ATOM
sig And, CONNECTIVE
sig Or, CONNECTIVE
sig Iff, CONNECTIVE
sig Eq, EQUALITY
sig Ne, EQUALITY
sig Nonempty, SORT_PREDICATE
sig Subsingleton, SORT_PREDICATE
sig Exists, EXISTENTIAL, EXISTS_PROOF
sig Subtype, SUBTYPE, SUB_TYPE
sig Subtype.mk, FAMILY_MK, SUB_TYPE
sig Exists.intro, FAMILY_MK, EXISTS_PROOF
sig Prod, PRODUCT
sig Prod.mk, PRODUCT_MK
sig Nat, BASE_TYPE, NAT
sig Bool, BASE_TYPE, BOOL
sig Int, BASE_TYPE, INT
sig Nat.zero, FIXED_TERM, NAT
sig Nat.succ, FIXED_TERM, NAT<<8|NAT
sig Bool.false, FIXED_TERM, BOOL
sig Bool.true, FIXED_TERM, BOOL
sig Int.ofNat, FIXED_TERM, INT<<8|NAT
sig Int.negSucc, FIXED_TERM, INT<<8|NAT
sig Bool.not, FIXED_TERM, BOOL<<8|BOOL
sig Int.neg, FIXED_TERM, INT<<8|INT
sig Not, FIXED_TERM, PROP<<8|PROP
.irp name,Nat.add,Nat.mul,Nat.sub,Nat.div,Nat.mod,Nat.pow
    sig \name, FIXED_TERM, NAT<<16|NAT<<8|NAT
.endr
.irp name,Int.add,Int.mul,Int.sub
    sig \name, FIXED_TERM, INT<<16|INT<<8|INT
.endr
.irp name,Bool.and,Bool.or
    sig \name, FIXED_TERM, BOOL<<16|BOOL<<8|BOOL
.endr
.irp name,Nat.le,Nat.lt
    sig \name, FIXED_TERM, PROP<<16|NAT<<8|NAT
.endr
.irp name,Int.le,Int.lt
    sig \name, FIXED_TERM, PROP<<16|INT<<8|INT
.endr
sig Nat.beq, FIXED_TERM, BOOL<<16|NAT<<8|NAT
sig List, TYPE_CONSTRUCTOR, LIST
sig Option, TYPE_CONSTRUCTOR, OPTION
sig List.nil, SPECIAL_TERM, LIST
sig List.cons, SPECIAL_TERM, LIST_CONS
sig List.length, SPECIAL_TERM, LIST_LENGTH
sig Option.none, SPECIAL_TERM, OPTION
sig Option.some, SPECIAL_TERM, OPTION_SOME
sig id, SPECIAL_TERM, IDENTITY
sig Decidable, DECIDABLE
sig DecidableEq, DECIDABLE_EQ
sig OfNat.ofNat, OF_NAT
sig instOfNatNat, NAT_INSTANCE, NAT
sig instOfNat, NAT_INSTANCE, INT
sig Add, TYPE_CONSTRUCTOR, CLASS_ADD
sig Sub, TYPE_CONSTRUCTOR, CLASS_SUB
sig Mul, TYPE_CONSTRUCTOR, CLASS_MUL
sig LT, TYPE_CONSTRUCTOR, CLASS_LT
sig LE, TYPE_CONSTRUCTOR, CLASS_LE
sig instAddNat, FIXED_INSTANCE, CLASS_ADD<<8|NAT
sig instSubNat, FIXED_INSTANCE, CLASS_SUB<<8|NAT
sig instMulNat, FIXED_INSTANCE, CLASS_MUL<<8|NAT
sig instLENat, FIXED_INSTANCE, CLASS_LE<<8|NAT
sig instLTNat, FIXED_INSTANCE, CLASS_LT<<8|NAT
sig Int.instAdd, FIXED_INSTANCE, CLASS_ADD<<8|INT
sig Int.instSub, FIXED_INSTANCE, CLASS_SUB<<8|INT
sig Int.instMul, FIXED_INSTANCE, CLASS_MUL<<8|INT
sig instHAdd, SPECIAL_TERM, CLASS_ADD+HCLASS_OFFSET
sig instHSub, SPECIAL_TERM, CLASS_SUB+HCLASS_OFFSET
sig instHMul, SPECIAL_TERM, CLASS_MUL+HCLASS_OFFSET
sig HAdd.hAdd, HOMOGENEOUS_OP, CLASS_ADD+HCLASS_OFFSET
sig HSub.hSub, HOMOGENEOUS_OP, CLASS_SUB+HCLASS_OFFSET
sig HMul.hMul, HOMOGENEOUS_OP, CLASS_MUL+HCLASS_OFFSET
sig LT.lt, SPECIAL_TERM, CLASS_LT+RELATION_OFFSET
sig LE.le, SPECIAL_TERM, CLASS_LE+RELATION_OFFSET
.Lsignature_end:
.popsection

# Validate tag, fixed serialized size, field count and full byte span together.
# Dispatch only sees one of the supported constructors in this table.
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
    cmp edx, 9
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
.Lheaders: .long 0x00010018,0,0,0x03010018,0x04020020,0x05020020,0x06030030,0x07030030,0,0x09010018
.section .note.GNU-stack,"",@progbits
