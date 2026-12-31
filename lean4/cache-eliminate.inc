# SPDX-License-Identifier: Apache-2.0
# A single, safe, nonrecursive structure recursor can be realized as
#   fun params M minor s => minor s.0 ... s.(k-1).
# Do not add an axiom or any trusted rule to the kernel. Check the
# serialized telescope and reduction rule, then independently check
# this realization at the declared type, rigidly and at the use site.
.equ ER_TYPE,0
.equ ER_LEVELS,8
.equ ER_NAME,16
.equ ER_CNAME,24
.equ ER_PARAMS,32
.equ ER_FIELDS,40
.equ ER_RHS,48
.equ ER_CTOR,56
.equ ER_RULE,64
.equ ER_PI,72
.equ ER_MINOR,80
.equ ER_DOMAIN,88
.equ ER_COUNT,96
.equ ER_SIG,104
.equ ER_KEY,112
.equ ER_DOM,120
.equ ER_FRAME,ER_DOM+8*(ST_MAX_P+3)
.if ER_FRAME & 15
.error "misaligned recursor scratch space"
.endif
.macro er_node word,n
    mov rdi,r14
    mov edx,\n
    call mathlib_olean_object
    test rax,rax
    jz .Ler_bad
    cmp word ptr [rax+4],\n
    jne .Ler_bad
    cmp word ptr [rax+6],\word
    jne .Ler_bad
.endm
.macro er_binder kind,slot
    mov rsi,[r12+\slot]
    er_node \kind,41
    cmp byte ptr [rax+40],3
    ja .Ler_bad
    mov rcx,[rax+24]
    mov [r12+\slot],rcx
    mov rdx,[rax+16]
.endm
.macro er_var reg
    er_node 0x0001,24
    lea rcx,[\reg*2+1]
    cmp [rax+8],rcx
    jne .Ler_bad
.endm
# Match a constant with the parent universe telescope in order. Skip
# precisely the first level parameter, which belongs to the motive.
.macro er_constant slot
    er_node 0x0402,32
    mov rcx,[r12+\slot]
    cmp [rax+8],rcx
    jne .Ler_bad
    mov rsi,[rax+16]
    mov r8d,1
.Ler_level_loop\@:
    cmp r8,[rbp+ARITY]
    jae .Ler_level_end\@
    er_node 0x0102,24
    mov r9,[rax+16]
    mov rsi,[rax+8]
    er_node 0x0401,24
    mov rcx,[rbp+PARAMS+r8*8]
    cmp [rax+8],rcx
    jne .Ler_bad
    mov rsi,r9
    inc r8
    jmp .Ler_level_loop\@
.Ler_level_end\@:
    cmp rsi,1
    jne .Ler_bad
.endm
# RSI points to a fully applied inductive family. The major premise
# has two additional binders (M and minor) compared with the motive.
.macro er_family extra
    xor r8d,r8d
.Ler_param_loop\@:
    cmp r8,[r12+ER_PARAMS]
    jae .Ler_param_end\@
    er_node 0x0502,32
    mov r9,[rax+8]
    mov rsi,[rax+16]
    lea rbx,[r8+\extra]
    er_var rbx
    mov rsi,r9
    inc r8
    jmp .Ler_param_loop\@
.Ler_param_end\@:
    er_constant ER_NAME
.endm

.Ler_symbol:
    cmp qword ptr [rip+.Lchecking_field],0
    jne .Ler_none
    cmp qword ptr [rbp+REQUIRE_RECORD],0
    jne .Ler_none
    mov rax,[rbp+NARGS]
    dec rax
    cmp rax,ST_MAX_U
    ja .Ler_none
    mov rax,[rbp+RESULT_RECORD]
    mov rdx,[rbp+PARENT]
    mov ecx,32
.Ler_parent:
    dec ecx
    jz .Ler_none
    cmp rax,[rdx+RESULT_RECORD]
    jne .Ler_up
    mov r8,[rbp+MODULE]
    cmp r8,[rdx+MODULE]
    je .Ler_none
