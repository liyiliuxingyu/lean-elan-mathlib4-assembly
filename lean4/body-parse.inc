# SPDX-License-Identifier: Apache-2.0
# Parser for a deliberately small SSA fragment of the Lean 4.39 C output.
# Source spans always refer to item. A producing statement stores RAX
# before advancing to the next statement, including across runtime calls.
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.Lkw_static:  .asciz "static"
.Lkw_const:   .asciz "const"
.Lkw_void:    .asciz "void"
.Lkw_box:     .asciz "lean_box"
.Lkw_nat:     .asciz "lean_unsigned_to_nat"
.Lkw_ctor:    .asciz "lean_alloc_ctor"
.Lkw_clos:    .asciz "lean_alloc_closure"
.Lkw_set:     .asciz "lean_ctor_set"
.Lkw_capture: .asciz "lean_closure_set"
.Lkw_get:     .asciz "lean_ctor_get"
.Lkw_once:    .asciz "lean_obj_once"
.Lkw_inc:     .asciz "lean_inc"
.Lkw_inc_ref: .asciz "lean_inc_ref"
.Lkw_inc_n:   .asciz "lean_inc_n"
.Lkw_ref_n:   .asciz "lean_inc_ref_n"
.Lkw_dec:     .asciz "lean_dec"
.Lkw_dec_ref: .asciz "lean_dec_ref"
.Lkw_apply:   .ascii "lean_apply_"
.equ APPLY_PREFIX,.-.Lkw_apply
.Lcell:       .ascii "__leanasm_cell_"
.equ CELL_PREFIX,.-.Lcell
.Lsuffix:     .ascii "_value"
.Lsuffix_tok: .ascii "_once"
.Lprefix_fn:  .ascii "_init_"
.text

.macro try_word word,dest
    lea rdi,[rip+.Lkw_\word]
    call .Lkeyword
    jnz \dest
.endm
.macro number max
    call .Lskip
    call .Ldecimal
    cmp eax,\max
    ja .Linvalid
.endm
.macro load_result
    lea eax,[rax*8+256]
    add_op .Lload_rax
.endm
.macro to_first
    by_abi .Lmove_rcx,.Lmove_rdi
.endm

# A static pointer is recognized only from its original declaration.
.Lstatic_values:
    try_word static,.Lstatic_item
    ret
.Lstatic_item:
    kw const
    kw obj
    punct 42
    call .Lskip
    call .Lcallee
    call .Lstatic_id
    cmp eax,[rip+nstatic]
    jne .Linvalid
    cmp eax,FLOW_LITERALS
    jae .Lsize
    mov ecx,[rip+callee_size]
    mov rdx,rsi
    sub rdx,rcx
    mov [r8],rdx
    mov [r8+8],ecx
    inc dword ptr [rip+nstatic]
    punct 61
    punct 40
    kw const
    kw obj
    punct 42
    punct 41
    punct 38
    xor eax,eax
    call .Lspell
    punct 59
    jmp .Lstatic_values
.Lstatic_id:
    lea r8,[rip+statics]
    xor eax,eax
1:  cmp eax,[rip+nstatic]
    jae 3f
    mov ecx,[rip+callee_size]
    cmp ecx,[r8+8]
    jne 2f
    push rsi
    lea rsi,[rip+callee]
    mov rdi,[r8]
    repe cmpsb
    pop rsi
    je 3f
2:  inc eax
    add r8,16
    jmp 1b
3:  ret

# Make one of x_value, x, x_once, _init_x at RDI.
.Lmake_name:
    cmp eax,3
    jne 1f
    lea rsi,[rip+.Lprefix_fn]
    mov ecx,6
    rep movsb
1:  lea rsi,[rip+callee]
    mov ecx,[rip+callee_size]
    rep movsb
    cmp eax,2
    je 2f
    test eax,eax
    jnz 3f
    lea rsi,[rip+.Lsuffix]
    mov ecx,6
    rep movsb
    ret
2:  lea rsi,[rip+.Lsuffix_tok]
    mov ecx,5
    rep movsb
3:  ret
.Lspell:
    push rsi
    lea rdi,[rip+full_name]
    call .Lmake_name
    lea rax,[rip+full_name]
    sub rdi,rax
    pop rsi
    push rdi
    call .Lskip
    call .Lid
    pop rdi
    cmp rcx,rdi
    jne .Linvalid
    mov rsi,rdx
    lea rdi,[rip+full_name]
    repe cmpsb
    jne .Linvalid
    ret
