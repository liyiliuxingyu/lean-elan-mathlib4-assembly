# SPDX-License-Identifier: Apache-2.0
# A closed fragment of Lean 4.19's dependent type checker.
# SysV AMD64. All public inputs are borrowed native Lean Expr objects.
# Internal calls share r15 (remaining visits), r14 (stack floor) and rbp
# (the current check's borrowed constant table and entry count).
.intel_syntax noprefix
.include "lean4/record-layout.inc"
.ifdef STRUCTURE_CHECK
.include "lean4/structure-layout.inc"
.endif
.text

.ifndef CACHE_CHECK_VISITS
.equ CACHE_CHECK_VISITS,100000
.endif
.if (CACHE_CHECK_VISITS < 1) || (CACHE_CHECK_VISITS > 100000)
    .error "invalid cache check visit limit"
.endif
.include "lean4/core-cache.inc"
.include "lean4/core-whnf.inc"
.macro enter_check
    push rbp
    push r14
    push r15
.if KW_SLOTS
    .rept KW_WAYS
    sub rsp,KW_STRIDE
    mov qword ptr [rsp],0
    mov qword ptr [rsp+8],0
    .endr
.endif
    # Use equally spaced banks. Touch the stack at intervals below one
    # page on Windows. Only the lowest bank holds the shared environment.
    .rept KC_WAYS
    sub rsp,KC_STRIDE
    mov qword ptr [rsp],0
    lea rbp,[rsp+24]
.if KC_SLOTS
    mov qword ptr [rbp+KC_MASK],0
.if KC_SLOTS > 64
    mov qword ptr [rbp+KC_MASK+8],0
.endif
.endif
.if KO_SLOTS
    mov qword ptr [rbp+KO_MASK],0
.endif
    .endr
    mov qword ptr [rbp+40],0
    mov [rbp],rdx
    mov [rbp+8],rcx
    mov [rbp+16],r8
    mov [rbp+24],r9
    mov [rbp+32],r10                  # checked IX_* table for numbered mode
    # The floor is relative to the caller, unchanged by associativity.
    lea r14,[rsp+(KC_WAYS-1)*KC_STRIDE+KW_FRAME-262144]
    mov r15d,100000
    test r10,r10
    jz 1f
    mov r15d,CACHE_CHECK_VISITS
1:
.endm
.macro leave_check
.if KW_SLOTS
    call .Lkw_clear
.endif
    # The cleanup routines only need this bank's masks and entries.
    # No more inference takes place. The saved caller RBP is popped below.
    .rept KC_WAYS
.if KO_SLOTS
    cmp qword ptr [rbp+KO_MASK],0
    je 2f
    call .Lko_clear
2:
.endif
.if KC_SLOTS
.if KC_SLOTS > 64
    mov rcx,[rbp+KC_MASK]
    or rcx,[rbp+KC_MASK+8]
.else
    cmp qword ptr [rbp+KC_MASK],0
.endif
    je 1f
    call .Lkc_clear
1:
.endif
    add rbp,KC_STRIDE
    .endr
    add rsp,KC_STRIDE*KC_WAYS+KW_FRAME
    pop r15
    pop r14
    pop rbp
    ret
.endm
.macro guard fail
    cmp rsp,r14
    jae 98f
    # A stack refusal is just as inconclusive as a spent visit budget.
    cmp qword ptr [rbp+32],0
    je \fail
    xor r15d,r15d
    jmp \fail
98:
    test r15d,r15d
    jz \fail
    dec r15d
.endm
.ifdef EXTEND_DEPTH
.include "lean4/core-depth.inc"
.endif
.macro check_expr reg,deep=.Lno,mode=0
    test \reg,\reg
    jz .Lno
    test \reg,1
    jnz .Lno
    # Never use a saturated depth as an exact substitution bound.
    movzx eax,byte ptr [\reg+6]
    cmp byte ptr [\reg+8*rax+12],255
.ifdef EXTEND_DEPTH
.if \mode
    bounded_expr \reg,\deep,\mode
.else
    je \deep
.endif
.else
    je \deep
.endif
.endm

# Public APIs accept only closed, native Expr graphs. Reject loose indices
# before lifting or substitution, including ones in discarded subterms.
.macro closed reg,mode=0
.ifdef EXTEND_DEPTH
.if \mode == 1
    check_expr \reg,.Ldepth_blocked,1
