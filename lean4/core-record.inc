# SPDX-License-Identifier: Apache-2.0
# Field projection for checked, nonrecursive records.
# No structure names or constructor signatures are built into the kernel.
# The trusted table is populated only after checking the two telescopes.

# Borrowed projection -> RAX descriptor, RDX field number, or null.
.Ldescriptor:
    mov r8,[rbp+16]
    test r8,r8
    jz .Lno
    mov rdx,[rdi+16]
    shr rdx,1
    jnc .Lno
    mov rcx,[rdi+8]
    mov r9,[r8]
    add r8,8
.Ldescriptor_next:
    test r9,r9
    jz .Lno
    guard .Lno
    mov rax,[r8+REC_TYPE]
    cmp rcx,[rax+8]                  # canonical, owned internal name
    je .Ldescriptor_found
    add r8,REC_BYTES
    dec r9
    jmp .Ldescriptor_next
.Ldescriptor_found:
    cmp rdx,[r8+REC_FIELDS]
    jae .Lno
    mov rax,r8
    ret

# RDI is a borrowed fully applied head, RSI its required canonical constant.
# RCX is the required arity. RDX counts backwards from the last argument.
# Return the selected borrowed argument only after validating the entire spine.
.Lrecord_arg:
    xor eax,eax
    cmp rdx,rcx
    jae .Lno
.Lrecord_spine:
    guard .Lno
    cmp byte ptr [rdi+7],5
    jne .Lno
    test rdx,rdx
    cmovz rax,[rdi+16]
    dec rdx
    mov rdi,[rdi+8]
    dec rcx
    jnz .Lrecord_spine
    cmp rdi,rsi
    jne .Lno
    ret

# The type of a projection is a parameter, or a nondependent implication
# between two parameters. A codomain from the surrounding context must be
# lifted over the fresh arrow binder, even when it contains loose variables.
.Linfer_projection:
    sub rsp,40
    mov [rsp],rdi
    call .Ldescriptor
    test rax,rax
    jz .Lproj_infer_done
    mov [rsp+8],rax
    cmp qword ptr [rax+REC_POLY],0
    jne .Lproj_poly
    cmp qword ptr [rax+REC_REFLECT],0
    jne .Lproj_reflect
    movzx ecx,byte ptr [rax+REC_MAP+rdx]
    mov [rsp+16],rcx
    movzx ecx,byte ptr [rax+REC_ARROW+rdx]
    mov [rsp+24],rcx
    mov rdi,[rdi+24]
    call .Ltype_head
    test rax,rax
    jz .Lproj_infer_done
    mov [rsp],rax
    mov rdi,rax
    mov rsi,[rsp+8]
    mov rcx,[rsi+REC_PARAMS]
    mov rsi,[rsi+REC_TYPE]
    mov rdx,[rsp+16]
    call .Lrecord_arg
    mov [rsp+16],rax
    test rax,rax
    jz .Lproj_release
    mov rdx,[rsp+24]
    test rdx,rdx
    jz .Lproj_plain
    dec rdx
    mov rdi,[rsp]
    mov rsi,[rsp+8]
    mov rcx,[rsi+REC_PARAMS]
    mov rsi,[rsi+REC_TYPE]
    call .Lrecord_arg
    test rax,rax
    jz .Lproj_missing
    mov [rsp+32],rax
    mov rdi,rax
    call lean_inc
    mov rdi,[rsp+16]
    mov esi,1
    mov edx,3
    call lean_expr_lift_loose_bvars
    mov rdx,rax
    mov rsi,[rsp+32]
    mov edi,1
    xor ecx,ecx
    call lean_expr_mk_forall
.Lproj_missing:
    mov [rsp+16],rax
    jmp .Lproj_release
.Lproj_plain:
    mov rdi,rax
    call lean_inc
.Lproj_release:
    mov rdi,[rsp]
    call lean_dec
    mov rax,[rsp+16]
.Lproj_infer_done:
    add rsp,40
    ret

# RDI is the concrete head, RSI a stable projection descriptor, RCX
# REC_TYPE or REC_CTOR. Different universes have different constant keys.
# The descriptor's original module and name must also match exactly.
.Lproj_instance:
    mov r8,[rbp+16]
    mov r9,[r8]
    add r8,8
.Lproj_instance_next:
    test r9,r9
    jz .Lno
    guard .Lno
    cmp [r8+rcx],rdi
    jne .Lproj_instance_skip
    mov rax,[r8+REC_VIEW]
    cmp rax,[rsi+REC_VIEW]
    jne .Lno
    mov rax,[r8+REC_NAME]
    cmp rax,[rsi+REC_NAME]
    jne .Lno
    mov rax,[r8+REC_POLY]
    ret
.Lproj_instance_skip:
    add r8,REC_BYTES
    dec r9
    jmp .Lproj_instance_next