.Lalias:
    push rsi
    lea rdi,[rip+full_name]
    lea rsi,[rip+.Lcell]
    mov ecx,CELL_PREFIX
    rep movsb
    call .Lmake_name
    lea rdx,[rip+full_name]
    sub rdi,rdx
    mov ecx,edi
    pop rsi
    jmp .Lintern
.Lpublic:
    lea rdx,[rip+callee]
    mov ecx,[rip+callee_size]
    jmp .Lintern
.Lrequire_public:
    call .Lstatic_id
    cmp eax,[rip+nstatic]
    jne .Linvalid
    ret

# Reject impossible local object accesses, while treating incoming and
# externally returned values as opaque Lean objects. Shapes use -1 for
# scalars, -2 for closures and 1+n for a constructor of n pointer fields.
.Lmark_shape:
    mov edx,[rip+lhs]
    lea rcx,[rip+shape]
    mov [rcx+rdx],al
    ret
.Lcheck_ref:
    lea rcx,[rip+shape]
    cmp byte ptr [rcx+rax],-1
    je .Linvalid
    ret
.Lcheck_projection:
    lea rcx,[rip+shape]
    movsx ecx,byte ptr [rcx+rax]
    test ecx,ecx
    js .Linvalid
    mov [rip+projected],ecx
    ret
.Lcheck_function:
    lea rcx,[rip+shape]
    movsx ecx,byte ptr [rcx+rax]
    test ecx,ecx
    jz 1f
    cmp ecx,-2
    jne .Linvalid
1:  ret

# Data and call symbols share the external table. Refuse conflicting
# roles and incompatible callable declarations in the same definition.
# EAX names an external. DL is 1 for a load, or 2+arity for a function.
.Lcheck_role:
    lea rcx,[rip+signature]
    cmp byte ptr [rcx+rax],0
    je 1f
    cmp [rcx+rax],dl
    jne .Linvalid
1:  mov [rcx+rax],dl
    ret

.Lbody_items:
    cmp dword ptr [rip+nargs],32
    ja .Linvalid
    lea rdi,[rip+defined]
    mov ecx,[rip+nargs]
    mov al,1
    rep stosb
    mov ebx,4
    cmp dword ptr [rip+target],0
    je 1f
    mov ebx,6
1:  cmp ebx,[rip+nargs]
    jae .Lstmt
    lea eax,[rbx*8+1808]
    cmp dword ptr [rip+target],0
    je 2f
    sub eax,48
2:  add_op .Lload_rax
    lea eax,[rbx*8+256]
    add_op .Lwrite_slot
    inc ebx
    jmp 1b
.Lstmt:
    try_word ret,.Lfinish_c
    try_word obj,.Ldeclare_local
    try_word inc,.Lbump_scalar
    try_word inc_ref,.Lbump_ref
    try_word inc_n,.Lbump_n
    try_word ref_n,.Lbump_ref_n
    try_word dec,.Ldrop_scalar
    try_word dec_ref,.Ldrop_ref
    try_word set,.Lset_ctor
    try_word capture,.Lset_closure
    call .Lvariable
    cmp eax,[rip+nvars]
    jae .Linvalid
    lea rdx,[rip+defined]
    cmp byte ptr [rdx+rax],0
    jne .Linvalid
    mov [rip+lhs],eax
    punct 61
    try_word get,.Lget_ctor
    try_word box,.Lbox
    try_word nat,.Lnat
    try_word once,.Lread_once
    try_word ctor,.Lnew_ctor
    try_word clos,.Lnew_closure
    call .Lskip
    cmp byte ptr [rsi],40
    je .Lcast_load
    lea rdi,[rip+.Lkw_apply]
    mov ecx,APPLY_PREFIX
    mov rdx,rsi
    repe cmpsb
    je .Lapply
    mov rsi,rdx
    call .Lcallee
    call .Lrequire_public
    call .Lskip
    cmp byte ptr [rsi],40
    je .Lnamed_call
    call .Lpublic
    mov dl,1
    call .Lcheck_role
    add_op .Lload_target
    jmp .Lsave
.Ldeclare_local:
    punct 42
    call .Ldeclare
.Lend_stmt:
    punct 59
    jmp .Lstmt
.Lread_var:
    call .Lvariable
    cmp eax,[rip+nvars]
    jae .Linvalid
    lea rdx,[rip+defined]
    movzx edx,byte ptr [rdx+rax]
    test edx,edx
    jz .Linvalid
    cmp edx,2
    je .Linvalid
    ret