.elseif \mode == 2
    check_expr \reg,.Ldepth_limit,2
.else
    check_expr \reg
.endif
.else
    check_expr \reg
.endif
    mov rax,[\reg+8*rax+8]
    shr rax,44
    jnz .Lno
.endm

.globl asm_core_infer
.type asm_core_infer,@function
asm_core_infer:
    closed rdi
    xor edx,edx
    xor ecx,ecx
    xor r8d,r8d
    xor r9d,r9d
    xor r10d,r10d
    enter_check
    xor esi,esi
    call .Linfer
    leave_check
.size asm_core_infer,.-asm_core_infer

.globl asm_core_check
.type asm_core_check,@function
asm_core_check:
    xor edx,edx
    xor ecx,ecx
    jmp asm_core_check_env
.size asm_core_check,.-asm_core_check

# Internal ABI: (term, expected, table, count) -> 0 or 1.
# Each table entry is two borrowed pointers: a particular Expr.const object
# and its already checked, closed type at that universe instantiation.
# The caller owns and validates the environment, including dependency order.
.globl asm_core_check_env
.hidden asm_core_check_env
.type asm_core_check_env,@function
asm_core_check_env:
    xor r8d,r8d
    jmp asm_core_check_env_records
.size asm_core_check_env,.-asm_core_check_env

# Same inputs, R8 optionally borrows a table of prevalidated record schemas.
.globl asm_core_check_env_records
.hidden asm_core_check_env_records
.type asm_core_check_env_records,@function
asm_core_check_env_records:
    xor r9d,r9d
    jmp asm_core_check_env_rules
.size asm_core_check_env_records,.-asm_core_check_env_records

.globl asm_core_check_env_rules
.hidden asm_core_check_env_rules
.type asm_core_check_env_rules,@function
asm_core_check_env_rules:
    xor r10d,r10d
    jmp .Lcheck_table
.size asm_core_check_env_rules,.-asm_core_check_env_rules

# Private cache ABI only. Each entry i owns the exact Expr.const object
# named Name.num anonymous (i+1). R10 borrows the checked family table.
# Never fall back to a spelling match on a miss. Return -1 on a failed
# check blocked by a visit, stack or intermediate depth limit.
.globl asm_core_check_numbered
.hidden asm_core_check_numbered
.type asm_core_check_numbered,@function
asm_core_check_numbered:
    test r10,r10
    jz .Lno
    cmp qword ptr [r10],IX_LIMIT
    ja .Lno
.Lcheck_table:
    test r9,r9
    jz .Lno_rules
    cmp qword ptr [r9],J_LIMIT
    ja .Lno
.Lno_rules:
    test r8,r8
    jz .Lno_records
    cmp qword ptr [r8],REC_LIMIT
    ja .Lno
.Lno_records:
    test rcx,rcx
    jz .Lenv_ready
    test rdx,rdx
    jz .Lno
    mov rax,rcx
    shr rax,60
    jnz .Lno
    mov rax,rcx
    shl rax,4
    add rax,rdx
    jc .Lno
.Lenv_ready:
    closed rdi,1
    closed rsi,1
    enter_check
.ifdef EXTEND_DEPTH
    depth_allowance
.endif
    mov [rsp],rdi
    mov [rsp+8],rsi
    # Validate the expected type separately, even when pointer-equal.
    mov rdi,rsi
    xor esi,esi
    call .Lsort_of
    test eax,eax
    js .Lreject
    mov rdi,[rsp]
    xor esi,esi
    call .Linfer
    test rax,rax
    jz .Lreject
    mov [rsp],rax
    mov rdi,rax
    mov rsi,[rsp+8]
    xor edx,edx
    call .Lequal
    mov [rsp+16],eax
    mov rdi,[rsp]
    call lean_dec
    mov eax,[rsp+16]
    jmp .Lchecked
.Lreject:
    xor eax,eax
.Lchecked:
    test eax,eax
    jnz .Lcheck_end
    test r15d,r15d
    jnz .Lcheck_end
    cmp qword ptr [rbp+32],0
    je .Lcheck_end
    mov eax,-1
.Lcheck_end:
    leave_check
.size asm_core_check_numbered,.-asm_core_check_numbered

# Only the internal evaluation paths below have an active frame. A
# saturated depth created during substitution prevents further safe work.
# Mark the numbered check incomplete. Top-level validation still refuses
# malformed inputs before allocating the frame.
.Ldepth_limit:
    cmp qword ptr [rbp+32],0
    je .Lno
    xor r15d,r15d
