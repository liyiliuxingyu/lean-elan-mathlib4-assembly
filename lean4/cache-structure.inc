# SPDX-License-Identifier: Apache-2.0
# Optional record reader. No test for the spelling of a class or constructor.
# RBP is the resolved reference frame, R14 the provider view. A request for
# a projection has no universe arguments, and can ONLY select a stable key
# of an already checked instance. The kernel later checks the exact subject.
.text
# Some external domains (for example Int) become available during
# validation of the first instance. Retrying an older schema afterwards
# must never assign a second native constant to the same family. The
# owner is chosen per module and family, before comparing actual levels.
# On a hit only the ordinary telescope path may select or publish an
# instance. It checks all levels, the constructor, and the subject again.
.macro st_reserved key,miss
    mov r10,[rip+.Lst_busy]
.Lst_testing\@:
    test r10,r10
    jz .Lst_known\@
    cmp [r10+ST_VIEW],r14
    jne .Lst_older\@
    cmp [r10+ST_NAME],\key
    je \miss
.Lst_older\@:
    mov r10,[r10+ST_PREV]
    jmp .Lst_testing\@
.Lst_known\@:
    mov r10,[rip+.Lst_count]
    lea r11,[rip+.Lst_items]
.Lst_known_loop\@:
    test r10,r10
    jz .Lst_not_reserved\@
    cmp [r11+ST_VIEW],r14
    jne .Lst_known_next\@
    cmp [r11+ST_NAME],\key
    je \miss
.Lst_known_next\@:
    add r11,ST_SIZE
    dec r10
    jmp .Lst_known_loop\@
.Lst_not_reserved\@:
.endm

# Conversely a family already owned by a legacy reader cannot become a
# telescope just because one request at another level failed validation.
.macro st_exclude table,stride,view,name
    mov r10,[rip+\table]
    lea r11,[rip+\table+8]
.Lst_prior\@:
    test r10,r10
    jz .Lst_not_prior\@
    cmp [r11+\view],r14
    jne .Lst_prior_next\@
    mov rcx,[r12+ST_NAME]
    cmp [r11+\name],rcx
    je .Lst_bad
.Lst_prior_next\@:
    add r11,\stride
    dec r10
    jmp .Lst_prior\@
.Lst_not_prior\@:
.endm

.macro st_node word,n
    mov rdi,r14
    mov edx,\n
    call mathlib_olean_object
    test rax,rax
    jz .Lst_bad
    cmp word ptr [rax+4],\n
    jne .Lst_bad
    cmp word ptr [rax+6],\word
    jne .Lst_bad
.endm
.Lst_symbol:
    cmp qword ptr [rip+.Lchecking_field],0
    jne .Lst_miss
    cmp qword ptr [rbp+REQUIRE_RECORD],1
    ja .Lst_miss
    cmp qword ptr [rbp+NARGS],ST_MAX_U
    ja .Lst_miss
    push rbx
    push r12
    push r13
    sub rsp,ST_FRAME
    mov r12,rsp
    mov [r12+ST_VIEW],r14
    mov qword ptr [r12+ST_KEY],0
    mov rax,[rbp+NARGS]
    mov [r12+ST_ARITY],rax
    mov rdi,[rbp+RESULT_RECORD]
    add rdi,[r14+VIEW_MAPPING]
    call .Lparts
    test rax,rax
    jz .Lst_bad
    mov rcx,[rdx+8]
    mov [r12+ST_WANT],rcx
    cmp qword ptr [rbp+RESULT_KIND],5
    je .Lst_parent
    cmp qword ptr [rbp+RESULT_KIND],6
    jne .Lst_bad
    mov rsi,[rax+16]
    call .Lunique_member
    test rax,rax
    jz .Lst_bad
    cmp byte ptr [rax+7],5
    jne .Lst_bad
    mov rdi,rax
    call .Lparts
    test rax,rax
    jz .Lst_bad