.Lfinish_c:
    call .Lread_var
    cmp edx,1
    jne .Linvalid
    load_result
    punct 59
    punct 125
    punct 125
    call .Lskip
    cmp rsi,r13
    jne .Linvalid
    cmp dword ptr [rip+pending],0
    jne .Linvalid
    lea rdi,[rip+literals]
    mov ecx,[rip+nstatic]
2:  test ecx,ecx
    jz 1f
    dec ecx
    cmp byte ptr [rdi+rcx],0
    je .Linvalid
    jmp 2b
1:  ret
.Lsave:
    mov edx,[rip+lhs]
    lea rcx,[rip+defined]
    mov byte ptr [rcx+rdx],1
.Lcommit:
    mov eax,[rip+lhs]
    lea eax,[rax*8+256]
    add_op .Lwrite_slot
    jmp .Lend_stmt

.Lcast_load:
    punct 40
    punct 40
    kw obj
    punct 42
    punct 41
    punct 40
    call .Lskip
    call .Lcallee
    punct 41
    punct 41
    call .Lstatic_id
    cmp eax,[rip+nstatic]
    je 1f
    lea rdx,[rip+literals]
    mov byte ptr [rdx+rax],1
    xor eax,eax
    call .Lalias
    add_op .Llea_target
    jmp .Lsave
1:  call .Lpublic
    mov dl,1
    call .Lcheck_role
    add_op .Lload_target
    jmp .Lsave
.Lread_once:
    punct 40
    punct 38
    call .Lskip
    call .Lcallee
    call .Lrequire_public
    punct 44
    punct 38
    mov eax,2
    call .Lspell
    punct 44
    mov eax,3
    call .Lspell
    punct 41
    mov eax,1
    call .Lalias
    add_op .Llea_target
    to_first
    mov eax,2
    call .Lalias
    add_op .Llea_target
    by_abi .Lmove_rdx,.Lmove_rsi
    mov eax,3
    call .Lalias
    add_op .Llea_target
    by_abi .Lmove_r8,.Lmove_rdx
    intern_label .Lcold_once,N_ONCE
    by_abi .Lonce_w,.Lonce_e
    jmp .Lsave

# Primitive calls read only initialized variables. Drops terminate that name.
.Lbump_scalar:
    xor ebp,ebp
    jmp .Lbump
.Lbump_ref:
    mov ebp,1
    jmp .Lbump
.Lbump_n:
    mov ebp,2
    jmp .Lbump
.Lbump_ref_n:
    mov ebp,3
.Lbump:
    punct 40
    call .Lread_var
    cmp edx,1
    jne .Linvalid
    test ebp,1
    jz 4f
    call .Lcheck_ref
4:  load_result
    mov eax,1
    test ebp,2
    jz 1f
    punct 44
    number 65536
    test eax,eax
    jz .Linvalid
1:  add_op .Limm_d
    test ebp,1
    jnz 2f
    add_op .Linc
    jmp 3f
2:  add_op .Linc_ref
3:  punct 41
    jmp .Lend_stmt
.Ldrop_scalar:
    xor ebp,ebp
    jmp .Ldrop
.Ldrop_ref:
    mov ebp,1
.Ldrop:
    punct 40
    call .Lread_var
    cmp edx,1
    jne .Linvalid
    test ebp,ebp
    jz 3f
    call .Lcheck_ref
3:  lea rcx,[rip+defined]
    mov byte ptr [rcx+rax],2
    load_result
    to_first
    intern_label .Lcold_drop,N_DROP
    test ebp,ebp
    jnz 1f
    by_abi .Ldec_w,.Ldec_e
    jmp 2f
1:  by_abi .Ldec_ref_w,.Ldec_ref_e
2:  punct 41
    jmp .Lend_stmt
.Lget_ctor:
    punct 40
    call .Lread_var
    cmp edx,1
    jne .Linvalid
    call .Lcheck_projection
    load_result
    punct 44
    number 31
    mov ecx,[rip+projected]
    test ecx,ecx
    jz 3f
    dec ecx
    cmp eax,ecx
    jae .Linvalid
3:  lea rdx,[rip+.Lget_ids]
    mov edx,[rdx+rax*4]
    call .Lput
    punct 41
    jmp .Lsave
.Lbox:
    xor ebp,ebp
    jmp .Lconstant
.Lnat:
    mov ebp,1
.Lconstant:
    mov al,-1
    call .Lmark_shape
    punct 40
    number 0x7fffffff
    test ebp,ebp
    jz 1f
    cmp byte ptr [rsi],'u'
    jne 1f
    inc rsi