.Lno:
    xor eax,eax
    ret
.Lbad_level:
    mov eax,-1
    ret

# Numeric levels normalize to 0..1024. A symbolic level is a distinct
# classification, never a numeric equality witness or evidence of Prop.
.equ SYMBOLIC,65536
.Lparameter:
    mov eax,SYMBOLIC
    ret
.Llevel:
    guard .Lbad_level
    cmp rdi,1
    je .Lno
    movzx eax,byte ptr [rdi+7]
    cmp eax,4
    je .Lparameter
    sub eax,1
    cmp eax,2
    ja .Lbad_level
    sub rsp,24
    mov [rsp],rdi
    mov rdi,[rdi+8]
    call .Llevel
    test eax,eax
    js .Llevel_done
    mov rdi,[rsp]
    cmp byte ptr [rdi+7],1
    jne .Lmax
    cmp eax,SYMBOLIC
    je .Llevel_done
    inc eax
    cmp eax,1024
    jbe .Llevel_done
    mov eax,-1
    jmp .Llevel_done
.Lmax:
    mov rcx,[rdi+8]
    cmp rcx,[rdi+16]
    je .Llevel_done                    # max u u and imax u u both reduce to u
    mov [rsp+8],eax
    mov rdi,[rdi+16]
    call .Llevel
    test eax,eax
    js .Llevel_done
    jnz .Lcompare
    mov rdi,[rsp]
    cmp byte ptr [rdi+7],3
    je .Llevel_done                    # imax u 0 = 0
.Lcompare:
    cmp eax,[rsp+8]
    cmovb eax,[rsp+8]
.Llevel_done:
    add rsp,24
    ret

# EDI -> owned Sort. Synthesized universes are always closed numerals.
.Lsort:
    cmp edi,1024
    ja .Lno
    push rbx
    mov ebx,edi
    mov edi,1
    test ebx,ebx
    jz .Lsort_done
.Lsucc:
    call lean_level_mk_succ
    mov rdi,rax
    dec ebx
    jnz .Lsucc
.Lsort_done:
    pop rbx
    jmp lean_expr_mk_sort

# Enter reduction with the exact binder context used for this comparison
# or inference. Recursive calls within WHNF do not cross a binder. Nested
# comparisons save and restore this pointer, including on failure.
.Lwhnf_in:
    push qword ptr [rbp+40]
    mov [rbp+40],rsi
    call .Lwhnf
    pop qword ptr [rbp+40]
    ret

# Borrow a term and return its owned WHNF, or null on resource exhaustion.
.Lwhnf:
    guard .Lno
    check_expr rdi,.Ldepth_limit,2
.if KW_SLOTS
    cmp qword ptr [rbp+32],0
    jne .Lkw_probe
.Lwhnf_plain:
.endif
    movzx eax,byte ptr [rdi+7]
    cmp eax,10
    je .Lerase
    cmp eax,8
    je .Lzeta
    cmp eax,5
    je .Lreduce_app
    cmp eax,11
    je .Lreduce_projection
.Lretain_expr:
    push rdi
    call lean_inc
    pop rax
    ret
.Lerase:
    mov rdi,[rdi+16]
    jmp .Lwhnf
.Lzeta:
    sub rsp,24
    mov rsi,[rdi+24]
    mov rdi,[rdi+32]
    call lean_expr_instantiate1
    jmp .Lreduce_again
.Lreduce_app:
    sub rsp,24
    mov [rsp+16],rdi
    mov rax,[rdi+16]
    mov [rsp+8],rax
    mov rdi,[rdi+8]
    call .Lwhnf
    test rax,rax
    jz .Lreduce_done
    mov [rsp],rax
    cmp byte ptr [rax+7],6
    jne .Lneutral
    mov rdi,[rax+24]
    mov rsi,[rsp+8]
    call lean_expr_instantiate1
    mov [rsp+8],rax
    mov rdi,[rsp]
    call lean_dec
    mov rax,[rsp+8]
.Lreduce_again:
    mov [rsp],rax
    mov rdi,rax
    call .Lwhnf
    mov [rsp+8],rax
    mov rdi,[rsp]
    call lean_dec
    mov rax,[rsp+8]
.Lreduce_done:
    add rsp,24
    ret