.Lst_parent:
    mov r13,rax
    mov rbx,rdx
    mov rcx,[rdx+8]
    mov [r12+ST_NAME],rcx
    # All nested attempts see this guard, including attempts through
    # ordinary definitions and attempts at another universe instance.
    mov rdx,[rip+.Lst_busy]
    mov [r12+ST_PREV],rdx
.Lst_busy_loop:
    test rdx,rdx
    jz .Lst_search
    cmp [rdx+ST_VIEW],r14
    jne .Lst_parent_guard
    cmp rcx,[rdx+ST_NAME]
    je .Lst_bad
.Lst_parent_guard:
    mov rdx,[rdx+ST_PREV]
    jmp .Lst_busy_loop
.Lst_search:
    mov rdx,[rip+.Lst_count]
    lea r8,[rip+.Lst_items]
.Lst_search_loop:
    test rdx,rdx
    jz .Lst_fresh
    cmp [r8+ST_VIEW],r14
    jne .Lst_skip
    cmp [r8+ST_NAME],rcx
    jne .Lst_skip
    mov rax,[r8+ST_KEY]
    mov [r12+ST_KEY],rax
    cmp qword ptr [rbp+REQUIRE_RECORD],1
    je .Lst_done
    mov rax,[r12+ST_ARITY]
    cmp [r8+ST_ARITY],rax
    jne .Lst_bad
    mov [r12+ST_RAW],rdx
    mov [r12+ST_RAW+8],r8
.Lst_equal:
    test rax,rax
    jz .Lst_return
    dec rax
    mov [r12+ST_RAW+16],rax
    mov rdi,[r8+ST_ARGS+rax*8]
    mov rsi,[rbp+ARGS+rax*8]
    call asm_core_same_level
    mov r8,[r12+ST_RAW+8]
    mov rdx,[r12+ST_RAW]
    mov rcx,[r12+ST_NAME]
    test eax,eax
    jz .Lst_skip
    mov rax,[r12+ST_RAW+16]
    jmp .Lst_equal
.Lst_skip:
    dec rdx
    add r8,ST_SIZE
    jmp .Lst_search_loop
.Lst_fresh:
    st_exclude .Lfamilies,IX_BYTES,IX_VIEW,IX_NAME
    st_exclude .Lrecords,REC_BYTES,REC_VIEW,REC_NAME
    st_exclude .Lbranches,BR_BYTES,BR_VIEW,BR_NAME
    cmp qword ptr [rbp+REQUIRE_RECORD],0
    jne .Lst_bad
    cmp qword ptr [rip+.Lst_count],ST_CAP
    jae .Lst_bad
    mov rcx,[rbp+PARENT]
    mov eax,32
.Lst_bound:
    dec eax
    jz .Lst_bad
    mov rcx,[rcx+PARENT]
    test rcx,rcx
    jnz .Lst_bound
    # No indices, no nesting, nonrecursive, safe, no impredicative
    # exception. Projection, eta, large elimination, no K.
    cmp qword ptr [r13+24],1
    jne .Lst_bad
    cmp qword ptr [r13+48],1
    jne .Lst_bad
    cmp word ptr [r13+56],0
    jne .Lst_bad
    cmp byte ptr [r13+58],0
    jne .Lst_bad
    cmp dword ptr [r13+59],0x01010100
    jne .Lst_bad
    mov rax,[r13+16]
    shr rax,1
    jnc .Lst_bad
    cmp rax,ST_MAX_P
    ja .Lst_bad
    mov [r12+ST_PARAMS],rax
    mov rsi,[r13+32]
    call .Lsingleton_ptr
    cmp rax,[r12+ST_NAME]
    jne .Lst_bad
    mov rsi,[r13+40]
    call .Lsingleton_ptr
    test rax,rax
    jz .Lst_bad
    mov [r12+ST_CNAME],rax
    cmp qword ptr [rbp+RESULT_KIND],6
    jne 1f
    cmp [r12+ST_WANT],rax
    jne .Lst_bad