1:  lea eax,[rax*2+1]
    add_op .Limm_a
    punct 41
    jmp .Lsave

# RAX is the generated allocation. lean_alloc_object is the Lean runtime
# allocator, with the non-mimalloc header layout of this pinned SDK.
.Lnew_ctor:
    punct 40
    number 243
    shl eax,24
    mov [rip+tag],eax
    punct 44
    number 32
    mov [rip+captured],eax
    shl eax,16
    or [rip+tag],eax
    punct 44
    number 0
    punct 41
    # Non-mimalloc lean_alloc_small_object increments the heartbeat,
    # reserves one word before the visible object, and stores the size
    # excluding that prefix. lean_free_small_object frees the base.
    intern_label .Lheartbeat,N_HEART
    add_op .Lexternal_call
    mov eax,[rip+captured]
    lea eax,[16+rax*8]
    call .Lmake_alloc
    mov eax,[rip+captured]
    lea eax,[8+rax*8]
    add_op .Lprefix_size
    add_op .Lafter_size
    add_op .Lallocate
    mov eax,[rip+tag]
    add_op .Lheader_bits
    mov eax,[rip+captured]
    inc eax
    call .Lmark_shape
    mov dl,3
    jmp .Lbegin_fields
.Lnew_closure:
    punct 40
    punct 40
    kw void
    punct 42
    punct 41
    punct 40
    call .Lskip
    call .Lidentifier
    mov [rip+callee_size],ecx
    lea rdi,[rip+callee]
    rep movsb
    call .Lrequire_public
    punct 41
    punct 44
    number 32
    test eax,eax
    jz .Linvalid
    mov [rip+arity],eax
    punct 44
    number 31
    cmp eax,[rip+arity]
    jae .Linvalid
    mov [rip+captured],eax
    punct 41
    mov eax,[rip+captured]
    lea eax,[24+rax*8]
    call .Lmake_alloc
    add_op .Lallocate
    mov eax,0xf5000000
    add_op .Lheader_bits
    add_op .Lsave_fun
    mov ecx,[rip+callee_size]
    cmp ecx,[rip+symbol_size]
    jne 1f
    push rsi
    lea rdi,[rip+callee]
    lea rsi,[rip+symbol]
    repe cmpsb
    pop rsi
    jne 1f
    mov eax,[rip+arity]
    cmp eax,[rip+nargs]
    jne .Linvalid
    cmp eax,16
    ja .Linvalid
    add_op .Lself_ref
    add_op .Lset_self
    jmp 2f
1:  call .Lpublic
    mov edx,[rip+arity]
    add edx,2
    call .Lcheck_role
    add_op .Llea_target
    add_op .Lset_fun
2:  mov eax,[rip+captured]
    shl eax,16
    or eax,[rip+arity]
    add_op .Lclosure_bits
    mov al,-2
    call .Lmark_shape
    mov dl,4
.Lbegin_fields:
    mov ecx,[rip+captured]
    test ecx,ecx
    jz .Lsave
    mov eax,[rip+lhs]
    lea r8,[rip+defined]
    mov [r8+rax],dl
    mov rdx,1
    shl rdx,cl
    dec edx
    lea r8,[rip+fields_left]
    mov [r8+rax*4],edx
    inc dword ptr [rip+pending]
    jmp .Lcommit
.Lmake_alloc:
    add_op .Limm_a
    to_first
    intern_label .Lalloc_mem,N_ALLOC
    add_op .Lexternal_call
    ret
.Lset_ctor:
    mov ebp,3
    jmp .Lfill
.Lset_closure:
    mov ebp,4
.Lfill:
    punct 40
    call .Lread_var
    cmp edx,ebp
    jne .Linvalid
    mov [rip+stored],eax
    lea eax,[rax*8+256]
    add_op .Lload_r10
    punct 44
    number 31
    mov edx,[rip+stored]
    lea rcx,[rip+fields_left]
    btr [rcx+rdx*4],eax
    jnc .Linvalid
    cmp dword ptr [rcx+rdx*4],0
    jne 1f
    lea rcx,[rip+defined]
    mov byte ptr [rcx+rdx],1
    dec dword ptr [rip+pending]
1:  cmp ebp,4
    jne 2f
    add eax,2
2:  mov [rip+current],eax
    punct 44
    call .Lread_var
    cmp edx,1
    jne .Linvalid
    cmp eax,[rip+stored]
    je .Linvalid
    load_result
    mov eax,[rip+current]
    lea rdx,[rip+.Lset_ids]
    mov edx,[rdx+rax*4]
    call .Lput
    punct 41
    jmp .Lend_stmt