.Lneutral:
    mov rcx,[rbp+24]
    test rcx,rcx
    jz .Lkeep_app
    cmp qword ptr [rcx],0
    je .Lkeep_app
    mov rdi,[rsp]
    mov rsi,[rsp+8]
    call .Lreduce_indexed
    test rax,rax
    jz .Lkeep_app
    mov [rsp+8],rax
    mov rdi,[rsp]
    call lean_dec
    mov rax,[rsp+8]
    jmp .Lreduce_again
.Lkeep_app:
    # No beta or recursor step applies. If normalising the head did
    # nothing, retain the original application along with its sharing.
    mov rdi,[rsp]
    mov rdx,[rsp+16]
    cmp rdi,[rdx+8]
    jne .Lrebuild_app
    call lean_dec
    mov rdi,[rsp+16]
    add rsp,24
    jmp .Lretain_expr
.Lrebuild_app:
    mov rdi,[rsp+8]
    call lean_inc
    mov rdi,[rsp]
    mov rsi,[rsp+8]
    add rsp,24
    jmp lean_expr_mk_app

# If the raw applications or binders are identical up to binder names,
# the two expensive normalizations cannot distinguish them. Never use
# the cached hash as evidence. Constants must be the very same object.
.Lsyntactic:
    guard .Lno
    cmp rdi,rsi
    je .Lyes
    check_expr rdi,.Ldepth_limit,2
    check_expr rsi,.Ldepth_limit,2
.Lsyntactic_body:
    movzx eax,byte ptr [rdi+7]
    cmp al,[rsi+7]
    jne .Lno
    test eax,eax
    je .Lsyn_leaf
    cmp eax,3
    je .Lsyn_leaf
    cmp eax,5
    je .Lsyn_app
    cmp eax,6
    je .Lsyn_bind
    cmp eax,7
    jne .Lno
.Lsyn_bind:
    add rdi,8
    add rsi,8
.Lsyn_app:
    sub rsp,24
    mov rax,[rdi+16]
    mov [rsp],rax
    mov rax,[rsi+16]
    mov [rsp+8],rax
    mov rdi,[rdi+8]
    mov rsi,[rsi+8]
    call .Lsyntactic
    mov rdi,[rsp]
    mov rsi,[rsp+8]
    add rsp,24
    test eax,eax
    jnz .Lsyntactic
    ret
.Lsyn_leaf:
    mov rax,[rdi+8]
    cmp rax,[rsi+8]
    sete al
    movzx eax,al
    ret

.Lequal:
    guard .Lno
    cmp rdi,rsi
    je .Lyes
    cmp qword ptr [rbp+32],0
    je .Leq_normal
    check_expr rsi,.Ldepth_limit,2
    mov ecx,eax
    check_expr rdi,.Ldepth_limit,2
    mov eax,[rdi+rax*8+8]
    cmp eax,[rsi+rcx*8+8]
    jne .Leq_normal
    push rdi
    push rsi
    push rdx
    call .Lsyntactic_body
    pop rdx
    pop rsi
    pop rdi
    test eax,eax
    jnz .Lyes
.Leq_normal:
    sub rsp,56
    mov [rsp+24],rdx
    mov [rsp+8],rsi
    mov rsi,rdx
    call .Lwhnf_in
    test rax,rax
    jz .Leq_done
    mov [rsp],rax
    mov rdi,[rsp+8]
    mov rsi,[rsp+24]
    call .Lwhnf_in
    test rax,rax
    jz .Leq_first
    mov [rsp+8],rax
    mov rsi,rax
    mov rdi,[rsp]
    cmp rdi,rsi
    je .Leq_identical
    xor eax,eax
    movzx ecx,byte ptr [rdi+7]
    cmp cl,[rsi+7]
    jne .Leq_mixed
    test ecx,ecx
    je .Leq_var
    cmp ecx,3
    je .Leq_sort
    cmp ecx,5
    je .Leq_app
    cmp ecx,11
    je .Leq_projection
    cmp ecx,6
    je .Leq_binder
    cmp ecx,7
    jne .Leq_both
.Leq_binder:
    mov dword ptr [rsp+16],16
    jmp .Leq_pair
.Leq_app:
    mov dword ptr [rsp+16],8