.Ler_up:
    mov rdx,[rdx+PARENT]
    test rdx,rdx
    jnz .Ler_parent
    mov [rbp+CANDIDATE],ecx
    push rbx
    push r12
    push r13
    sub rsp,ER_FRAME
    mov r12,rsp
    call .Ldc_probe
    test rax,rax
    jnz .Ler_done
    mov rdi,[rbp+RESULT_RECORD]
    add rdi,[r14+VIEW_MAPPING]
    call .Lparts
    test rax,rax
    jz .Ler_bad
    cmp word ptr [rax+64],0           # no K, no unsafe declaration
    jne .Ler_bad
    cmp qword ptr [rax+32],1          # no indices
    jne .Ler_bad
    cmp qword ptr [rax+40],3          # one motive
    jne .Ler_bad
    cmp qword ptr [rax+48],3          # one minor
    jne .Ler_bad
    mov rcx,[rax+24]
    shr rcx,1
    jnc .Ler_bad
    cmp rcx,ST_MAX_P
    ja .Ler_bad
    mov [r12+ER_PARAMS],rcx
    mov rcx,[rdx+24]
    mov [r12+ER_TYPE],rcx
    mov [r12+ER_PI],rcx
    mov rcx,[rdx+16]
    mov [r12+ER_LEVELS],rcx
    mov r13,rax
    mov rsi,[rax+16]
    call .Lsingleton_ptr
    test rax,rax
    jz .Ler_bad
    mov [r12+ER_NAME],rax
    mov rsi,[r13+56]
    call .Lsingleton_ptr
    test rax,rax
    jz .Ler_bad
    mov rsi,rax
    er_node 0x0003,32
    mov rcx,[rax+16]
    shr rcx,1
    jnc .Ler_bad
    test rcx,rcx
    jz .Ler_bad
    cmp rcx,ST_MAX_F
    ja .Ler_bad
    mov [r12+ER_FIELDS],rcx
    mov rcx,[rax+8]
    mov [r12+ER_CNAME],rcx
    mov rcx,[rax+24]
    mov [r12+ER_RHS],rcx
    mov rsi,[r12+ER_NAME]
    call .Lunique_member
    test rax,rax
    jz .Ler_bad
    cmp byte ptr [rax+7],5
    jne .Ler_bad
    mov rdi,rax
    call .Lparts
    test rax,rax
    jz .Ler_bad
    mov rcx,[rdx+8]
    cmp [r12+ER_NAME],rcx
    jne .Ler_bad
    mov rcx,[rax+16]
    cmp [r13+24],rcx
    jne .Ler_bad
    mov rbx,[rdx+16]
    mov rsi,[rax+40]
    call .Lsingleton_ptr
    test rax,rax
    jz .Ler_bad
    cmp [r12+ER_CNAME],rax
    jne .Ler_bad
    mov rsi,rax
    call .Lunique_member
    test rax,rax
    jz .Ler_bad
    cmp byte ptr [rax+7],6
    jne .Ler_bad
    mov rdi,rax
    call .Lparts
    test rax,rax
    jz .Ler_bad
    mov rcx,[rdx+8]
    cmp [r12+ER_CNAME],rcx
    jne .Ler_bad
    mov rcx,[rax+16]
    cmp [r12+ER_NAME],rcx
    jne .Ler_bad
    mov rcx,[r12+ER_FIELDS]
    lea rcx,[rcx*2+1]
    cmp [rax+40],rcx
    jne .Ler_bad
    mov rcx,[rdx+24]
    mov [r12+ER_CTOR],rcx
    mov rsi,[r12+ER_LEVELS]
    xor r13d,r13d