# Direct calls and lean_apply_N. Never infer a C prototype from a register.
.Lapply:
    push rdx
    call .Ldecimal
    pop rdx
    test eax,eax
    jz .Linvalid
    cmp eax,16
    ja .Linvalid
    inc eax
    mov [rip+transfer],eax
    mov rcx,rsi
    sub rcx,rdx
    call .Lintern
    jmp .Lstart_call
.Lnamed_call:
    mov dword ptr [rip+transfer],0
    call .Lpublic
.Lstart_call:
    mov [rip+current],eax
    punct 40
    xor ebx,ebx
    call .Lskip
    cmp byte ptr [rsi],41
    je .Linvoke
.Larg:
    cmp ebx,32
    jae .Linvalid
    call .Lread_var
    cmp edx,1
    jne .Linvalid
    test ebx,ebx
    jnz 7f
    cmp dword ptr [rip+transfer],0
    je 7f
    call .Lcheck_function
7:  lea eax,[rax*8+256]
    cmp dword ptr [rip+target],0
    jne 1f
    lea rdx,[rip+.Lreg_win]
    mov ecx,ebx
    cmp ebx,4
    jb 2f
    jmp 3f
1:  lea rdx,[rip+.Lreg_elf]
    cmp ebx,6
    jae 4f
2:  mov edx,[rdx+rbx*4]
    call .Lput
    jmp 5f
4:  lea ecx,[rbx-6]
3:  mov ebp,ecx
    add_op .Lload_rax
    lea rdx,[rip+.Lstk_ids]
    mov edx,[rdx+rbp*4]
    call .Lput
5:  inc ebx
    call .Lskip
    cmp byte ptr [rsi],44
    jne .Linvoke
    inc rsi
    jmp .Larg
.Linvoke:
    punct 41
    mov eax,[rip+transfer]
    test eax,eax
    jz 2f
    cmp eax,ebx
    jne .Linvalid
    jmp 1f
2:  mov eax,[rip+current]
    lea edx,[rbx+2]
    call .Lcheck_role
1:  mov eax,[rip+current]
    add_op .Lexternal_call
    jmp .Lsave


# Only the target spellings emitted by this compiler may appear in
# a relocation. This also excludes register names in Intel syntax.
.Lcheck_target:
    push rdi
    push rsi
    push rcx
    call .Lclassify_target
    pop rcx
    pop rsi
    pop rdi
    ret
.Lclassify_target:
    cmp ecx,3
    jb .Linvalid
    cmp [rip+symbol_size],ecx
    jne 1f
    push rsi
    push rcx
    lea rdi,[rip+symbol]
    repe cmpsb
    pop rcx
    pop rsi
    je .Linvalid
1:  cmp word ptr [rsi],0x5f6c
    je .Ltarget_ok
    cmp word ptr [rsi],0x706c
    jne 2f
    cmp ecx,4
    jb .Linvalid
    cmp byte ptr [rsi+2],95
    jne .Linvalid
.Ltarget_ok:
    ret
2:  cmp byte ptr [rbx+4],EXTCALL_OP
    je .Lruntime_target
    lea rax,[rip+.Llea_target]
    cmp rax,rbx
    jne .Linvalid
    cmp ecx,CELL_PREFIX+3
    jb .Linvalid
    lea rdi,[rip+.Lcell]
    mov ecx,CELL_PREFIX
    repe cmpsb
    jne .Linvalid
    cmp byte ptr [rsi],95
    jne 3f
    lea rdi,[rip+.Lprefix_fn]
    mov ecx,6
    repe cmpsb
    jne .Linvalid
3:  call .Lidentifier
    ret
.Lruntime_target:
    cmp ecx,N_HEART
    jne 2f
    lea rdi,[rip+.Lheartbeat]
    repe cmpsb
    jne .Linvalid
    ret
2:  cmp ecx,N_ALLOC
    jne 1f
    lea rdi,[rip+.Lalloc_mem]
    repe cmpsb
    jne .Linvalid
    ret
1:  cmp ecx,APPLY_PREFIX+1
    jb .Linvalid
    cmp ecx,APPLY_PREFIX+2
    ja .Linvalid
    lea rdi,[rip+.Lkw_apply]
    mov ecx,APPLY_PREFIX
    repe cmpsb
    jne .Linvalid
    call .Ldecimal
    test eax,eax
    jz .Linvalid
    cmp eax,16
    ja .Linvalid
    cmp byte ptr [rsi],0
    jne .Linvalid
    ret