.Leq_pair:
    mov ecx,[rsp+16]
    mov rdi,[rdi+rcx]
    mov rsi,[rsi+rcx]
    mov rdx,[rsp+24]
    call .Lequal
    test eax,eax
    jz .Leq_both
    mov ecx,[rsp+16]
    mov rdi,[rsp]
    mov rsi,[rsp+8]
    mov rdx,[rsp+24]
    cmp ecx,16
    jne .Leq_body
    # Domains matched. Both bodies now live under the same variable.
    mov rax,[rdi+16]
    mov [rsp+32],rax
    lea rdx,[rsp+24]
.Leq_body:
    mov rdi,[rdi+rcx+8]
    mov rsi,[rsi+rcx+8]
    call .Lequal
    jmp .Leq_both
.Leq_var:
    mov rcx,[rdi+8]
    cmp rcx,[rsi+8]
    sete al
    jmp .Leq_both
.Leq_sort:
    mov rdi,[rdi+8]
    call .Llevel
    mov [rsp+16],eax
    test eax,eax
    js .Leq_false
    mov rdi,[rsp+8]
    mov rdi,[rdi+8]
    call .Llevel
    cmp eax,[rsp+16]
    jne .Leq_false
    cmp eax,SYMBOLIC
    je .Leq_universes
    mov eax,1
    jmp .Leq_both
.Leq_universes:
    mov rdi,[rsp]
    mov rdi,[rdi+8]
    mov rsi,[rsp+8]
    mov rsi,[rsi+8]
    call .Llevel_equiv
    jmp .Leq_both
.Leq_mixed:
    # Compare one lambda with a neutral function by eta expansion. Infer
    # the neutral's domain independently before extending the context.
    cmp ecx,6
    je .Leta
    cmp byte ptr [rsi+7],6
    jne .Leq_false
    xchg rdi,rsi
.Leta:
    mov [rsp+40],rdi                   # lambda, borrowed WHNF
    mov [rsp+48],rsi                   # neutral
    mov rdi,rsi
    mov rsi,[rsp+24]
    call .Ltype_head
    test rax,rax
    jz .Leq_false
    mov [rsp+16],rax
    cmp byte ptr [rax+7],7
    jne .Leta_fail
    mov rdi,[rsp+40]
    mov rdi,[rdi+16]
    mov [rsp+32],rdi
    mov rsi,[rax+16]
    mov rdx,[rsp+24]
    call .Lequal
    test eax,eax
    jz .Leta_fail
    mov rdi,[rsp+48]
    mov esi,1
    mov edx,3
    call lean_expr_lift_loose_bvars
    mov [rsp+48],rax
    mov edi,1
    call lean_expr_mk_bvar
    mov rsi,rax
    mov rdi,[rsp+48]
    call lean_expr_mk_app
    mov [rsp+48],rax
    mov rdi,[rsp+40]
    mov rdi,[rdi+24]
    mov rsi,rax
    lea rdx,[rsp+24]
    call .Lequal
    mov [rsp+40],eax
    mov rdi,[rsp+48]
    call lean_dec
    jmp .Leta_cleanup
.Leta_fail:
    mov dword ptr [rsp+40],0
.Leta_cleanup:
    mov rdi,[rsp+16]
    call lean_dec
    mov eax,[rsp+40]
    jmp .Leq_both
.Leq_false:
    xor eax,eax
    jmp .Leq_both
.Leq_identical:
    mov eax,1
.Leq_both:
    test eax,eax
    jnz .Leq_release
    mov rdi,[rsp]
    mov rsi,[rsp+8]
    mov rdx,[rsp+24]
    call .Lproduct_eta
    test eax,eax
    jnz .Leq_release
.ifdef STRUCTURE_CHECK
    mov rdi,[rsp]
    mov rsi,[rsp+8]
    mov rdx,[rsp+24]
    call .Lst_eta
    test eax,eax
    jnz .Leq_release
.endif
    # Proof irrelevance requires a proof of *one and the same* proposition.
    # Do not equate arbitrary terms from Type, or propositions themselves.
    mov rdi,[rsp]
    mov rsi,[rsp+24]
    call .Linfer
    test rax,rax
    jz .Leq_release
    mov [rsp+32],rax
    mov rdi,rax
    mov rsi,[rsp+24]
    call .Lsort_of
    test eax,eax
    js .Lnot_proof
    jnz .Leq_unit
    mov rdi,[rsp+8]
    mov rsi,[rsp+24]
    call .Linfer
    test rax,rax
    jz .Lnot_proof
    mov [rsp+40],rax
    mov rdi,[rsp+32]
    mov rsi,rax
    mov rdx,[rsp+24]
    call .Lequal
    mov [rsp+48],eax
    mov rdi,[rsp+40]
    call lean_dec
    jmp .Lproof_done