1:
    mov rsi,rax
    call .Lunique_member
    test rax,rax
    jz .Lst_bad
    cmp byte ptr [rax+7],6
    jne .Lst_bad
    mov rdi,rax
    call .Lparts
    test rax,rax
    jz .Lst_bad
    mov rcx,[rdx+8]
    cmp [r12+ST_CNAME],rcx
    jne .Lst_bad
    mov rcx,[rax+16]
    cmp [r12+ST_NAME],rcx
    jne .Lst_bad
    cmp qword ptr [rax+24],1
    jne .Lst_bad
    mov rcx,[r13+16]
    cmp [rax+32],rcx
    jne .Lst_bad
    cmp byte ptr [rax+48],0
    jne .Lst_bad
    mov rcx,[rax+40]
    shr rcx,1
    jnc .Lst_bad
    test rcx,rcx
    jz .Lst_bad
    cmp rcx,ST_MAX_F
    ja .Lst_bad
    mov [r12+ST_FIELDS],rcx
    add rcx,[r12+ST_PARAMS]
    mov [r12+ST_NUM],rcx
    mov r13,[rdx+24]                   # constructor type
    mov rsi,[rbx+16]
    cmp [rdx+16],rsi                   # exact shared level parameter list
    jne .Lst_bad
    mov rbx,[rbx+24]                   # inductive type
    xor r8d,r8d
.Lst_params:
    cmp r8,[r12+ST_ARITY]
    jae .Lst_params_done
    st_node 0x0102,24
    mov rsi,[rax+8]
    mov [r12+ST_RAW],rsi
    mov rax,[rax+16]
    mov [r12+ST_RAW+8],rax
    mov [r12+ST_RAW+16],r8
    mov rdi,r14
    lea rdx,[rip+.Lname_space]
    mov ecx,4096
    call mathlib_olean_name_format
    test eax,eax
    jle .Lst_bad
    mov r8,[r12+ST_RAW+16]
    mov rsi,[r12+ST_RAW]
    xor ecx,ecx
.Lst_unique:
    cmp rcx,r8
    je .Lst_unique_ok
    cmp [rbp+PARAMS+rcx*8],rsi
    je .Lst_bad
    inc rcx
    jmp .Lst_unique
.Lst_unique_ok:
    mov [rbp+PARAMS+r8*8],rsi
    inc r8
    mov rsi,[r12+ST_RAW+8]
    jmp .Lst_params
.Lst_params_done:
    cmp rsi,1
    jne .Lst_bad
    mov [rbp+ARITY],r8
    xor r8d,r8d
.Lst_pi:
    cmp r8,[r12+ST_NUM]
    jae .Lst_sort
    mov rsi,r13
    st_node 0x0703,41
    cmp byte ptr [rax+40],3
    ja .Lst_bad
    mov r13,[rax+24]
    mov rcx,[rax+16]
    mov [r12+ST_RAW+r8*8],rcx
    cmp r8,[r12+ST_PARAMS]
    jae .Lst_pi_next
    mov rsi,rbx
    st_node 0x0703,41
    cmp byte ptr [rax+40],3
    ja .Lst_bad
    mov rbx,[rax+24]
    mov rcx,[rax+16]
    cmp [r12+ST_RAW+r8*8],rcx          # same serialized parameter domain
    jne .Lst_bad
.Lst_pi_next:
    inc r8
    jmp .Lst_pi
.Lst_sort:
    mov rsi,rbx
    st_node 0x0301,24
    mov rax,[rax+8]
    mov [r12+ST_RLEVEL],rax
    xor r8d,r8d
.Lst_result:
    cmp r8,[r12+ST_PARAMS]
    jae .Lst_head
    mov rsi,r13
    st_node 0x0502,32
    mov r13,[rax+8]
    mov rsi,[rax+16]
    st_node 0x0001,24
    mov rcx,[r12+ST_FIELDS]
    add rcx,r8
    lea rcx,[rcx*2+1]
    cmp rcx,[rax+8]
    jne .Lst_bad
    inc r8
    jmp .Lst_result