.Ler_labels:
    er_node 0x0102,24
    mov rsi,[rax+8]
    mov [rbp+PARAMS+r13*8],rsi
    mov rax,[rax+16]
    test r13,r13
    jnz .Ler_tail
    cmp rax,rbx                        # exact parent level list
    jne .Ler_bad
.Ler_tail:
    mov rbx,rax
    xor ecx,ecx
.Ler_unique:
    cmp rcx,r13
    je .Ler_validate_name
    cmp [rbp+PARAMS+rcx*8],rsi
    je .Ler_bad
    inc rcx
    jmp .Ler_unique
.Ler_validate_name:
    mov rdi,r14
    lea rdx,[rip+.Lname_space]
    mov ecx,4096
    call mathlib_olean_name_format
    test eax,eax
    jle .Ler_bad
    inc r13
    mov rsi,rbx
    cmp r13,[rbp+NARGS]
    jb .Ler_labels
    cmp rsi,1
    jne .Ler_bad
    mov [rbp+ARITY],r13
    # Parameters, motive and minor have the same domains in the
    # serialized Pi type and in the sole computation rule.
    xor r13d,r13d
.Ler_prefix:
    er_binder 0x0703,ER_PI
    mov rbx,rdx
    er_binder 0x0603,ER_RHS
    cmp rbx,rdx
    jne .Ler_bad
    cmp r13,[r12+ER_PARAMS]
    je .Ler_motive
    ja .Ler_premise
    er_binder 0x0703,ER_CTOR
    cmp rbx,rdx
    jne .Ler_bad
    inc r13
    jmp .Ler_prefix
.Ler_motive:
    mov rsi,rbx
    er_node 0x0703,41
    cmp byte ptr [rax+40],3
    ja .Ler_bad
    mov rbx,[rax+16]
    mov rsi,[rax+24]
    er_node 0x0301,24
    mov rsi,[rax+8]
    er_node 0x0401,24
    mov rcx,[rbp+PARAMS]
    cmp [rax+8],rcx
    jne .Ler_bad
    mov rsi,rbx
    er_family 0
    inc r13
    jmp .Ler_prefix
.Ler_premise:
    mov [r12+ER_MINOR],rbx
    er_binder 0x0703,ER_PI
    mov rsi,rdx
    er_family 2
    # Major s is #0, the motive is #2.
    mov rsi,[r12+ER_PI]
    er_node 0x0502,32
    mov rbx,[rax+8]
    mov rsi,[rax+16]
    er_node 0x0001,24
    cmp qword ptr [rax+8],1
    jne .Ler_bad
    mov rsi,rbx
    er_node 0x0001,24
    cmp qword ptr [rax+8],5
    jne .Ler_bad
    xor r13d,r13d
.Ler_fields:
    er_binder 0x0703,ER_CTOR
    mov rbx,rdx
.ifdef STRUCTURE_DEFAULT
    # Lean omits autoParam around the domain in both the minor and
    # the rule lambda. Only open a wrapper proved to be the identity
    # on its declared sort with a checked closed syntax argument.
    mov rdi,r14
    mov rsi,rbx
    mov edx,32
    call mathlib_olean_object
    test rax,rax
    jz .Ler_unwrapped
    cmp dword ptr [rax+4],0x05020020
    jne .Ler_unwrapped
    mov rdi,rax
    mov esi,-1
    call .Lap_probe
    test edx,edx
    jz .Ler_unwrapped
    test rax,rax
    jz .Ler_bad
    mov rbx,rax
.Ler_unwrapped:
.endif
    er_binder 0x0703,ER_MINOR
    mov rsi,rdx
    mov rdi,rbx
    mov edx,r13d
    mov ecx,1
    mov r8d,128
    call .Ler_shift
    test eax,eax
    jz .Ler_bad
    er_binder 0x0603,ER_RHS
    mov rsi,rdx
    mov rdi,rbx
    mov edx,r13d
    mov ecx,2
    mov r8d,128
    call .Ler_shift
    test eax,eax
    jz .Ler_bad
    inc r13
    cmp r13,[r12+ER_FIELDS]
    jb .Ler_fields
    # Check M (Ctor params fields) in the minor premise.
    mov rsi,[r12+ER_MINOR]
    er_node 0x0502,32
    mov rsi,[rax+8]
    mov rbx,[rax+16]
    er_var r13
    mov [r12+ER_MINOR],rbx
    # Both Ctor and minor must receive all fields in order. In
    # particular a permutation of fields of the same type is invalid.
    xor r8d,r8d
