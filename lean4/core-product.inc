# SPDX-License-Identifier: Apache-2.0
# Products and lifts have no indices or recursive fields. The cache reader
# checks the sorts, constructor, projections and dependent eliminator.
# Only those instances have a nonzero IX_FORM.

# Return the canonical projection name shared by all universe instances
# of this family in this particular module. Mirror .Lss_projection_key.
# Input RDI: IX_* instance. Output RAX: borrowed name, or null.
.Lproduct_key:
    mov r8,[rbp+16]
    test r8,r8
    jz .Lno
    mov r9,[r8]
    add r8,8
.Lproduct_key_loop:
    test r9,r9
    jz .Lno
    guard .Lno
    cmp qword ptr [r8+REC_POLY],0
    je .Lproduct_key_next
    mov rax,[rdi+IX_VIEW]
    cmp rax,[r8+REC_VIEW]
    jne .Lproduct_key_next
    mov rax,[rdi+IX_NAME]
    cmp rax,[r8+REC_NAME]
    jne .Lproduct_key_next
    mov rax,[r8+REC_TYPE]
    mov rax,[rax+8]
    ret
.Lproduct_key_next:
    add r8,REC_BYTES
    dec r9
    jmp .Lproduct_key_loop

# Construct one projection from a borrowed name, field ordinal and subject.
.Lproduct_proj:
    sub rsp,24
    mov [rsp],rdi
    mov [rsp+8],rsi
    mov [rsp+16],rdx
    call lean_inc
    mov rdi,[rsp+16]
    call lean_inc
    mov rdi,[rsp]
    mov rsi,[rsp+8]
    lea rsi,[rsi*2+1]
    mov rdx,[rsp+16]
    add rsp,24
    jmp lean_expr_mk_proj

# RDX = rec A [B] M f, RSI = z, RCX = checked saturated rule.
# Eliminate z by applying f to the projections, even for a variable z.
# Constructor subjects reduce through the ordinary projection machinery.
.Lproduct_reduce:
    sub rsp,40
    mov [rsp],rsi
    mov rax,[rdx+16]
    mov [rsp+8],rax
    mov rdi,[rcx+J_FAMILY]
    mov rax,[rdi+IX_FIELDS]
    shr rax,1
    mov [rsp+16],rax
    call .Lproduct_key
    test rax,rax
    jz .Lproduct_reduce_done
    mov [rsp+24],rax
.Lproduct_start:
    mov qword ptr [rsp+32],0
    mov rdi,[rsp+8]
    call lean_inc
.Lproduct_apply:
    mov rdi,[rsp+24]
    mov rsi,[rsp+32]
    mov rdx,[rsp]
    call .Lproduct_proj
    mov rsi,rax
    mov rdi,[rsp+8]
    call lean_expr_mk_app
    mov [rsp+8],rax
    inc qword ptr [rsp+32]
    mov rcx,[rsp+32]
    cmp rcx,[rsp+16]
    jb .Lproduct_apply
.Lproduct_reduce_done:
    add rsp,40
    ret

# RDX = rec n M f, RSI = z, RAX = checked branch descriptor.
# Build f z.0 z.1 even when z is neutral. Before introducing either
# projection, check the entire family head and the actual parameter n.
.Lbound_reduce:
    sub rsp,40
    mov [rsp],rsi
    mov rdi,[rdx+16]
    mov [rsp+8],rdi
    mov rax,[rax+BR_TYPE]
    mov [rsp+16],rax
    mov rdx,[rdx+8]
    mov rdx,[rdx+8]
    mov rdx,[rdx+16]
    mov [rsp+24],rdx
    mov rdi,rsi
    mov rsi,[rbp+40]
    call .Ltype_head
    test rax,rax
    jz .Lproduct_reduce_done
    mov [rsp+32],rax
    mov rdi,rax
    mov rsi,[rsp+16]
    mov ecx,1
    xor edx,edx
    call .Lrecord_arg
    test rax,rax
    jz .Lbound_stuck
    mov rdi,rax
    mov rsi,[rsp+24]
    mov rdx,[rbp+40]
    call .Lequal
    test eax,eax
    jz .Lbound_stuck
    mov rdi,[rsp+32]
    call lean_dec
    mov rax,[rsp+16]
    mov rax,[rax+8]
    mov [rsp+24],rax
    mov qword ptr [rsp+16],2
    jmp .Lproduct_start
.Lbound_stuck:
    mov rdi,[rsp+32]
    call lean_dec
    xor eax,eax
    jmp .Lproduct_reduce_done

# Recognize only a saturated constructor. No identity is inferred from
# an arity, type name, or unverified projection alone.
.Lproduct_ctor:
    xor ecx,ecx
.Lproduct_spine:
    cmp byte ptr [rdi+7],5
    jne .Lproduct_head
    cmp ecx,4
    jae .Lno
    inc ecx
    mov rdi,[rdi+8]
    jmp .Lproduct_spine
.Lproduct_head:
    cmp byte ptr [rdi+7],4
    jne .Lno
    cmp ecx,2
    jb .Lno
    mov rax,[rbp+16]
    mov r8,[rax]
    add rax,8