.Lst_head:
    mov rsi,r13
    st_node 0x0402,32
    mov rcx,[r12+ST_NAME]
    cmp [rax+8],rcx
    jne .Lst_bad
    mov rsi,[rax+16]
    xor r8d,r8d
.Lst_head_levels:
    cmp r8,[r12+ST_ARITY]
    jae .Lst_form
    st_node 0x0102,24
    mov r13,[rax+16]
    mov rsi,[rax+8]
    st_node 0x0401,24
    mov rcx,[rbp+PARAMS+r8*8]
    cmp [rax+8],rcx
    jne .Lst_bad
    inc r8
    mov rsi,r13
    jmp .Lst_head_levels
.Lst_form:
    cmp rsi,1
    jne .Lst_bad
    mov [rip+.Lst_busy],r12
    # Each validation pass enters a distinct LC/XC scope, even though RBP
    # is the same. Retain no rigid terms when checking the actual levels.
    call .Lst_scope
    test rax,rax
    jz .Lst_finish
    cmp qword ptr [rbp+NARGS],0
    je .Lst_publish
    call .Lst_dispose
    mov qword ptr [rbp+SPECIALIZE],1
    call .Lst_scope
    test rax,rax
    jz .Lst_finish
.Lst_publish:
    cmp qword ptr [rip+.Lst_count],ST_CAP
    jae .Lst_no_space
    cmp qword ptr [rip+.Lnenv],MAX_ENV-2
    ja .Lst_no_space
    mov rdi,[r12+ST_SORT]
    call lean_inc
    mov rdi,[r12+ST_SORT]
    mov rcx,[r12+ST_PARAMS]
    call .Lst_wrap
    mov rdi,rax
    call .Linsert_global
    test rax,rax
    jz .Linternal
    mov [r12+ST_TYPE],rax
    cmp qword ptr [r12+ST_KEY],0
    jne 1f
    mov [r12+ST_KEY],rax
1:
    mov r13,rax
    mov rdi,rax
    call lean_inc
    mov rbx,[r12+ST_PARAMS]
.Lst_make_result:
    test rbx,rbx
    jz .Lst_ctor
    dec rbx
    mov rdi,[r12+ST_FIELDS]
    add rdi,rbx
    lea rdi,[rdi*2+1]
    call lean_expr_mk_bvar
    mov rsi,rax
    mov rdi,r13
    call lean_expr_mk_app
    mov r13,rax
    jmp .Lst_make_result
.Lst_ctor:
    mov rdi,r13
    mov rcx,[r12+ST_NUM]
    call .Lst_wrap
    mov [r12+ST_SIGNATURE],rax
    mov rdi,rax
    call .Linsert_global
    test rax,rax
    jz .Linternal
    mov [r12+ST_CTOR],rax
    mov rbx,[r12+ST_ARITY]
.Lst_retain:
    test rbx,rbx
    jz .Lst_commit
    dec rbx
    mov rdi,[rbp+ARGS+rbx*8]
    mov [r12+ST_ARGS+rbx*8],rdi
    call lean_inc
    jmp .Lst_retain
.Lst_commit:
    imul rdi,qword ptr [rip+.Lst_count],ST_SIZE
    lea rax,[rip+.Lst_items]
    add rdi,rax
    mov r13,rdi
    mov rsi,r12
    mov ecx,ST_SIZE/8
    rep movsq
    inc qword ptr [rip+.Lst_count]
    call .Lst_dispose
    mov r8,r13
    mov rax,[r12+ST_PREV]
    mov [rip+.Lst_busy],rax
.Lst_return:
    mov rax,[r8+ST_TYPE]
    cmp qword ptr [rbp+RESULT_KIND],5
    je .Lst_done
    mov rax,[r8+ST_CNAME]
    cmp [r12+ST_WANT],rax
    jne .Lst_bad
    mov rax,[r8+ST_CTOR]
    jmp .Lst_done
.Lst_no_space:
    call .Lst_dispose
.Lst_finish:
    mov rax,[r12+ST_PREV]
    mov [rip+.Lst_busy],rax