.Ler_spine:
    mov rsi,[r12+ER_RHS]
    er_node 0x0502,32
    mov rcx,[rax+8]
    mov [r12+ER_RHS],rcx
    mov rsi,[rax+16]
    er_var r8
    mov rsi,[r12+ER_MINOR]
    er_node 0x0502,32
    mov rcx,[rax+8]
    mov [r12+ER_MINOR],rcx
    mov rsi,[rax+16]
    er_var r8
    inc r8
    cmp r8,r13
    jb .Ler_spine
    mov rsi,[r12+ER_RHS]
    er_var r13
    mov rsi,[r12+ER_MINOR]
    xor r8d,r8d
.Ler_arguments:
    cmp r8,[r12+ER_PARAMS]
    jae .Ler_head
    er_node 0x0502,32
    mov r9,[rax+8]
    mov rsi,[rax+16]
    lea rbx,[r13+r8+1]
    er_var rbx
    mov rsi,r9
    inc r8
    jmp .Ler_arguments
.Ler_head:
    er_constant ER_CNAME
    call .Ler_scope
    test rax,rax
    jz .Ler_bad
    mov rdi,rax
    call lean_dec
    mov qword ptr [rbp+SPECIALIZE],1
    call .Ler_scope
    test rax,rax
    jz .Ler_bad
    call .Ldc_save
    jmp .Ler_done
.Ler_bad:
    xor eax,eax
.Ler_done:
    add rsp,ER_FRAME
    pop r13
    pop r12
    pop rbx
    ret
.Ler_none:
    xor eax,eax
    ret

# LC and XC must have distinct lifetimes for rigid and actual levels.
.Ler_scope:
    push qword ptr [rip+.Llc_active]
    mov [rip+.Llc_active],rbp
    mov rax,[rip+.Llc_count]
    mov [rbp+LC_BASE],rax
    mov rax,[rip+.Lxc_count]
    mov [rbp+XC_BASE],rax
    call .Ler_realize
    push rax
    push rdx
    jmp .Llc_release

.Ler_realize:
    push rbx
    mov rdi,[r12+ER_TYPE]
    mov esi,192
    call .Lexpression
    test rax,rax
    jz .Ler_return
    mov [r12+ER_SIG],rax
    xor ebx,ebx
    mov rcx,[r12+ER_PARAMS]
    add rcx,3
    mov [r12+ER_COUNT],rcx
.Ler_collect:
    cmp byte ptr [rax+7],7
    jne .Ler_drop
    mov rdi,[rax+16]
    mov [r12+ER_DOM+rbx*8],rdi
    mov rax,[rax+24]
    inc rbx
    cmp rbx,rcx
    jb .Ler_collect
    # Resolve the head of the final domain by native identity. A
    # similarly named symbol from another declaration is insufficient.
    mov rcx,[r12+ER_PARAMS]
.Ler_base:
    test rcx,rcx
    jz .Ler_select
    cmp byte ptr [rdi+7],5
    jne .Ler_drop
    mov rdi,[rdi+8]
    dec rcx
    jmp .Ler_base
.Ler_select:
    lea rax,[rip+.Lst_items]
    mov rcx,[rip+.Lst_count]
.Ler_search:
    test rcx,rcx
    jz .Ler_old
    cmp [rax+ST_TYPE],rdi
    je .Ler_match
    add rax,ST_SIZE
    dec rcx
    jmp .Ler_search
