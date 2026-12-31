# SPDX-License-Identifier: Apache-2.0
# Recognize a small family of inductive declarations by shape, not name.
#   S : Prop -> ... -> Prop
#   C : forall p_1 ... p_n : Prop, F_1 -> ... -> F_k -> S p_1 ... p_n
#   F ::= p_i | (p_i -> p_j)
# Zero constructors (empty predicates) and zero fields are allowed.
# No indices, recursive occurrences, nested inductives, mutual families,
# non-Prop parameters, universe parameters or dependent fields are admitted.
# A descriptor is committed only after checking all of the stored signatures
# and constructing fresh native types rather than trusting cached Expr.Data.

# RSI = serialized singleton list. Return a non-scalar element or zero.
.Lsingleton_ptr:
    sub rsp,8
    mov rdi,r14
    mov edx,24
    call mathlib_olean_object
    test rax,rax
    jz .Lone_done
    cmp word ptr [rax+4],24
    jne .Lone_bad
    cmp word ptr [rax+6],0x0102
    jne .Lone_bad
    cmp qword ptr [rax+16],1
    jne .Lone_bad
    mov rax,[rax+8]
    test al,1
    jz .Lone_done
.Lone_bad:
    xor eax,eax
.Lone_done:
    add rsp,8
    ret

# Look up a checked expression node. R8, R9 are local loop variables.
# mathlib_olean_object preserves these; no other calls occur in the loops.
.macro rec_expr tag,fields,bytes
    mov rdi,r14
    mov edx,\bytes
.ifdef CACHE_V5
    .if \tag==7
        mov edx,41
    .endif
.endif
    call mathlib_olean_object
    test rax,rax
    jz .Lschema_bad
    cmp word ptr [rax+4],dx
    jne .Lschema_bad
    cmp word ptr [rax+6],((\tag)<<8)|(\fields)
    jne .Lschema_bad
.endm
.macro rec_pi
    mov rsi,rbx
    rec_expr 7,3,48
    cmp byte ptr [rax+40],3
    ja .Lschema_bad
    mov rbx,[rax+24]
    mov rsi,[rax+16]
.endm
.macro rec_prop
    rec_expr 3,1,24
    cmp qword ptr [rax+8],1
    jne .Lschema_bad
.endm
.macro rec_parameters
    xor r8d,r8d
1:  cmp r8,[r13+REC_PARAMS]
    jae 2f
    rec_pi
    rec_prop
    inc r8
    jmp 1b
2:
.endm

# A field reference must point past the preceding fields and, for an arrow
# result, past its local binder. Only the original Prop parameters may occur.
.macro rec_param extra
    rec_expr 0,1,24
    mov rcx,[rax+8]
    shr rcx,1
    jnc .Lschema_bad
    sub rcx,r8
    jc .Lschema_bad
.if \extra
    sub rcx,1
    jc .Lschema_bad
.endif
    cmp rcx,[r13+REC_PARAMS]
    jae .Lschema_bad
.endm

# RDI = mapped, checked info. R14 is the module view.
# Return a borrowed canonical type or constructor symbol and its descriptor
# in RDX, or null. The descriptor is also used to validate eliminators.
.Lrecord_symbol:
    push rbp
    push rbx
    push r12
    push r13
    sub rsp,24
    mov rbp,rdi
    call .Lparts
    test rax,rax
    jz .Lschema_bad
    cmp qword ptr [rdx+16],1
    jne .Lschema_bad
    mov rcx,[rdx+8]
    mov [rsp],rcx                       # requested name
    cmp byte ptr [rbp+7],5
    je .Lrecord_type
    cmp byte ptr [rbp+7],6
    jne .Lschema_bad
    mov rsi,[rax+16]                    # parent of a constructor
    call .Lunique_member
    test rax,rax
    jz .Lschema_bad
    cmp byte ptr [rax+7],5
    jne .Lschema_bad
    mov rdi,rax
    call .Lparts
    test rax,rax
    jz .Lschema_bad
    cmp qword ptr [rdx+16],1
    jne .Lschema_bad
.Lrecord_type:
    mov r12,rax
    mov rbx,[rdx+24]
    mov r8,[rdx+8]
    lea r13,[rip+.Lrecords+8]
    mov r9,[rip+.Lrecords]
.Lrecord_cached:
    test r9,r9
    jz .Lrecord_new
    cmp [r13+REC_VIEW],r14
    jne .Lrecord_advance
    cmp [r13+REC_NAME],r8
    je .Lrecord_pick