.Lst_bad:
    xor eax,eax
.Lst_done:
    add rsp,ST_FRAME
    pop r13
    pop r12
    pop rbx
    ret
.Lst_miss:
    xor eax,eax
    ret

# Open the same per-invocation scopes as .Llc_enter without extending
# the root theorem entry point to any other declaration kind.
.Lst_scope:
    push qword ptr [rip+.Llc_active]
    mov [rip+.Llc_active],rbp
    mov rax,[rip+.Llc_count]
    mov [rbp+LC_BASE],rax
    mov rax,[rip+.Lxc_count]
    mov [rbp+XC_BASE],rax
    call .Lst_domains
    push rax
    push rdx
    jmp .Llc_release

# Called inside .Lst_scope. Return success with owned domains retained
# only in this temporary descriptor, or zero after full cleanup.
.Lst_domains:
    push rbx
    mov qword ptr [r12+ST_LIVE],0
    mov rdi,[r12+ST_RLEVEL]
    mov esi,192
    call .Llevel
    test rax,rax
    jz .Lst_domains_done
    mov rdi,rax
    call lean_expr_mk_sort
    mov [r12+ST_SORT],rax
    xor ebx,ebx
.Lst_decode:
    mov rdi,[r12+ST_RAW+rbx*8]
    mov esi,192
    call .Lexpression
    test rax,rax
    jz .Lst_domain_bad
    mov [r12+ST_DOM+rbx*8],rax
    inc rbx
    mov [r12+ST_LIVE],rbx
    cmp rbx,[r12+ST_NUM]
    jb .Lst_decode
    mov rdi,r12
    lea rdx,[rip+.Lenv]
    mov rcx,[rip+.Lnenv]
    lea r8,[rip+.Lrecords]
    lea r9,[rip+.Lrules]
    lea r10,[rip+.Lfamilies]
    call asm_core_check_structure
    test eax,eax
    jnz .Lst_domains_done
.Lst_domain_bad:
    call .Lst_dispose
    xor eax,eax
.Lst_domains_done:
    pop rbx
    ret

.Lst_dispose:
    push rbx
    mov rdi,[r12+ST_SORT]
    call lean_dec
    mov rbx,[r12+ST_LIVE]
.Lst_drop:
    test rbx,rbx
    jz .Lst_dropped
    dec rbx
    mov rdi,[r12+ST_DOM+rbx*8]
    call lean_dec
    jmp .Lst_drop
.Lst_dropped:
    pop rbx
    ret

# Consume tail RDI and retain the first RCX domains from the verified array.
.Lst_wrap:
    push rbx
    push r13
    sub rsp,8
    mov r13,rdi
    mov rbx,rcx
.Lst_wrap_more:
    test rbx,rbx
    jz .Lst_wrapped
    dec rbx
    mov rdi,[r12+ST_DOM+rbx*8]
    call lean_inc
    mov edi,1
    mov rsi,[r12+ST_DOM+rbx*8]
    mov rdx,r13
    xor ecx,ecx
    call lean_expr_mk_forall
    mov r13,rax
    jmp .Lst_wrap_more
.Lst_wrapped:
    mov rax,r13
    add rsp,8
    pop r13
    pop rbx
    ret

.Lst_reset:
    push rbx
    push r12
    sub rsp,8
    cmp qword ptr [rip+.Lst_busy],0
    jne .Linternal
.Lst_pop:
    mov rax,[rip+.Lst_count]
    test rax,rax
    jz .Lst_reset_done
    dec rax
    mov [rip+.Lst_count],rax
    imul rax,rax,ST_SIZE
    lea r12,[rip+.Lst_items]
    add r12,rax
    mov rbx,[r12+ST_ARITY]
.Lst_unarg:
    test rbx,rbx
    jz .Lst_pop
    dec rbx
    mov rdi,[r12+ST_ARGS+rbx*8]
    call lean_dec
    jmp .Lst_unarg
.Lst_reset_done:
    add rsp,8
    pop r12
    pop rbx
    ret