.Ler_old:
    # A monomorphic family may already have a checked descriptor from
    # the older record verifier. Use the same published key, not a second
    # copy. Indexed and reflected families retain their own eliminators.
    cmp qword ptr [rbp+NARGS],1
    jne .Ler_drop
    lea rax,[rip+.Lrecords+8]
    mov rcx,[rip+.Lrecords]
.Ler_earlier:
    test rcx,rcx
    jz .Ler_drop
    cmp [rax+REC_TYPE],rdi
    je .Ler_traditional
    add rax,REC_BYTES
    dec rcx
    jmp .Ler_earlier
.Ler_traditional:
    cmp qword ptr [rax+REC_POLY],0
    jne .Ler_drop
    cmp qword ptr [rax+REC_REFLECT],0
    jne .Ler_drop
    cmp [rax+REC_VIEW],r14
    jne .Ler_drop
    mov rcx,[r12+ER_NAME]
    cmp [rax+REC_NAME],rcx
    jne .Ler_drop
    mov rcx,[r12+ER_CNAME]
    cmp [rax+REC_CTOR_NAME],rcx
    jne .Ler_drop
    mov rcx,[r12+ER_PARAMS]
    cmp [rax+REC_PARAMS],rcx
    jne .Ler_drop
    mov rcx,[r12+ER_FIELDS]
    cmp [rax+REC_FIELDS],rcx
    jne .Ler_drop
    mov rax,[rax+REC_TYPE]
    jmp .Ler_project_key
.Ler_match:
    cmp [rax+ST_VIEW],r14
    jne .Ler_drop
    mov rcx,[r12+ER_NAME]
    cmp [rax+ST_NAME],rcx
    jne .Ler_drop
    mov rcx,[r12+ER_CNAME]
    cmp [rax+ST_CNAME],rcx
    jne .Ler_drop
    mov rcx,[r12+ER_PARAMS]
    cmp [rax+ST_PARAMS],rcx
    jne .Ler_drop
    mov rcx,[r12+ER_FIELDS]
    cmp [rax+ST_FIELDS],rcx
    jne .Ler_drop
    mov rcx,[rbp+NARGS]
    dec rcx
    cmp [rax+ST_ARITY],rcx
    jne .Ler_drop
    mov rax,[rax+ST_KEY]
.Ler_project_key:
    mov rax,[rax+8]
    mov [r12+ER_KEY],rax
    mov edi,3                       # minor is bvar 1
    call lean_expr_mk_bvar
    mov r13,rax
    xor ebx,ebx
.Ler_project:
    mov rdi,[r12+ER_KEY]
    call lean_inc
    mov edi,1                       # major is bvar 0
    call lean_expr_mk_bvar
    mov rdx,rax
    lea rsi,[rbx*2+1]
    mov rdi,[r12+ER_KEY]
    call lean_expr_mk_proj
    mov rsi,rax
    mov rdi,r13
    call lean_expr_mk_app
    mov r13,rax
    inc rbx
    cmp rbx,[r12+ER_FIELDS]
    jb .Ler_project
    mov rbx,[r12+ER_COUNT]
.Ler_lambda:
    dec rbx
    mov rdi,[r12+ER_DOM+rbx*8]
    call lean_inc
    mov edi,1
    mov rsi,[r12+ER_DOM+rbx*8]
    mov rdx,r13
    xor ecx,ecx
    call lean_expr_mk_lambda
    mov r13,rax
    test rbx,rbx
    jnz .Ler_lambda
    mov rdi,r13
    mov rsi,[r12+ER_SIG]
    call .Lcheck
    cmp eax,1
    je .Ler_release
    mov rdi,r13
    call lean_dec
.Ler_drop:
    xor r13d,r13d
.Ler_release:
    mov rdi,[r12+ER_SIG]
    call lean_dec
    mov rax,r13
.Ler_return:
    pop rbx
    ret