.Lproj_poly:
    mov rdi,[rdi+24]
    call .Ltype_head
    test rax,rax
    jz .Lproj_infer_done
    mov [rsp],rax
    mov qword ptr [rsp+16],0
    cmp byte ptr [rax+7],5
    jne .Lproj_release
    mov rdi,[rax+8]
    mov rsi,[rsp+8]
    mov ecx,REC_TYPE
    call .Lproj_instance
    test rax,rax
    jz .Lproj_release
    mov rdi,[rax+IX_DOMAIN]
    mov rsi,[rsp]
    mov rsi,[rsi+16]                   # instantiate A, lifting it under both binders
    call lean_expr_instantiate1
    jmp .Lproj_missing

# A decision record D P carries x : B and h : F x P. Check even the
# first field against the complete D P spine. For the second field use
# the first projection of this same subject, including on neutral terms.
.Lproj_reflect:
    mov [rsp+24],rdx
    mov [rsp+32],rdi
    mov rdi,[rdi+24]
    call .Ltype_head
    test rax,rax
    jz .Lproj_infer_done
    mov [rsp],rax
    mov rdi,rax
    mov rsi,[rsp+8]
    mov rsi,[rsi+REC_TYPE]
    mov ecx,1
    xor edx,edx
    call .Lrecord_arg
    mov [rsp+16],rax
    test rax,rax
    jz .Lproj_release
    mov rdi,[rsp+8]
    mov rdi,[rdi+REC_REFLECT]
    mov [rsp+8],rdi
    cmp qword ptr [rsp+24],0
    jne .Lproj_evidence
    mov rax,[rdi+BR_DATA]
    mov [rsp+16],rax
    jmp .Lproj_plain
.Lproj_evidence:
    mov rdi,[rsp+32]
    mov rdi,[rdi+8]
    call lean_inc
    mov rdi,[rsp+32]
    mov rdi,[rdi+24]
    call lean_inc
    mov rdi,[rsp+32]
    mov rdx,[rdi+24]
    mov rdi,[rdi+8]
    mov esi,1                          # tagged Nat 0
    call lean_expr_mk_proj
    mov [rsp+32],rax
    mov rdi,[rsp+8]
    mov rdi,[rdi+BR_PRED]
    call lean_inc
    mov rdi,[rsp+8]
    mov rdi,[rdi+BR_PRED]
    mov rsi,[rsp+32]
    call lean_expr_mk_app
    mov [rsp+32],rax
    mov rdi,[rsp+16]
    call lean_inc
    mov rdi,[rsp+32]
    mov rsi,[rsp+16]
    call lean_expr_mk_app
    jmp .Lproj_missing

# Iota reduction on the registered constructor only. A projection on a
# variable or another neutral proof stays neutral. Never drop the record type
# from a neutral comparison or conflate two identically shaped structures.
.Lreduce_projection:
    sub rsp,40
    mov [rsp],rdi
    call .Ldescriptor
    test rax,rax
    jz .Lproj_reduce_done
    mov [rsp+8],rax
    mov [rsp+16],rdx
    mov rdi,[rdi+24]
    call .Lwhnf
    test rax,rax
    jz .Lproj_reduce_done
    mov [rsp+24],rax
    mov rdi,rax
    mov rsi,[rsp+8]
    cmp qword ptr [rsi+REC_POLY],0
    jne .Lproj_poly_reduce
    mov rcx,[rsi+REC_FIELDS]
    lea rdx,[rcx-1]
    sub rdx,[rsp+16]
    add rcx,[rsi+REC_PARAMS]
    mov rsi,[rsi+REC_CTOR]
    call .Lrecord_arg
    test rax,rax
    jz .Lproj_neutral
    jmp .Lproj_field
.Lproj_poly_reduce:
    cmp byte ptr [rax+7],5
    jne .Lproj_neutral
    mov rax,[rax+8]
    cmp byte ptr [rax+7],5
    jne .Lproj_neutral
    mov rdi,[rax+8]
    mov ecx,REC_CTOR
    call .Lproj_instance
    test rax,rax
    jz .Lproj_neutral
    mov rax,[rsp+24]
    mov rax,[rax+16]                    # (C.{u} A h).field
.Lproj_field:
    mov rdi,rax
    call .Lwhnf
    jmp .Lproj_drop
.Lproj_neutral:
    mov rdi,[rsp]
    call .Lretain_expr
.Lproj_drop:
    mov [rsp+32],rax
    mov rdi,[rsp+24]
    call lean_dec
    mov rax,[rsp+32]
.Lproj_reduce_done:
    add rsp,40
    ret

.Leq_projection:
    mov rcx,[rdi+8]
    cmp rcx,[rsi+8]
    jne .Leq_both
    mov rcx,[rdi+16]
    cmp rcx,[rsi+16]
    jne .Leq_both
    mov rdx,[rsp+24]
    mov rdi,[rdi+24]
    mov rsi,[rsi+24]
    call .Lequal
    jmp .Leq_both