.Lproduct_scan:
    test r8,r8
    jz .Lno
    guard .Lno
    cmp [rax+REC_CTOR],rdi
    je .Lproduct_found
    add rax,REC_BYTES
    dec r8
    jmp .Lproduct_scan
.Lproduct_found:
    mov rdx,[rax+REC_POLY]
    test rdx,rdx
    jz .Lproduct_bound
    cmp qword ptr [rdx+IX_FORM],0
    je .Lno
    jmp .Lproduct_arity
.Lproduct_bound:
    # Only the verified one-constructor schema with explicit eta and
    # projection flags is eligible. Other record formats are unchanged.
    mov rdx,[rax+REC_REFLECT]
    test rdx,rdx
    jz .Lno
    cmp qword ptr [rdx+BR_SHAPE],BR_BOUND
    jne .Lno
    cmp qword ptr [rax+REC_PARAMS],1
    jne .Lno
    cmp qword ptr [rax+REC_FIELDS],2
    jne .Lno
.Lproduct_arity:
    mov rdx,[rax+REC_PARAMS]
    add rdx,[rax+REC_FIELDS]
    cmp rdx,rcx
    jne .Lno
    ret

# Try structure eta only when exactly one side is a full constructor.
# Check the subject type independently and compare both instantiated
# types, then compare every field with the matching projection. These
# recursive comparisons use the same context, stack and fuel as .Lequal.
.Lproduct_eta:
    guard .Lno
    cmp qword ptr [rbp+16],0
    je .Lno
    sub rsp,72
    mov [rsp],rdi
    mov [rsp+8],rsi
    mov [rsp+16],rdx
    call .Lproduct_ctor
    mov [rsp+24],rax
    mov rdi,[rsp+8]
    call .Lproduct_ctor
    cmp qword ptr [rsp+24],0
    jne .Lproduct_left
    test rax,rax
    jz .Lproduct_false
    mov [rsp+24],rax
    mov rcx,[rsp]
    mov rdx,[rsp+8]
    mov [rsp],rdx
    mov [rsp+8],rcx
    jmp .Lproduct_instance
.Lproduct_left:
    test rax,rax
    jnz .Lproduct_false
.Lproduct_instance:
    mov rdi,[rsp+8]
    mov rsi,[rsp+16]
    call .Ltype_head
    test rax,rax
    jz .Lproduct_false
    mov [rsp+32],rax
    mov rdi,rax
    mov rsi,[rsp+24]
    xor edx,edx
    cmp qword ptr [rsi+REC_POLY],0
    je .Lproduct_bound_type
    mov ecx,REC_TYPE
    call .Lproj_instance
    mov rcx,[rsp+24]
    cmp rax,[rcx+REC_POLY]
    jne .Lproduct_type_fail
    jmp .Lproduct_compare
.Lproduct_bound_type:
    # .Lproj_instance can return null on failure. The closed case
    # needs a positive match of the complete monomorphic type spine.
    mov rsi,[rsi+REC_TYPE]
    mov ecx,1
    call .Lrecord_arg
    test rax,rax
    jz .Lproduct_type_fail
.Lproduct_compare:
    mov rdi,[rsp]
    mov rsi,[rsp+16]
    call .Ltype_head
    test rax,rax
    jz .Lproduct_type_fail
    mov [rsp+40],rax
    mov rdi,rax
    mov rsi,[rsp+32]
    mov rdx,[rsp+16]
    call .Lequal
    mov [rsp+48],eax
    mov rdi,[rsp+40]
    call lean_dec
    mov rdi,[rsp+32]
    call lean_dec
    cmp dword ptr [rsp+48],0
    je .Lproduct_false
    mov rcx,[rsp+24]
    mov rax,[rcx+REC_FIELDS]
    mov [rsp+40],rax
    mov rdi,[rcx+REC_POLY]
    test rdi,rdi
    jz .Lproduct_bound_key
    call .Lproduct_key
    test rax,rax
    jz .Lproduct_false
    jmp .Lproduct_key_ready
.Lproduct_bound_key:
    mov rax,[rcx+REC_TYPE]
    mov rax,[rax+8]
.Lproduct_key_ready:
    mov [rsp+32],rax
.Lproduct_eta_field:
    dec qword ptr [rsp+40]
    mov rdi,[rsp+32]
    mov rsi,[rsp+40]
    mov rdx,[rsp+8]
    call .Lproduct_proj
    mov [rsp+48],rax
    mov rcx,[rsp]
    mov rdx,[rcx+8]
    mov [rsp],rdx
    mov rdi,[rcx+16]
    mov rsi,rax
    mov rdx,[rsp+16]
    call .Lequal
    mov [rsp+56],eax
    mov rdi,[rsp+48]
    call lean_dec
    mov eax,[rsp+56]
    test eax,eax
    jz .Lproduct_false
    cmp qword ptr [rsp+40],0
    jne .Lproduct_eta_field
    add rsp,72
    ret
.Lproduct_type_fail:
    mov rdi,[rsp+32]
    call lean_dec
.Lproduct_false:
    add rsp,72
    jmp .Lno