.Leq_unit:
    mov rdi,[rsp+32]
    mov rsi,[rsp+8]
    mov rdx,[rsp+24]
    call .Lunit_eta
    mov [rsp+48],eax
    jmp .Lproof_done
.Lnot_proof:
    mov dword ptr [rsp+48],0
.Lproof_done:
    mov rdi,[rsp+32]
    call lean_dec
    mov eax,[rsp+48]
.Leq_release:
    mov [rsp+16],eax
    mov rdi,[rsp+8]
    call lean_dec
    mov eax,[rsp+16]
.Leq_first:
    mov [rsp+16],eax
    mov rdi,[rsp]
    call lean_dec
    mov eax,[rsp+16]
.Leq_done:
    add rsp,56
    ret
.Lyes:
    mov eax,1
    ret

# Infer a term's type and expose its head. Context is a borrowed linked
# stack of pairs (parent, domain in parent context).
.Ltype_head:
    sub rsp,24
    mov [rsp+16],rsi
    call .Linfer
    test rax,rax
    jz .Lth_done
    mov [rsp],rax
    mov rdi,rax
    mov rsi,[rsp+16]
    call .Lwhnf_in
    mov [rsp+8],rax
    mov rdi,[rsp]
    call lean_dec
    mov rax,[rsp+8]
.Lth_done:
    add rsp,24
    ret
.Lsort_of:
    guard .Lbad_level
    # Checking that Sort 1024 is a type needs its level plus one, but does
    # not require constructing a Sort 1025 node in the supported language.
    test rdi,rdi
    jz .Lbad_level
    test dil,1
    jnz .Lbad_level
    cmp byte ptr [rdi+7],7
    je .Lpi_level
    cmp byte ptr [rdi+7],3
    jne .Lsort_complex
    sub rsp,8
    mov rdi,[rdi+8]
    call .Llevel
    add rsp,8
    test eax,eax
    js .Lbad_level
    inc eax
    ret
.Lsort_complex:
    sub rsp,24
    call .Ltype_head
    test rax,rax
    jz .Lnot_type
    mov [rsp],rax
    mov edx,-1
    cmp byte ptr [rax+7],3
    jne .Lrelease_type
    mov rdi,[rax+8]
    call .Llevel
    mov edx,eax
.Lrelease_type:
    mov [rsp+8],edx
    mov rdi,[rsp]
    call lean_dec
    mov eax,[rsp+8]
    add rsp,24
    ret
.Lnot_type:
    add rsp,24
    jmp .Lbad_level

.Linfer:
    guard .Lno
    check_expr rdi,.Ldepth_limit,2
.if KC_SLOTS
    cmp qword ptr [rbp+32],0
    jne .Lkc_probe
.Linfer_plain:
.endif
    movzx eax,byte ptr [rdi+7]
    test eax,eax
    je .Lbound
    cmp eax,3
    je .Luniverse
    cmp eax,4
    je .Lconstant
    cmp eax,5
    je .Lapp
    cmp eax,6
    je .Lbinder
    cmp eax,7
    je .Luniverse
    cmp eax,8
    je .Llet
    cmp eax,11
    je .Linfer_projection
    cmp eax,10
    jne .Lno
    mov rdi,[rdi+16]
    jmp .Linfer
.Lconstant:
    mov r8,[rbp]
    mov r9,[rbp+8]
    cmp qword ptr [rbp+32],0
    je .Lnext_const
    # Only freshly reconstructed keys reach this path. The scalar ordinal
    # is a hint. Require the same object in the in-range slot before use.
    mov rax,[rdi+8]
    test rax,rax
    jz .Lno
    test al,1
    jnz .Lno
    cmp word ptr [rax+6],0x0202
    jne .Lno
    cmp qword ptr [rax+8],1
    jne .Lno
    mov rax,[rax+16]
    test al,1
    jz .Lno
    shr rax,1
    dec rax
    cmp rax,r9
    jae .Lno
    shl rax,4
    add r8,rax
    cmp [r8],rdi
    jne .Lno
    jmp .Lconst_type
.Lnext_const:
    test r9,r9
    jz .Lno
    guard .Lno
    cmp rdi,[r8]
    je .Lconst_type
    add r8,16
    dec r9
    jmp .Lnext_const