.Lrecord_advance:
    add r13,REC_BYTES
    dec r9
    jmp .Lrecord_cached
.Lrecord_new:
.ifdef STRUCTURE_CHECK
    st_reserved r8,.Lschema_bad
.endif
    cmp qword ptr [rip+.Lrecords],REC_LIMIT
    jae .Lschema_bad
    mov [r13+REC_NAME],r8
    mov [r13+REC_VIEW],r14
    mov qword ptr [r13+REC_REFLECT],0
    mov qword ptr [r13+REC_POLY],0
    mov qword ptr [r13+REC_CTOR_NAME],0
    mov qword ptr [r13+REC_CTOR],0
    mov qword ptr [r13+REC_FIELDS],0
    cmp qword ptr [r12+24],1           # no indices
    jne .Lschema_bad
    cmp qword ptr [r12+48],1           # no nested inductives
    jne .Lschema_bad
    cmp word ptr [r12+56],0            # non-recursive and safe
    jne .Lschema_bad
    cmp byte ptr [r12+58],0            # v2 reflexive / v5 impredicative flag
    jne .Lschema_bad
    mov rcx,[r12+16]
    shr rcx,1
    jnc .Lschema_bad
    cmp rcx,REC_ARITY
    ja .Lschema_bad
    mov [r13+REC_PARAMS],rcx
    mov rsi,[r12+32]
    call .Lsingleton_ptr
    cmp rax,[r13+REC_NAME]             # singleton mutual block
    jne .Lschema_bad
    rec_parameters
    mov rsi,rbx
    rec_prop

    mov rsi,[r12+40]
    cmp rsi,1
    jne .Lrecord_singleton
.ifdef CACHE_V5
    cmp dword ptr [r12+59],0x01000000  # empty: large elimination only
    jne .Lschema_bad
.endif
    jmp .Lrecord_build
.Lrecord_singleton:
    call .Lsingleton_ptr
    test rax,rax
    jz .Lschema_bad
    mov [r13+REC_CTOR_NAME],rax
    mov rsi,rax
    call .Lunique_member
    test rax,rax
    jz .Lschema_bad
    cmp byte ptr [rax+7],6
    jne .Lschema_bad
    mov rdi,rax
    call .Lparts
    test rax,rax
    jz .Lschema_bad
    mov rcx,[rdx+8]
    cmp rcx,[r13+REC_CTOR_NAME]
    jne .Lschema_bad
    cmp qword ptr [rdx+16],1
    jne .Lschema_bad
    mov rbx,[rdx+24]
    mov rcx,[rax+16]
    cmp rcx,[r13+REC_NAME]
    jne .Lschema_bad
    cmp qword ptr [rax+24],1           # constructor index 0
    jne .Lschema_bad
    mov rcx,[rax+32]
    cmp rcx,[r12+16]
    jne .Lschema_bad
    cmp byte ptr [rax+48],0
    jne .Lschema_bad
    mov rcx,[rax+40]
    shr rcx,1
    jnc .Lschema_bad
    cmp rcx,REC_ARITY
    ja .Lschema_bad
    mov [r13+REC_FIELDS],rcx
.ifdef CACHE_V5
    # Projections, eta and large elimination. K iff there are no fields.
    xor edx,edx
    test rcx,rcx
    sete dl
    or edx,0x01010100
    cmp [r12+59],edx
    jne .Lschema_bad
.endif
    rec_parameters
    xor r8d,r8d
.Lrecord_fields:
    cmp r8,[r13+REC_FIELDS]
    jae .Lrecord_result
    rec_pi
    mov byte ptr [r13+REC_ARROW+r8],0
    mov rdi,r14
    mov edx,8
    call mathlib_olean_object
    test rax,rax
    jz .Lschema_bad
    cmp byte ptr [rax+7],7
    jne .Lplain_field
    rec_expr 7,3,48
    cmp byte ptr [rax+40],3
    ja .Lschema_bad
    mov rcx,[rax+24]
    mov [rsp+8],rcx
    mov rsi,[rax+16]
    rec_param 0
    inc ecx
    mov [r13+REC_ARROW+r8],cl
    mov rsi,[rsp+8]
    rec_param 1
    jmp .Lfield_type
.Lplain_field:
    rec_param 0
.Lfield_type:
    mov [r13+REC_MAP+r8],cl
    inc r8
    jmp .Lrecord_fields
