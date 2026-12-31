# SPDX-License-Identifier: Apache-2.0
# C grammar for one allocation, including tagged constants, incoming
# captures and explicit retains. Scalar payloads are outside this subset.
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.Lkw_ctor:       .asciz "lean_alloc_ctor"
.Lkw_closure:    .asciz "lean_alloc_closure"
.Lkw_setctor:    .asciz "lean_ctor_set"
.Lkw_setclosure: .asciz "lean_closure_set"
.Lkw_void:       .asciz "void"
.Lkw_inc:        .asciz "lean_inc"
.Lkw_incref:     .asciz "lean_inc_ref"
.Lkw_box:        .asciz "lean_box"
.Lallocator:     .asciz "lean_alloc_object"
.equ ALLOC_SIZE,.-.Lallocator-1

.Lheartbeat:     .asciz "lean_inc_heartbeat"
.equ BEAT_SIZE,.-.Lheartbeat-1

.text
.Lverify_runtime:
    lea rsi, [rip+runtime_name]
    cmp dword ptr [rip+runtime_size], ALLOC_SIZE
    jne 1f
    expect .Lallocator
    mov dword ptr [rip+with_target], 1
    ret
1:  cmp dword ptr [rip+runtime_size], BEAT_SIZE
    jne .Linvalid
    expect .Lheartbeat
    jmp .Lctor_allocator
.Lset_runtime:
    lea rdi, [rip+runtime_name]
    cmp dword ptr [rip+with_target], 0
    je 1f
    lea rsi, [rip+.Lallocator]
    mov ecx, ALLOC_SIZE
    mov [rip+runtime_size], ecx
    rep movsb
    ret
1:  lea rsi, [rip+.Lheartbeat]
    mov ecx, BEAT_SIZE
    mov [rip+runtime_size], ecx
    rep movsb
.Lctor_allocator:
    lea rsi, [rip+.Lallocator]
    lea rdi, [rip+callee]
    mov ecx, ALLOC_SIZE
    mov [rip+callee_size], ecx
    rep movsb
    ret
.Lnumber:
    call .Lskip
    jmp .Ldecimal
.Llocal:
    call .Lvariable
    inc eax
    cmp eax, [rip+nvars]
    jne .Linvalid
    ret
.Ladd_keep:
    mov edx, [rip+nkeep]
    cmp edx, 16
    jae .Linvalid
    lea rcx, [rip+retains]
    mov [rcx+rdx], al
    inc dword ptr [rip+nkeep]
    ret
.Lvalid_shape:
    mov eax, [rip+object_tag]
    mov ecx, [rip+field_count]
    cmp dword ptr [rip+with_target], 0
    je 1f
    # A closure must still expect at least one more argument.
    cmp eax, 16
    ja .Linvalid
    cmp ecx, eax
    jae .Linvalid
    ret
1:  cmp eax, 243
    ja .Linvalid
    dec ecx
    cmp ecx, 63
    ja .Linvalid
    ret

.Lbody_items:
    mov ebx, [rip+nargs]
    kw obj
.Lnew_name:
    punct 42
    call .Ldeclare
    punct 59
    lea rdi, [rip+.Lkw_obj]
    call .Lkeyword
    jnz .Lnew_name
    # All locals except the final output are small tagged constants.
    mov ebp, [rip+nvars]
    mov edx, ebp
    sub edx, ebx
    cmp edx, 32                         # 31 constants and the output
    ja .Linvalid
    dec ebp
.Lconstants:
    cmp ebx, ebp
    jae .Lretains
    call .Lvariable
    cmp eax, ebx
    jne .Linvalid
    punct 61
    kw box
    punct 40
    call .Lnumber
    test eax, eax
    js .Linvalid
    lea eax, [rax+rax+1]
    mov edx, ebx
    sub edx, [rip+nargs]
    lea rcx, [rip+boxed]
    mov [rcx+rdx*4], eax
    punct 41
    punct 59
    inc ebx
    jmp .Lconstants
.Lretains:
    lea rdi, [rip+.Lkw_inc]
    call .Lkeyword
    mov ebx, 0
    jnz 1f
    lea rdi, [rip+.Lkw_incref]
    call .Lkeyword
    mov ebx, 64
    jz .Lallocation
1:  punct 40
    call .Lparameter
    or eax, ebx
    call .Ladd_keep
    punct 41
    punct 59
    jmp .Lretains
.Lallocation:
    call .Llocal
    punct 61
    lea rdi, [rip+.Lkw_ctor]
    call .Lkeyword
    jz .Lclosure
    punct 40
    call .Lnumber
    mov [rip+object_tag], eax
    punct 44
    call .Lnumber
    mov [rip+field_count], eax
    punct 44
    call .Lnumber
    test eax, eax
    jnz .Linvalid
    jmp .Lallocated
.Lclosure:
    kw closure
    punct 40
    punct 40
    kw void
    punct 42
    punct 41
    punct 40
    call .Lskip
    call .Lcallee
    punct 41
    punct 44
    call .Lnumber
    mov [rip+object_tag], eax
    punct 44
    call .Lnumber
    mov [rip+field_count], eax
    mov dword ptr [rip+with_target], 1
.Lallocated:
    call .Lvalid_shape
    punct 41
    punct 59
    xor ebx, ebx
.Lset_fields:
    cmp ebx, [rip+field_count]
    jae .Lfinish_make
    cmp dword ptr [rip+with_target], 0
    je 1f
    kw setclosure
    jmp 2f
1:  kw setctor
2:  punct 40
    call .Llocal
    punct 44
    call .Lnumber
    cmp eax, ebx
    jne .Linvalid
    punct 44
    call .Lvariable
    cmp eax, ebp
    jae .Linvalid
    lea rdx, [rip+slots]
    cmp eax, [rip+nargs]
    jb 3f
    sub eax, [rip+nargs]
    lea rcx, [rip+boxed]
    mov ecx, [rcx+rax*4]
    lea rax, [rip+immediate]
    mov [rax+rbx*4], ecx
    mov eax, 64
3:  mov [rdx+rbx], al
    punct 41
    punct 59
    inc ebx
    jmp .Lset_fields
.Lfinish_make:
    kw ret
    call .Llocal
    punct 59
    punct 125
    punct 125
    call .Lskip
    cmp rsi, r13
    jne .Linvalid
    jmp .Lset_runtime