.Lconst_type:
    mov rdi,[r8+8]
    closed rdi,2
    jmp .Lretain_expr                  # closed types need no binder lift
.Lbound:
    mov rdx,[rdi+8]
    test dl,1
    jz .Lno
    mov rcx,rdx
    shr rcx,1
.Llookup:
    test rsi,rsi
    jz .Lno
    test rcx,rcx
    jz .Lfound
    dec rcx
    mov rsi,[rsi]
    jmp .Llookup
.Lfound:
    mov rdi,[rsi+8]
    add rdx,2                          # lift declaration by index + 1
    mov esi,1
    jmp lean_expr_lift_loose_bvars
.Luniverse:
    sub rsp,40
    mov [rsp],rdi
    mov [rsp+8],rsi
    call .Lsort_of
    test eax,eax
    js .Lbind_fail
    cmp eax,SYMBOLIC
    jae .Lsymbolic
    mov edi,eax
    add rsp,40
    jmp .Lsort
.Lsymbolic:
    mov rdi,[rsp]
    cmp byte ptr [rdi+7],7
    je .Lsymbolic_pi
    mov rdi,[rdi+8]
    mov [rsp+16],rdi
    call lean_inc
    mov rdi,[rsp+16]
    call lean_level_mk_succ
    jmp .Lsymbolic_sort
.Lsymbolic_pi:
    # Preserve an unknown imax except for the identities imax 0 v = v
    # and imax u u = u. Check both sides before applying either identity.
    mov rsi,[rsp+8]
    mov rdi,[rdi+16]
    mov [rsp+16],rdi
    call .Ldomain_level
    test rax,rax
    jz .Lbind_done
    mov [rsp+24],rax
    mov rdi,[rsp]
    mov rdi,[rdi+24]
    lea rsi,[rsp+8]
    call .Ldomain_level
    mov rdi,[rsp+24]
    test rax,rax
    jz .Lsymbolic_drop
    mov [rsp+32],rax
    cmp rdi,1
    je .Lpi_take_right
    mov rsi,rax
    call .Llevel_structural
    mov rdi,[rsp+24]
    test eax,eax
    jnz .Lpi_take_right
    mov rsi,[rsp+32]
    call lean_level_mk_imax
    jmp .Lsymbolic_sort
.Lpi_take_right:
    call lean_dec
    mov rax,[rsp+32]
.Lsymbolic_sort:
    mov rdi,rax
    add rsp,40
    jmp lean_expr_mk_sort
.Lsymbolic_drop:
    call lean_dec
    jmp .Lbind_fail
.Ldomain_level:
    sub rsp,24
    call .Ltype_head
    test rax,rax
    jz .Lth_done
    mov [rsp],rax
    mov qword ptr [rsp+8],0
    cmp byte ptr [rax+7],3
    jne .Ldl_drop
    mov rdi,[rax+8]
    mov [rsp+8],rdi
    call lean_inc
.Ldl_drop:
    mov rdi,[rsp]
    call lean_dec
    mov rax,[rsp+8]
    add rsp,24
    ret
.Lpi_level:
    # A Pi may itself be a well-formed type even when its sort would be
    # too large to reify. Compute the universe before constructing a Sort.
    sub rsp,40
    mov [rsp],rdi
    mov [rsp+8],rsi
    mov rdi,[rdi+16]
    mov [rsp+16],rdi
    call .Lsort_of
    test eax,eax
    js .Lbind_done
    mov [rsp+24],eax
    mov rdi,[rsp]
    lea rsi,[rsp+8]
    mov rdi,[rdi+24]
    call .Lsort_of
    test eax,eax
    jle .Lbind_done                    # negative = error, zero = Prop
    cmp eax,[rsp+24]
    cmovb eax,[rsp+24]
    jmp .Lbind_done
.Lbinder:
    sub rsp,40
    mov [rsp],rdi
    mov [rsp+8],rsi
    mov rdi,[rdi+16]
    mov [rsp+16],rdi
    call .Lsort_of
    test eax,eax
    js .Lbind_fail
    mov rdi,[rsp]
    lea rsi,[rsp+8]
    mov rdi,[rdi+24]
    call .Linfer
    test rax,rax
    jz .Lbind_done
    mov [rsp+24],rax
    mov rdi,[rsp]
    mov rdi,[rdi+8]
    call lean_inc
    mov rdi,[rsp+16]
    call lean_inc
    mov rcx,[rsp]
    mov rdi,[rcx+8]
    mov rsi,[rsp+16]
    mov rdx,[rsp+24]
    movzx ecx,byte ptr [rcx+40]
    add rsp,40
    jmp lean_expr_mk_forall