.Lrecord_result:
    xor r8d,r8d
.Lrecord_result_args:
    cmp r8,[r13+REC_PARAMS]
    jae .Lrecord_result_head
    mov rsi,rbx
    rec_expr 5,2,32
    mov rbx,[rax+8]
    mov rsi,[rax+16]
    rec_expr 0,1,24
    mov rcx,[r13+REC_FIELDS]
    add rcx,r8
    lea rcx,[rcx*2+1]
    cmp [rax+8],rcx                    # exactly the declared parameter order
    jne .Lschema_bad
    inc r8
    jmp .Lrecord_result_args
.Lrecord_result_head:
    mov rsi,rbx
    rec_expr 4,2,32
    cmp qword ptr [rax+16],1
    jne .Lschema_bad
    mov rcx,[rax+8]
    cmp rcx,[r13+REC_NAME]
    jne .Lschema_bad

.Lrecord_build:
    mov edi,1
    call lean_expr_mk_sort
    mov r12,rax
    call .Lwrap_parameters
    mov rdi,r12
    call .Linsert_global
    test rax,rax
    jz .Lschema_bad
    mov [r13+REC_TYPE],rax
    cmp qword ptr [r13+REC_CTOR_NAME],0
    je .Lrecord_ready_to_use
    mov r12,rax
    mov rdi,rax
    call lean_inc
    mov rbx,[r13+REC_PARAMS]
.Lrecord_mk_result:
    test rbx,rbx
    jz .Lrecord_mk_fields
    dec rbx
    mov rdi,[r13+REC_FIELDS]
    add rdi,rbx
    lea rdi,[rdi*2+1]
    call lean_expr_mk_bvar
    mov rsi,rax
    mov rdi,r12
    call lean_expr_mk_app
    mov r12,rax
    jmp .Lrecord_mk_result
.Lrecord_mk_fields:
    mov rbx,[r13+REC_FIELDS]
.Lrecord_mk_field:
    test rbx,rbx
    jz .Lrecord_mk_params
    dec rbx
    movzx edi,byte ptr [r13+REC_MAP+rbx]
    add rdi,rbx
    cmp byte ptr [r13+REC_ARROW+rbx],0
    je .Lfield_variable
    inc rdi                           # under one extra binder for an arrow
.Lfield_variable:
    lea rdi,[rdi*2+1]
    call lean_expr_mk_bvar
    movzx edi,byte ptr [r13+REC_ARROW+rbx]
    test edi,edi
    jz .Lfield_domain
    mov [rsp+8],rax
    lea rdi,[rdi+rbx-1]
    lea rdi,[rdi*2+1]
    call lean_expr_mk_bvar
    mov rsi,rax
    mov edi,1
    mov rdx,[rsp+8]
    xor ecx,ecx
    call lean_expr_mk_forall
.Lfield_domain:
    mov rsi,rax
    mov edi,1
    mov rdx,r12
    xor ecx,ecx
    call lean_expr_mk_forall
    mov r12,rax
    jmp .Lrecord_mk_field
.Lrecord_mk_params:
    call .Lwrap_parameters
    mov rdi,r12
    call .Linsert_global
    test rax,rax
    jz .Lschema_bad
    mov [r13+REC_CTOR],rax
.Lrecord_ready_to_use:
    inc qword ptr [rip+.Lrecords]
.Lrecord_pick:
    mov rdx,r13
    mov rax,[r13+REC_TYPE]
    cmp byte ptr [rbp+7],5
    je .Lrecord_done
    mov rcx,[rsp]
    cmp rcx,[r13+REC_CTOR_NAME]
    jne .Lschema_bad
    mov rax,[r13+REC_CTOR]
    jmp .Lrecord_done
.Lschema_bad:
    xor eax,eax
.Lrecord_done:
    add rsp,24
    pop r13
    pop r12
    pop rbx
    pop rbp
    ret

# Internal builder: wrap the owned type in R12 in the Prop parameters in R13.
.Lwrap_parameters:
    push rbx
    mov rbx,[r13+REC_PARAMS]
.Lwrap_next:
    test rbx,rbx
    jz .Lwrap_done
    dec rbx
    mov edi,1
    call lean_expr_mk_sort
    mov rsi,rax
    mov edi,1
    mov rdx,r12
    xor ecx,ecx
    call lean_expr_mk_forall
    mov r12,rax
    jmp .Lwrap_next
.Lwrap_done:
    pop rbx
    ret