.Lbind_fail:
    xor eax,eax
.Lbind_done:
    add rsp,40
    ret
.Lapp:
    sub rsp,40
    mov [rsp],rdi
    mov [rsp+8],rsi
    mov rdi,[rdi+8]
    call .Ltype_head
    test rax,rax
    jz .Lapp_done
    mov [rsp+16],rax
    cmp byte ptr [rax+7],7
    jne .Lapp_fail
    mov rdi,[rsp]
    mov rdi,[rdi+16]
    mov rsi,[rsp+8]
    call .Linfer
    test rax,rax
    jz .Lapp_fail
    mov [rsp+24],rax
    mov rsi,[rsp+16]
    mov rsi,[rsi+16]
    mov rdi,rax
    mov rdx,[rsp+8]
    call .Lequal
    mov [rsp+32],eax
    mov rdi,[rsp+24]
    call lean_dec
    cmp dword ptr [rsp+32],0
    je .Lapp_fail
    mov rdi,[rsp+16]
    mov rdi,[rdi+24]
    mov rsi,[rsp]
    mov rsi,[rsi+16]
    call lean_expr_instantiate1
    jmp .Lapp_release
.Lapp_fail:
    xor eax,eax
.Lapp_release:
    mov [rsp+24],rax
    mov rdi,[rsp+16]
    call lean_dec
    mov rax,[rsp+24]
.Lapp_done:
    add rsp,40
    ret
.Llet:
    sub rsp,40
    mov [rsp],rdi
    mov [rsp+8],rsi
    mov rdi,[rdi+16]
    call .Lsort_of
    test eax,eax
    js .Lbind_fail
    mov rdi,[rsp]
    mov rdi,[rdi+24]
    mov rsi,[rsp+8]
    call .Linfer
    test rax,rax
    jz .Lbind_done
    mov [rsp+16],rax
    mov rdi,rax
    mov rsi,[rsp]
    mov rsi,[rsi+16]
    mov rdx,[rsp+8]
    call .Lequal
    mov [rsp+24],eax
    mov rdi,[rsp+16]
    call lean_dec
    cmp dword ptr [rsp+24],0
    je .Lbind_fail
    mov rdi,[rsp]
    mov rsi,[rdi+24]
    mov rdi,[rdi+32]
    call lean_expr_instantiate1
    mov [rsp+16],rax
    mov rdi,rax
    mov rsi,[rsp+8]
    call .Linfer
    jmp .Lapp_release
# A conservative rule for open levels. Compare rigid parameters by full
# names, including numeric suffixes. Do not identify unrelated universes
# based on the cached 32-bit hash or their common symbolic classification.
.Llevel_structural:
    guard .Lno
    cmp rdi,rsi
    je .Lyes
    test dil,1
    jnz .Lno
    test sil,1
    jnz .Lno
    movzx eax,byte ptr [rdi+7]
    cmp al,[rsi+7]
    jne .Lno
    cmp eax,4
    je .Lparameter_names
    cmp eax,1
    je .Lsame_succ
    sub rsp,24
    mov rax,[rdi+16]
    mov [rsp],rax
    mov rax,[rsi+16]
    mov [rsp+8],rax
    mov rdi,[rdi+8]
    mov rsi,[rsi+8]
    call .Llevel_structural
    mov rdi,[rsp]
    mov rsi,[rsp+8]
    add rsp,24
    test eax,eax
    jz .Lno
    jmp .Llevel_structural
.Lsame_succ:
    mov rdi,[rdi+8]
    mov rsi,[rsi+8]
    jmp .Llevel_structural
.Lparameter_names:
    mov rdi,[rdi+8]
    mov rsi,[rsi+8]
    jmp lean_asm_name_eq_structural
.include "lean4/core-level.inc"
.include "lean4/core-unit.inc"
.include "lean4/core-record.inc"
.ifdef STRUCTURE_CHECK
.include "lean4/core-structure.inc"
.endif
.include "lean4/core-product.inc"
.include "lean4/core-indexed.inc"
.section .note.GNU-stack,"",@progbits
